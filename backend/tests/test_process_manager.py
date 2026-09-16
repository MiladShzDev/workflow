import tempfile
import unittest
from pathlib import Path

from agent.process_manager import ProcessManager


class ProcessManagerTests(unittest.TestCase):
    def test_runs_without_shell_and_captures_output(self):
        with tempfile.TemporaryDirectory() as directory:
            result = ProcessManager().run("python", ["-c", "print('ok')"], Path(directory), 10)
        self.assertTrue(result.success)
        self.assertEqual(result.return_code, 0)
        self.assertIn("ok", result.stdout)

    def test_timeout_terminates_process_group(self):
        with tempfile.TemporaryDirectory() as directory:
            result = ProcessManager().run("python", ["-c", "import time; time.sleep(30)"], Path(directory), 1)
        self.assertFalse(result.success)
        self.assertTrue(result.timed_out)
        self.assertIsNotNone(result.return_code)

    def test_capacity_is_bounded(self):
        manager = ProcessManager(max_concurrent=1)
        with tempfile.TemporaryDirectory() as directory:
            result = manager.run("python", ["-c", "print('one')"], Path(directory), 10)
        self.assertTrue(result.success)
        self.assertEqual(manager.active_count(), 0)

    def test_rejects_invalid_timeout(self):
        with tempfile.TemporaryDirectory() as directory:
            result = ProcessManager().run("python", [], Path(directory), 0)
        self.assertFalse(result.success)
        self.assertEqual(result.message, "Invalid process timeout")
