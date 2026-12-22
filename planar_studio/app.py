"""Wiring: the RPC surface the page calls, and the process lifecycle.

Every method here is deliberately shallow. The engineering lives in the web
side (geometry and physics) and in kicad_link (board access); this file only
decides what a request means and turns failures into something the UI can
render. That keeps the trust boundary small and readable: this is the complete
list of things the page is allowed to make the plugin do.
"""

from __future__ import annotations

import hashlib
import re
import json
import os
import sys
import threading
import time
from typing import Any, Dict, List, Optional

from .kicad_link import BoardEditError, KiCadLink, LinkError, Placement
from . import library
from .solvers import SolverJobs, tools as solver_tools
from .drc import compare_placement, current_rules_revision, check_generated
from .server import Api, RpcError, UiServer
from .store import Store, UNSPECIFIED, atomic_output
from .window import Shell, report

from . import __version__ as VERSION
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_ROOT = os.path.join(HERE, "web")


def export_name(requested: Any) -> str:
    """One plain filename that every supported platform can create.

    Design names are free text. Windows reads ``coil:v2`` as a hidden stream on
    a file called ``coil``, so the export would seem to succeed and be empty.
    """
    name = re.sub(r"^(\.{0,2}[/\\])+", "", str(requested or ""))
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", name).strip(" .")
    if not name:
        return "export.txt"
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?", name):
        name = "_" + name
    stem, extension = os.path.splitext(name)
    return stem[:180] + extension[:20]


def _require_link(fn):
    """Turn a dead-KiCad LinkError into a typed RPC error, not a traceback."""

    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except LinkError as exc:
            raise RpcError(str(exc), kind="nolink") from exc
        except BoardEditError as exc:
            raise RpcError(str(exc), kind="boardedit") from exc

    return wrapper


