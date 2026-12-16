import tempfile
import unittest
from pathlib import Path

from agent.computer_use.terminal import TerminalProcessBoundary, TerminalProcessRequest
from agent.process_manager import ProcessResult
from agent.workspace import WorkspaceManager


class _RecordingProcessManager:
    def __init__(self):
        self.calls = []

    def run(self, executable, arguments, cwd, timeout):
        self.calls.append((executable, list(arguments), cwd, timeout))
        return ProcessResult(True, "ok", "stdout", "", 0)


class TerminalProcessBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = WorkspaceManager()
        self.workspace.set_workspace(self.temp_dir.name)
        self.manager = _RecordingProcessManager()
        self.boundary = TerminalProcessBoundary(self.manager, self.workspace)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_delegates_allowlisted_process_once(self):
        result = self.boundary.execute(
            TerminalProcessRequest("flutter", ["--version"], ".", 10)
        )
        self.assertTrue(result.success)
        self.assertEqual(len(self.manager.calls), 1)
        executable, arguments, cwd, timeout = self.manager.calls[0]
        self.assertEqual(executable, "flutter")
        self.assertEqual(arguments, ["--version"])
        self.assertEqual(cwd, Path(self.temp_dir.name).resolve())
        self.assertEqual(timeout, 10)

    def test_rejects_untrusted_executable_without_delegation(self):
        result = self.boundary.execute(
            TerminalProcessRequest("sh", ["-c", "touch escaped"], ".", 10)
        )
        self.assertFalse(result.success)
        self.assertEqual(self.manager.calls, [])

    def test_rejects_workspace_escape(self):
        result = self.boundary.execute(
            TerminalProcessRequest("dart", ["--version"], "../", 10)
        )
        self.assertFalse(result.success)
        self.assertIn("outside workspace", result.message)
        self.assertEqual(self.manager.calls, [])

    def test_rejects_symlink_working_directory(self):
        root = Path(self.temp_dir.name)
        real = root / "real"
        real.mkdir()
        (root / "link").symlink_to(real, target_is_directory=True)
        result = self.boundary.execute(
            TerminalProcessRequest("dart", [], "link", 10)
        )
        self.assertFalse(result.success)
        self.assertIn("outside workspace", result.message)
        self.assertEqual(self.manager.calls, [])

    def test_timeout_is_bounded(self):
        result = self.boundary.execute(
            TerminalProcessRequest("flutter", [], ".", 601)
        )
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Invalid process timeout")
        self.assertEqual(self.manager.calls, [])


if __name__ == "__main__":
    unittest.main()
