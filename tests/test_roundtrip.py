"""Selection, edit detection and Undo without requiring a running editor."""
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from planar_studio.app import Application
from planar_studio.server import RpcError
from planar_studio.kicad_link import KiCadLink, item_digest


def item(identifier, body):
    return SimpleNamespace(id=identifier, proto=SimpleNamespace(
        SerializeToString=lambda deterministic: body.encode()))


class RoundTrip(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        with patch.object(KiCadLink, "settings_dir", return_value=directory.name):
            self.app = Application()
        self.items = [item("a", "original"), item("b", "via")]
        link = self.app.link
        link.board_context = lambda: {"name": "demo", "selectionIds": ["a", "b"]}
        link.board_snapshot = lambda: {"name": "demo", "text": "board"}
        link.placement_item_ids = lambda: {x.id for x in self.items}
        link._board = lambda: None
        link._placement_items = lambda _, ids: [x for x in self.items if x.id in ids]
        self.app.store.record_placement("coil", "demo", ["a", "b"], {
            "designConfig": {"turns": 7}, "itemDigest": item_digest(self.items)})

    def live(self):
        return self.app.api.call("board.snapshot", {"designId": "coil"})["previousPlacement"]

    def test_manual_edit_cannot_be_replaced_as_an_ordinary_update(self):
        self.items[0] = item("a", "moved")
        snap = self.app.api.call("board.snapshot", {"designId": "coil"})
        request = {"placement": {"designId": "coil", "vias": [{"x": 2, "y": 3}]},
                   "expectedSnapshot": snap["revision"], "replace": True}
        with self.assertRaisesRegex(RpcError, "protected"):
            self.app.api.call("board.place", request)

    def test_changed_missing_and_undo(self):
        self.items.reverse()
        self.assertEqual(self.live()["editState"], "unchanged")
        context = self.app.api.call("board.context", {})
        self.assertEqual(context["selectedDesign"], "coil")
        self.assertNotIn("designConfig", context["placements"][0]["meta"])
        self.items[1] = item("a", "changed width")
        self.assertEqual(self.live()["editState"], "changed")
        self.items.pop()
        self.assertEqual(self.live()["missingCount"], 1)
        self.app.store.record_placement("coil", "demo", ["new"], {"designConfig": {"turns": 9}})
        self.assertEqual(self.live()["meta"]["designConfig"]["turns"], 7)
        self.items = [item("new", "new")]
        self.assertEqual(self.live()["editState"], "unknown")
        self.assertEqual(self.live()["meta"]["designConfig"]["turns"], 9)

    def test_portable_association(self):
        extra = item("c", "second coil")
        self.items.append(extra)
        record = {"designId": "remote", "ids": ["c"],
                  "meta": {"designConfig": {"turns": 6}, "itemDigest": "stale"}}
        with self.assertRaises(RpcError):
            self.app.api.call("board.bind", {"placement": record})
        record["meta"]["itemDigest"] = item_digest([extra])
        self.assertEqual(self.app.api.call("board.bind", {"placement": record})["count"], 1)
        with self.assertRaises(RpcError):
            self.app.api.call("board.bind", {"placement": {**record, "designId": "different"}})
        snap = self.app.api.call("board.snapshot", {"designId": "remote"})
        self.assertEqual(snap["previousPlacement"]["editState"], "unchanged")
        with self.assertRaises(RpcError):
            self.app.api.call("board.highlight", {"designId": "remote", "revision": "stale", "ids": ["c"]})

    def test_failed_export_keeps_last_complete_file(self):
        self.app.link.project_dir = lambda: None
        save = lambda text: self.app.api.call("file.save", {"name": "design.json", "text": text})
        output = Path(save('{"revision": 1}')["path"])

        def fail(tmp, target):
            self.assertEqual(Path(target), output)
            self.assertEqual(output.read_text(), '{"revision": 1}')
            self.assertEqual(Path(tmp).read_text(), '{"revision": 2}')
            raise OSError("disk full")

        with patch("planar_studio.store.os.replace", side_effect=fail):
            with self.assertRaisesRegex(RpcError, "disk full"):
                save('{"revision": 2}')
        self.assertEqual(list(output.parent.iterdir()), [output])
        self.assertEqual(output.read_text(), '{"revision": 1}')
        save('{"revision": 3}')
        self.assertEqual(output.read_text(), '{"revision": 3}')

    def test_mixed_selection(self):
        self.items.append(item("other", "x"))
        self.app.store.record_placement("other", "demo", ["other"])
        self.app.link.board_context = lambda: {"name":"demo", "selectionIds":["a", "other"]}
        context = self.app.api.call("board.context", {})
        self.assertTrue(context["ambiguousSelection"])
        self.assertIsNone(context["selectedDesign"])
