import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agent.process_manager import ProcessManager


class ProcessManagerTests(unittest.TestCase):
    def test_runs_without_shell_and_captures_output(self):
        with tempfile.TemporaryDirectory() as directory:
            result = ProcessManager().run("python", ["-c", "print('ok')"], Path(directory), 10)
        self.assertTrue(result.success)
        self.assertEqual(result.return_code, 0)
        self.assertIn("ok", result.stdout)

    def test_reports_stdout_and_stderr_truncation(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            for stream in ("stdout", "stderr"):
                code = (
                    "import sys; "
                    f"sys.{stream}.write('x' * {manager.MAX_OUTPUT_BYTES + 1})"
                )
                result = manager.run(sys.executable, ["-c", code], Path(directory), 10)
                self.assertTrue(result.success)
                self.assertTrue(result.output_truncated)
                self.assertEqual(
                    len(getattr(result, stream).encode("utf-8")),
                    manager.MAX_OUTPUT_BYTES,
                )

    def test_reports_output_at_exact_limit_as_not_truncated(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            code = f"import sys; sys.stdout.write('x' * {manager.MAX_OUTPUT_BYTES})"
            result = manager.run(sys.executable, ["-c", code], Path(directory), 10)
        self.assertTrue(result.success)
        self.assertFalse(result.output_truncated)
        self.assertEqual(len(result.stdout.encode("utf-8")), manager.MAX_OUTPUT_BYTES)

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

    def test_request_cancellation_latches_before_child_registration(self):
        manager = ProcessManager()
        self.assertTrue(manager.cancel_request("request-latched"))

        with tempfile.TemporaryDirectory() as directory:
            token = manager.set_request_id("request-latched")
            try:
                with patch("agent.process_manager.subprocess.Popen") as popen:
                    result = manager.run(
                        sys.executable, ["-c", "print('must not run')"],
                        Path(directory), 10,
                    )
                popen.assert_not_called()
            finally:
                manager.reset_request_id(token)

        self.assertFalse(result.success)
        self.assertTrue(result.cancelled)
        self.assertFalse(result.process_started)
        self.assertIn("request-latched", manager._cancelled_requests)

    def test_cancellation_tombstone_capacity_rejects_new_ids_without_evicting_live_entries(self):
        manager = ProcessManager()
        manager.MAX_CANCELLATION_TOMBSTONES = 2

        self.assertTrue(manager.latch_cancel_request("request-one"))
        self.assertTrue(manager.latch_cancel_request("request-two"))
        self.assertFalse(manager.latch_cancel_request("request-three"))
        self.assertEqual(set(manager._cancelled_requests), {"request-one", "request-two"})

        # Re-latching an existing request remains idempotent at capacity.
        self.assertTrue(manager.latch_cancel_request("request-one"))
        self.assertEqual(len(manager._cancelled_requests), 2)

    def test_active_request_cancellation_has_reserved_tombstone_capacity(self):
        manager = ProcessManager()
        manager.MAX_CANCELLATION_TOMBSTONES = 2
        manager._processes["active-request"] = {Mock()}

        self.assertTrue(manager.latch_cancel_request("inactive-one"))
        self.assertFalse(manager.latch_cancel_request("inactive-two"))
        self.assertTrue(manager.latch_cancel_request("active-request"))
        self.assertIn("active-request", manager._cancelled_requests)
        self.assertLessEqual(len(manager._cancelled_requests), manager.MAX_CANCELLATION_TOMBSTONES)

    def test_expired_deadline_prevents_process_spawn(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            with patch("agent.process_manager.subprocess.Popen") as popen:
                result = manager.run(
                    sys.executable, ["-c", "print('must not run')"],
                    Path(directory), 10, deadline_epoch=time.time() - 1,
                )
            popen.assert_not_called()

        self.assertFalse(result.success)
        self.assertTrue(result.deadline_expired)
        self.assertFalse(result.process_started)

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

    def test_request_scoped_terminal_results_are_bounded_and_cleaned(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            token = manager.set_request_id("request-terminal")
            try:
                result = manager.run(
                    sys.executable,
                    ["-c", "print('terminal evidence')"],
                    Path(directory),
                    10,
                    capture_terminal_evidence=True,
                )
            finally:
                manager.reset_request_id(token)

        self.assertTrue(result.success)
        records = manager.read_terminal_results("request-terminal")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].executable, Path(sys.executable).name)
        self.assertIn("terminal evidence", records[0].stdout)
        self.assertFalse(records[0].output_truncated)
        self.assertEqual(manager.read_terminal_results("another-request"), ())
        self.assertEqual(manager.clear_terminal_results("request-terminal"), 1)
        self.assertEqual(manager.read_terminal_results("request-terminal"), ())

    def test_terminal_result_output_is_truncated_per_stream(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            token = manager.set_request_id("request-large-output")
            try:
                result = manager.run(
                    sys.executable,
                    ["-c", "print('x' * 4096)"],
                    Path(directory),
                    10,
                    capture_terminal_evidence=True,
                )
            finally:
                manager.reset_request_id(token)

        self.assertTrue(result.success)
        record, = manager.read_terminal_results("request-large-output")
        self.assertLessEqual(len(record.stdout.encode("utf-8")), manager.MAX_TERMINAL_STREAM_BYTES)
        self.assertTrue(record.output_truncated)

    def test_active_process_snapshot_is_request_scoped_and_metadata_only(self):
        manager = ProcessManager()
        results = []

        def run_process(directory):
            token = manager.set_request_id("request-snapshot")
            try:
                results.append(
                    manager.run(
                        sys.executable,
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
            snapshots = ()
            while not snapshots and time.monotonic() < deadline:
                snapshots = manager.snapshot_active_processes("request-snapshot")
                time.sleep(0.01)
            self.assertEqual(len(snapshots), 1)
            snapshot, = snapshots
            self.assertEqual(snapshot.executable, Path(sys.executable).name)
            self.assertEqual(snapshot.state, "running")
            self.assertGreater(snapshot.process_id, 0)
            self.assertEqual(manager.snapshot_active_processes("other-request"), ())
            self.assertFalse(hasattr(snapshot, "arguments"))
            self.assertFalse(hasattr(snapshot, "cwd"))
            self.assertEqual(manager.cancel("request-snapshot"), 1)
            worker.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertEqual(manager.active_count(), 0)
        self.assertEqual(len(results), 1)

    def test_expired_terminal_results_are_physically_purged(self):
        manager = ProcessManager()
        manager.TERMINAL_RESULTS_TTL_SECONDS = 0.0
        with tempfile.TemporaryDirectory() as directory:
            token = manager.set_request_id("request-expired")
            try:
                result = manager.run(
                    sys.executable,
                    ["-c", "print('expires')"],
                    Path(directory),
                    10,
                    capture_terminal_evidence=True,
                )
            finally:
                manager.reset_request_id(token)

        self.assertTrue(result.success)
        self.assertEqual(manager.cleanup_expired_terminal_results(), 1)
        self.assertEqual(manager.read_terminal_results("request-expired"), ())

    def test_terminal_results_are_not_retained_without_explicit_opt_in(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            token = manager.set_request_id("request-no-capture")
            try:
                result = manager.run(
                    sys.executable,
                    ["-c", "print('private helper output')"],
                    Path(directory),
                    10,
                )
            finally:
                manager.reset_request_id(token)

        self.assertTrue(result.success)
        self.assertEqual(manager.read_terminal_results("request-no-capture"), ())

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

    def test_request_mutation_guard_rejects_cancelled_and_expired_admission(self):
        manager = ProcessManager()
        calls = []
        self.assertTrue(manager.cancel_request("request-mutation-cancelled"))
        with self.assertRaises(RuntimeError):
            manager.run_with_request_mutation_guard(
                "request-mutation-cancelled",
                time.time() + 30,
                lambda: calls.append("cancelled"),
            )
        with self.assertRaises(TimeoutError):
            manager.run_with_request_mutation_guard(
                "request-mutation-expired",
                time.time() - 1,
                lambda: calls.append("expired"),
            )
        self.assertEqual(calls, [])

    def test_request_mutation_step_rejects_deadline_elapsed_after_admission(self):
        manager = ProcessManager()
        entered = threading.Event()
        calls = []
        deadline = time.time() + 0.3

        def mutation():
            entered.set()
            time.sleep(0.35)
            ProcessManager.run_current_mutation_step(
                lambda: calls.append("late-side-effect")
            )

        with self.assertRaises(TimeoutError):
            manager.run_with_request_mutation_guard(
                "request-mutation-step-deadline",
                deadline,
                mutation,
            )

        self.assertTrue(entered.is_set())
        self.assertEqual(calls, [])

    def test_request_mutation_guard_allows_cancellation_between_syscalls(self):
        manager = ProcessManager()
        callback_entered = threading.Event()
        release_callback = threading.Event()
        cancellation_finished = threading.Event()
        failures = []
        calls = []

        def mutation():
            callback_entered.set()
            self.assertTrue(release_callback.wait(timeout=5))
            ProcessManager.run_current_mutation_step(
                lambda: calls.append("late-side-effect")
            )

        def run_mutation():
            try:
                manager.run_with_request_mutation_guard(
                    "request-mutation-between-steps",
                    time.time() + 30,
                    mutation,
                )
            except RuntimeError as exc:
                failures.append(exc)

        worker = threading.Thread(target=run_mutation)
        worker.start()
        self.assertTrue(callback_entered.wait(timeout=5))
        canceller = threading.Thread(
            target=lambda: (
                manager.latch_cancel_request("request-mutation-between-steps"),
                cancellation_finished.set(),
            )
        )
        canceller.start()
        self.assertTrue(cancellation_finished.wait(timeout=5))
        release_callback.set()
        worker.join(timeout=5)
        canceller.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertFalse(canceller.is_alive())
        self.assertEqual(calls, [])
        self.assertEqual(len(failures), 1)
        self.assertIsInstance(failures[0], RuntimeError)

    def test_request_mutation_step_serializes_cancellation_with_one_syscall(self):
        manager = ProcessManager()
        syscall_entered = threading.Event()
        release_syscall = threading.Event()
        cancellation_started = threading.Event()
        cancellation_finished = threading.Event()
        failures = []
        calls = []

        def syscall():
            syscall_entered.set()
            self.assertTrue(release_syscall.wait(timeout=5))
            calls.append("first-syscall")

        def mutation():
            ProcessManager.run_current_mutation_step(syscall)
            self.assertTrue(cancellation_finished.wait(timeout=5))
            ProcessManager.run_current_mutation_step(
                lambda: calls.append("second-syscall")
            )

        def run_mutation():
            try:
                manager.run_with_request_mutation_guard(
                    "request-mutation-step-race",
                    time.time() + 30,
                    mutation,
                )
            except RuntimeError as exc:
                failures.append(exc)

        worker = threading.Thread(target=run_mutation)
        worker.start()
        self.assertTrue(syscall_entered.wait(timeout=5))

        def cancel_request():
            cancellation_started.set()
            manager.latch_cancel_request("request-mutation-step-race")
            cancellation_finished.set()

        canceller = threading.Thread(target=cancel_request)
        canceller.start()
        self.assertTrue(cancellation_started.wait(timeout=5))
        self.assertFalse(cancellation_finished.wait(timeout=0.05))
        release_syscall.set()
        worker.join(timeout=5)
        canceller.join(timeout=5)

        self.assertFalse(worker.is_alive())
        self.assertFalse(canceller.is_alive())
        self.assertTrue(cancellation_finished.is_set())
        self.assertEqual(calls, ["first-syscall"])
        self.assertEqual(len(failures), 1)
        self.assertIsInstance(failures[0], RuntimeError)

