import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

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
        self.assertFalse(result.cancelled)
        self.assertIsNotNone(result.return_code)

    def test_cancellation_terminates_process_and_marks_result(self):
        manager = ProcessManager()
        results = []

        def run_process(directory: str):
            token = manager.set_request_id("request-cancel")
            try:
                results.append(
                    manager.run(
                        "python",
                        ["-c", "import time; time.sleep(30)"],
                        Path(directory),
                        30,
                    )
                )
            finally:
                manager.reset_request_id(token)

        with tempfile.TemporaryDirectory() as directory:
            worker = threading.Thread(target=run_process, args=(directory,))
            worker.start()
            deadline = time.monotonic() + 5
            while manager.active_count() != 1 and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(manager.active_count(), 1)
            self.assertEqual(manager.cancel("request-cancel"), 1)
            worker.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].success)
        self.assertTrue(results[0].cancelled)
        self.assertFalse(results[0].timed_out)
        self.assertEqual(manager.active_count(), 0)

    def test_already_exited_process_is_not_reported_as_cancelled(self):
        process = Mock()
        process.poll.return_value = 0

        self.assertFalse(ProcessManager._terminate_process_group(process))
        process.wait.assert_not_called()

    def test_cancel_without_active_child_does_not_leave_stale_request_marker(self):
        manager = ProcessManager()

        self.assertEqual(manager.cancel("request-not-running"), 0)
        self.assertNotIn("request-not-running", manager._cancelled_requests)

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

    def test_runs_with_bounded_stdin_without_shell(self):
        payload = "سلام 👋 e\u0301".encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            result = ProcessManager().run(
                "python",
                ["-c", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
                Path(directory),
                10,
                input_data=payload,
            )
        self.assertTrue(result.success)
        self.assertEqual(result.stdout, payload.decode("utf-8"))

    def test_rejects_oversized_or_non_bytes_stdin(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProcessManager()
            oversized = manager.run(
                "python", ["-c", "pass"], Path(directory), 10,
                input_data=b"x" * (manager.MAX_INPUT_BYTES + 1),
            )
            invalid = manager.run(
                "python", ["-c", "pass"], Path(directory), 10,
                input_data="not-bytes",
            )
        self.assertFalse(oversized.success)
        self.assertFalse(invalid.success)
        self.assertEqual(oversized.message, invalid.message)

    def test_stdin_process_cancellation_terminates_child_and_cleans_registry(self):
        manager = ProcessManager()
        results = []
        payload = b"request-scoped unicode payload"

        def run_process(directory: str):
            ready_file = Path(directory) / "stdin-consumed"
            child_code = (
                "import pathlib, sys, time; "
                "payload = sys.stdin.buffer.read(); "
                f"pathlib.Path({str(ready_file)!r}).write_text(str(len(payload))); "
                "time.sleep(30)"
            )
            token = manager.set_request_id("request-stdin-cancel")
            try:
                results.append(
                    manager.run(
                        sys.executable,
                        ["-c", child_code],
                        Path(directory),
                        30,
                        input_data=payload,
                    )
                )
            finally:
                manager.reset_request_id(token)

        with tempfile.TemporaryDirectory() as directory:
            ready_file = Path(directory) / "stdin-consumed"
            worker = threading.Thread(target=run_process, args=(directory,))
            worker.start()
            deadline = time.monotonic() + 5
            while not ready_file.exists() and time.monotonic() < deadline:
                time.sleep(0.01)

            self.assertTrue(ready_file.exists(), "child did not consume stdin before cancellation")
            self.assertEqual(ready_file.read_text(), str(len(payload)))
            self.assertEqual(manager.active_count(), 1)
            self.assertEqual(manager.cancel("request-stdin-cancel"), 1)
            worker.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].success)
        self.assertTrue(results[0].cancelled)
        self.assertFalse(results[0].timed_out)
        self.assertEqual(manager.active_count(), 0)
