"""Connection behavior against a real IPC socket with a scripted KiCad."""
import os
import stat
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from planar_studio import kicad_link as k
from planar_studio import library
from planar_studio.app import export_name
from planar_studio.store import atomic_output
from planar_studio.window import Shell


class ProjectFolderTests(unittest.TestCase):
    def folder(self, path):
        link = k.KiCadLink()
        link._board = lambda: SimpleNamespace(
            document=SimpleNamespace(board_filename="demo.kicad_pcb"),
            get_project=lambda: SimpleNamespace(name="demo", path=path))
        return link.project_dir()

    def test_project_path_is_the_project_folder_itself(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory, "board")
            project.mkdir()
            for reported in (str(project), str(project) + os.sep, str(project / "demo.kicad_pro")):
                self.assertEqual(self.folder(reported), str(project))
        self.assertIsNone(self.folder(""))
        self.assertIsNone(self.folder(str(project)), "The folder no longer exists")

    def test_footprint_lands_beside_the_board(self):
        with tempfile.TemporaryDirectory() as directory:
            path = library.write_footprint(directory, "L1", "(footprint)")
            self.assertEqual(Path(path).parent.parent, Path(directory))
            self.assertTrue(library.ensure_registered(directory)[0])
            self.assertFalse(library.ensure_registered(directory)[0])
            Path(directory, "fp-lib-table").write_bytes(b"(fp_lib_table \xff\xfe)")
            self.assertFalse(library.ensure_registered(directory)[0])


class OutputTests(unittest.TestCase):
    def test_export_names_are_portable(self):
        for requested, expected in {
            "coil:v2.kicad_mod": "coil_v2.kicad_mod", "../../escape.txt": "escape.txt", "/etc/passwd": "etc_passwd",
            "A/B.svg": "A_B.svg", "..": "export.txt", None: "export.txt", "con.txt": "_con.txt", "Spüle.svg": "Spüle.svg",
        }.items():
            self.assertEqual(export_name(requested), expected)
        self.assertTrue(export_name("x" * 400 + ".kicad_pcb").endswith(".kicad_pcb"))
        self.assertLessEqual(len(export_name("x" * 400 + ".kicad_pcb")), 200)

    @unittest.skipIf(os.name == "nt", "POSIX permissions")
    def test_exports_keep_ordinary_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path, plain = Path(directory, "a.txt"), Path(directory, "b.txt")
            plain.write_text("x")
            with atomic_output(str(path)) as stream:
                stream.write("x")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), stat.S_IMODE(plain.stat().st_mode))
            path.chmod(0o640)
            with atomic_output(str(path)) as stream:
                stream.write("y")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)

    def test_quit_closes_the_native_window(self):
        shell = Shell("http://127.0.0.1/")
        window = shell._window = Mock()
        shell.close()
        window.destroy.assert_called_once()
        self.assertTrue(shell._closed.is_set())


@unittest.skipUnless(k.HAVE_KIPY, "Install requirements.txt to test the KiCad connection")
class ConnectionTests(unittest.TestCase):
    """KiCad answers one request at a time, slowly when it edits a board."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.address = f"ipc://{directory.name}/api.sock" if os.name != "nt" else f"ipc://planar-{os.getpid()}"
        environment = patch.dict(os.environ, {"KICAD_API_SOCKET": self.address})
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop("KICAD_API_TOKEN", None)
        self.delay = 0.8
        self.has_board = True
        self.start()

    def start(self):
        import pynng
        self.server = pynng.Rep0(listen=self.address)
        self.addCleanup(self.server.close)
        threading.Thread(target=self.serve, args=(self.server,), daemon=True).start()

    def serve(self, server):
        import pynng
        from google.protobuf.empty_pb2 import Empty
        from kipy.proto.common import ApiRequest, ApiResponse, ApiStatusCode
        from kipy.proto.common.commands import base_commands_pb2, editor_commands_pb2
        while True:
            try:
                request = ApiRequest()
                request.ParseFromString(server.recv())
                kind = request.message.TypeName().rsplit(".", 1)[-1]
                message = Empty()
                if kind == "GetVersion":
                    message = base_commands_pb2.GetVersionResponse()
                    message.version.major = 9
                elif kind == "GetOpenDocuments":
                    message = editor_commands_pb2.GetOpenDocumentsResponse()
                    if self.has_board:
                        message.documents.add().board_filename = "demo.kicad_pcb"
                elif kind == "GetItems":
                    time.sleep(self.delay / 4)
                    message = editor_commands_pb2.GetItemsResponse()
                    message.status = 1
                response = ApiResponse()
                response.status.status = ApiStatusCode.AS_OK
                response.message.Pack(message)
                server.send(response.SerializeToString())
            except pynng.exceptions.NNGException:
                return

    def test_status_polls_do_not_cancel_a_board_operation(self):
        link, outcome = k.KiCadLink(), {}
        self.assertTrue(link.state().has_board)

        def work():
            try:
                outcome["ids"] = link.placement_item_ids()
            except Exception as exc:
                outcome["error"] = exc

        thread = threading.Thread(target=work)
        thread.start()
        while thread.is_alive():
            state = link.state()
            self.assertTrue(state.connected and state.has_board, state.error)
            time.sleep(0.03)
        self.assertEqual(outcome, {"ids": set()})

    def test_board_operations_outlast_the_status_timeout(self):
        self.delay = 2
        with patch.object(k, "STATUS_TIMEOUT_MS", 300):
            link = k.KiCadLink()
            self.assertEqual(link.placement_item_ids(), set())

    def test_a_lost_connection_is_reported_and_recovers(self):
        with patch.object(k, "STATUS_TIMEOUT_MS", 300):
            link = k.KiCadLink()
            self.assertTrue(link.state().connected)
            self.server.close()
            lost = link.state()
            self.assertFalse(lost.connected)
            self.assertTrue(lost.error)
            self.start()
            link._last_attempt = 0
            self.assertTrue(link.state().connected)

    def test_no_open_board_is_a_plain_answer(self):
        self.has_board = False
        link = k.KiCadLink()
        state = link.state()
        self.assertTrue(state.connected)
        self.assertFalse(state.has_board)
        self.assertIsNone(link.project_dir())
        with self.assertRaisesRegex(k.LinkError, "No board"):
            link.board_context()


if __name__ == "__main__":
    unittest.main()