class Application:
    def __init__(self, verbose: bool = False) -> None:
        self.link = KiCadLink()
        settings_dir = self.link.settings_dir()
        self.store = Store(settings_dir)
        self.api = Api()
        self.server = UiServer(WEB_ROOT, self.api, version=VERSION, verbose=verbose)
        self.shell: Optional[Shell] = None
        self._quit = threading.Event()
        self._register()

    # ------------------------------------------------------------------ boot

    def start(self, force_browser: bool = False) -> None:
        url = self.server.start()
        self.server.wait_until_ready()
        self.shell = Shell(url, on_close=self._quit.set)
        mode = self.shell.open(force_browser=force_browser)
        report(url, mode)
        try:
            self.shell.run()
        except KeyboardInterrupt:
            pass
        finally:
            self.solvers.shutdown()
            self.server.stop()

    # -------------------------------------------------------------- methods

    def _register(self) -> None:
        api = self.api
        # Two HTTP requests must not replace the same recorded IDs concurrently.
        placement_lock = threading.Lock()

        self.solvers = SolverJobs()
        api.method("solver.detect")(lambda _: {k: bool(v) for k, v in solver_tools().items()})
        api.method("solver.run")(self.solvers.start)
        api.method("solver.poll")(self.solvers.poll)

        # ---- status -------------------------------------------------------

        @api.method("app.info")
        def _info(_params: Dict[str, Any]) -> Dict[str, Any]:
            return {
                "version": VERSION,
                "methods": api.names(),
                "storeDir": self.store.dir,
                "webRoot": WEB_ROOT,
                "python": sys.version.split()[0],
            }

        @api.method("app.quit")
        def _quit_method(_params: Dict[str, Any]) -> Dict[str, Any]:
            # Give the response a moment to reach the page before the socket
            # goes away, otherwise the UI reports a network error on the way out.
            threading.Timer(0.25, self._shutdown).start()
            return {"quitting": True}

        @api.method("kicad.status")
        def _status(_params: Dict[str, Any]) -> Dict[str, Any]:
            return self.link.state().as_dict()

        @api.method("kicad.reconnect")
        def _reconnect(_params: Dict[str, Any]) -> Dict[str, Any]:
            self.link.invalidate()
            return self.link.state().as_dict()

        # ---- board --------------------------------------------------------

        def board_key(context):
            return context.get("boardId") or context["name"]

        def owned_placements(board, design_id=None):
            records = self.store.placement_records(design_id)
            if not records:
                return []
            board_ids = self.link.placement_item_ids()
            matches = {}
            for record in records:
                live = self.store.live_revision(record, board_ids)
                if live:
                    matches.setdefault(record["designId"], []).append((live, record))
            owned = []
            for candidates in matches.values():
                same_board = [pair for pair in candidates if pair[1]["board"] == board]
                if same_board:
                    owned.append(same_board[0])
                elif len({frozenset(live["ids"]) for live, _ in candidates}) == 1:
                    # A moved or copied board retains item UUIDs. Its next
                    # placement gets an independent history under its own path.
                    owned.append(max(candidates, key=lambda pair: pair[0]["placed"] or 0))
            return owned

        def placement_for(design_id, board):
            matches = owned_placements(board, design_id) if design_id else []
            return matches[0] if matches else (None, None)

        def reviewed_snapshot(design_id):
            result = self.link.board_snapshot()
            live, record = placement_for(design_id, board_key(result))
            excluded = live["ids"] if live else []
            if live:
                expected_digest = live["meta"].get("itemDigest")
                current_digest = self.link.placement_digest(excluded) if expected_digest else None
                live["editState"] = ("changed" if live["missingCount"] else
                                     "unknown" if not current_digest else
                                     "unchanged" if current_digest == expected_digest else "changed")
            identity = json.dumps([board_key(result), sorted(excluded), result.get("nets"),
                                   result.get("copperLayers"), live])
            digest = hashlib.sha256(identity.encode("utf-8"))
            digest.update(result["text"].encode("utf-8"))
            return {**result, "excludedIds": excluded, "previousPlacement": live,
                    "revision": digest.hexdigest()}, record

        @api.method("board.snapshot")
        @_require_link
        def _snapshot(params: Dict[str, Any]) -> Dict[str, Any]:
            with placement_lock:
                snapshot, _ = reviewed_snapshot(str(params.get("designId") or ""))
                return snapshot

        @api.method("board.context")
        @_require_link
        def _context(_params: Dict[str, Any]) -> Dict[str, Any]:
            ctx = self.link.board_context()
            placements = [live for live, _ in owned_placements(board_key(ctx))]
            ctx["placements"] = [
                {
                    "designId": p["designId"],
                    "count": len(p.get("ids", [])),
                    "placed": p.get("placed"),
                    "meta": {k: v for k, v in p.get("meta", {}).items()
                             if k in ("name", "kind", "summary")},
                }
                for p in placements
            ]
            selected = set(ctx.get("selectionIds") or [])
            hits = [(len(selected.intersection(p["ids"])), p["designId"]) for p in placements] if selected else []
            selected_designs = [design for count, design in hits if count]
            ctx["selectedDesign"] = selected_designs[0] if len(selected_designs) == 1 else None
            ctx["ambiguousSelection"] = len(selected_designs) > 1
            # The id list is only useful to us; sending thousands of UUIDs to
            # the page on every poll is pure weight.
            ctx.pop("selectionIds", None)
            return ctx

        @api.method("board.generatedDRC")
        @_require_link
        def _generated(params):
            return check_generated(params.get("text"))

        @api.method("board.highlight")
        @_require_link
        def _highlight(params):
            with placement_lock:
                snapshot, _ = reviewed_snapshot(params.get("designId"))
                if params.get("revision") != snapshot["revision"]:
                    raise RpcError("Read the board again before selecting conflicts.", kind="stale-board")
                ids = params.get("ids", [])
                if not isinstance(ids, list) or len(ids) > 100 or not all(isinstance(i, str) for i in ids):
                    raise RpcError("Select up to 100 conflicts.", kind="invalid")
                return {"selected": self.link.select(ids)}

        @api.method("board.bind")
        @_require_link
        def _bind(params):
            """Recover association only when all live item messages match exactly."""
            with placement_lock:
                record = params.get("placement") or {}
                ids = record.get("ids", [])
                meta = record.get("meta") or {}
                design_id = record.get("designId")
                if (not isinstance(design_id, str) or not re.fullmatch(r"[a-zA-Z0-9:_-]{1,100}", design_id)
                        or not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids)
                        or len(set(ids)) != len(ids) or not isinstance(meta, dict)
                        or not isinstance(meta.get("designConfig"), dict)):
                    raise RpcError("The project lacks placement parameters.", kind="invalid")
                board = board_key(self.link.board_context())
                if not meta.get("itemDigest") or self.link.placement_digest(ids) != meta["itemDigest"]:
                    raise RpcError("The selected board and recorded copper differ.", kind="stale-board")
                for live, _ in owned_placements(board):
                    if live["designId"] == design_id or set(ids).intersection(live["ids"]):
                        raise RpcError("The board already has an association. Use Edit KiCad selection.", kind="conflict")
                self.store.record_placement(design_id, board, ids, meta)
                return {"designId": design_id, "count": len(ids)}

        @api.method("board.drc")
        @_require_link
        def _drc(params: Dict[str, Any]) -> Dict[str, Any]:
            placement = Placement.from_payload(params.get("placement") or {})
            if not placement.item_count():
                raise RpcError("Nothing to check.", kind="empty")
            with placement_lock:
                snapshot, _ = reviewed_snapshot(placement.design_id)
                if params.get("expectedSnapshot") != snapshot["revision"]:
                    raise RpcError("The board changed. Read it again before checking DRC.", kind="stale-board")
            return compare_placement(snapshot, placement)

        @api.method("board.place")
        @_require_link
        def _place(params: Dict[str, Any]) -> Dict[str, Any]:
            payload = params.get("placement") or {}
            placement = Placement.from_payload(payload)
            if placement.item_count() == 0:
                raise RpcError("nothing to place", kind="empty")

            design_id = placement.design_id or f"anon-{int(time.time())}"
            with placement_lock:
                expected = params.get("expectedSnapshot")
                if expected is not None:
                    snapshot, previous = reviewed_snapshot(design_id)
                    if expected != snapshot["revision"]:
                        raise RpcError("The board or previous placement changed. Review the updated destination.",
                                       kind="stale-board")
                    rules_revision = params.get("expectedRules")
                    if rules_revision and current_rules_revision(snapshot) != rules_revision:
                        raise RpcError("The saved KiCad rules changed. Review the placement and rerun the check.",
                                       kind="stale-board")
                    board = board_key(snapshot)
                    ids = snapshot["excludedIds"] if params.get("replace") else []
                    if ids and snapshot["previousPlacement"]["editState"] != "unchanged":
                        if params.get("replaceEdited") is not True:
                            raise RpcError("Manual edits are protected. Review the board or place a copy.",
                                           kind="edited-placement")
                else:
                    board = board_key(self.link.board_context())
                    live, previous = placement_for(design_id, board) if params.get("replace") else (None, None)
                    ids = live["ids"] if live else []
                    if ids and live["meta"].get("itemDigest"):
                        if live["missingCount"] or self.link.placement_digest(ids) != live["meta"]["itemDigest"]:
                            raise RpcError("Review the changed placement before replacing it.",
                                           kind="edited-placement")

                def remember(created, item_digest):
                    meta = {
                        "name": placement.name,
                        "kind": params.get("kind", ""),
                        "summary": params.get("summary", ""),
                    }
                    if item_digest:
                        meta["itemDigest"] = item_digest
                    if isinstance(params.get("designConfig"), dict):
                        meta["designConfig"] = params["designConfig"]
                    if params.get("windingTerminals"):
                        meta["windingTerminals"] = params["windingTerminals"]
                    self.store.record_placement(design_id, board, created, meta, previous)

                result = self.link.place(
                    placement, net_name=params.get("net"), replace_ids=ids, remember=remember,
                )
                if params.get("select"):
                    # The placement has already committed. A selection issue
                    # must never make a successful board transaction look lost.
                    try:
                        result["selected"] = self.link.select(result["ids"])
                    except (BoardEditError, LinkError) as exc:
                        result["selectionWarning"] = str(exc)
                if params.get("refill"):
                    self.link.refill_zones()
            result["designId"] = design_id
            return result

        @api.method("board.unplace")
        @_require_link
        def _unplace(params: Dict[str, Any]) -> Dict[str, Any]:
            design_id = str(params.get("designId") or "")
            with placement_lock:
                live, _ = placement_for(design_id, board_key(self.link.board_context()))
                # KiCad Undo can restore these IDs after an unplace.
                return self.link.remove_ids(live["ids"] if live else [])

        @api.method("board.select")
        @_require_link
        def _select(params: Dict[str, Any]) -> Dict[str, Any]:
            design_id = str(params.get("designId") or "")
            live, _ = placement_for(design_id, board_key(self.link.board_context()))
            ids = live["ids"] if live else []
            return {"selected": self.link.select(ids), "available": len(ids)}

        # ---- footprint library --------------------------------------------

        @api.method("library.write")
        def _library_write(params: Dict[str, Any]) -> Dict[str, Any]:
            name = str(params.get("name") or "coil")
            text = str(params.get("text") or "")
            if not text.strip():
                raise RpcError("empty footprint", kind="empty")
            target = params.get("dir") or self.link.project_dir()
            if not target:
                raise RpcError(
                    "No project directory is available -- save the board in KiCad first, "
                    "or use Download instead.",
                    kind="noproject",
                )
            try:
                path = library.write_footprint(target, name, text)
            except (OSError, ValueError) as exc:
                raise RpcError(f"could not write footprint: {exc}", kind="io") from exc
            changed, message = library.ensure_registered(target)
            return {"path": path, "registered": changed, "message": message}

        @api.method("library.list")
        def _library_list(_params: Dict[str, Any]) -> Dict[str, Any]:
            target = self.link.project_dir()
            return {"dir": target, "footprints": library.list_footprints(target or "")}

        # ---- file output ---------------------------------------------------

        @api.method("file.save")
        def _file_save(params: Dict[str, Any]) -> Dict[str, Any]:
            """Write an export next to the project, or into the store dir.

            A local page cannot open a native save dialog, and a Blob download
            lands wherever the browser decides. Putting the file beside the
            board is nearly always what was wanted, and the response says
            exactly where it went so the user is never left hunting.
            """
            name = export_name(params.get("name"))
            text = params.get("text")
            binary = None
            if "base64" in params:
                import base64
                import binascii
                try:
                    binary = base64.b64decode(params["base64"], validate=True)
                except (ValueError, TypeError, binascii.Error) as exc:
                    raise RpcError("invalid binary export", kind="invalid") from exc
            if binary is None and not isinstance(text, str):
                raise RpcError("nothing to save", kind="empty")
            project = self.link.project_dir()
            outdir = os.path.join(project, "planar-studio-exports") if project else os.path.join(self.store.dir, "exports")
            try:
                os.makedirs(outdir, exist_ok=True)
                path = os.path.join(outdir, name)
                with atomic_output(path, binary=binary is not None) as fh:
                    fh.write(binary if binary is not None else text)
            except OSError as exc:
                raise RpcError(f"could not write {name}: {exc}", kind="io") from exc
            return {"path": path, "bytes": len(binary) if binary is not None else len(text.encode("utf-8"))}

        # ---- persistence ---------------------------------------------------

        @api.method("prefs.get")
        def _prefs_get(_params: Dict[str, Any]) -> Dict[str, Any]:
            return self.store.get_prefs()

        @api.method("prefs.set")
        def _prefs_set(params: Dict[str, Any]) -> Dict[str, Any]:
            return self.store.set_prefs(params.get("prefs") or {})

        @api.method("drafts.list")
        def _drafts(_params):
            return {"entries": self.store.drafts()}

        @api.method("drafts.update")
        def _draft(params):
            self.store.update_draft(params.get("id"), params.get("entry"))
            return {"saved": True}

        @api.method("designs.list")
        def _designs_list(_params: Dict[str, Any]) -> Dict[str, Any]:
            return {"designs": self.store.list_designs()}

        @api.method("designs.save")
        def _designs_save(params: Dict[str, Any]) -> Dict[str, Any]:
            design_id = str(params.get("id") or "")
            if not design_id:
                raise RpcError("a design needs an id", kind="badparam")
            revision = self.store.save_design(
                design_id,
                str(params.get("name") or design_id),
                str(params.get("kind") or ""),
                params.get("config") or {},
                params.get("expectedRevision", UNSPECIFIED),
            )
            return {"saved": design_id, "revision": revision}

        @api.method("designs.load")
        def _designs_load(params: Dict[str, Any]) -> Dict[str, Any]:
            entry = self.store.load_design(str(params.get("id") or ""))
            if entry is None:
                raise RpcError("no such design", kind="notfound")
            return entry

        @api.method("designs.delete")
        def _designs_delete(params: Dict[str, Any]) -> Dict[str, Any]:
            return {"deleted": self.store.delete_design(str(params.get("id") or ""),
                                                       params.get("expectedRevision", UNSPECIFIED))}

    # ------------------------------------------------------------- shutdown

    def _shutdown(self) -> None:
        if self.shell is not None:
            self.shell.close()
        self.server.stop()
        self._quit.set()


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    verbose = "--verbose" in argv or bool(os.environ.get("PLANAR_STUDIO_DEBUG"))
    force_browser = "--browser" in argv or bool(os.environ.get("PLANAR_STUDIO_BROWSER"))

    app = Application(verbose=verbose)

    if "--print-url" in argv:
        url = app.server.start()
        app.server.wait_until_ready()
        print(url, flush=True)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            app.server.stop()
        return 0

    app.start(force_browser=force_browser)
    return 0
