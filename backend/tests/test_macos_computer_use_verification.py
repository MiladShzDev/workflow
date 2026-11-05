import unittest
from unittest.mock import Mock, patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction
from agent.process_manager import ProcessManager, ProcessResult


class MacOSPostActionVerificationTests(unittest.TestCase):
    def _manager(self, *results):
        manager = Mock()
        manager.run.side_effect = list(results)
        return manager

    def _ok(self, stdout=""):
        return ProcessResult(True, "Process completed successfully", stdout, "", 0)

    def test_launch_is_reported_verified_only_when_application_is_running(self):
        manager = self._manager(self._ok(), self._ok("true\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "verified")
        self.assertEqual(result.data["verification"]["property"], "running")
        self.assertEqual(manager.run.call_count, 2)

    def test_focus_requires_frontmost_state_confirmation(self):
        manager = self._manager(self._ok(), self._ok("false\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "mismatch")
        self.assertEqual(result.data["verification"]["property"], "frontmost")

    def test_close_requires_application_to_be_absent(self):
        manager = self._manager(self._ok(), self._ok("false\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.CLOSE_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "verified")
        self.assertEqual(result.data["verification"]["property"], "closed")

    def test_verification_failure_is_not_reported_as_success(self):
        manager = self._manager(self._ok(), ProcessResult(
            False, "permission denied", "", "permission denied", 1
        ))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertFalse(result.success)
        self.assertIn("could not establish", result.message)

    def test_pointer_action_reports_helper_completion_not_visual_verification(self):
        manager = self._manager(self._ok("4321\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)
        parameters = {
            "x": 10,
            "y": 20,
            "target_application": "TextEdit",
            "observation_ref": "o" * 43,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "button-1",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
        }

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch.object(adapter, "revalidate_observation_target", return_value=True):
            result = adapter.execute(ComputerUseAction.CLICK, parameters, 5)

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "helper_completed")
        self.assertIn("not asserted", result.data["verification"]["claim"])
        self.assertEqual(result.data["verification"]["target_application"], "TextEdit")
        self.assertEqual(result.data["verification"]["target_pid"], 4321)

    def test_cancel_reports_only_confirmed_managed_termination(self):
        manager = Mock()
        manager.cancel.return_value = 1
        adapter = MacOSComputerAdapter(process_manager=manager)

        self.assertTrue(adapter.cancel("request-1"))
        manager.cancel.assert_called_once_with("request-1")

        manager.cancel.return_value = 0
        self.assertFalse(adapter.cancel("request-2"))


    def test_action_executor_carries_exact_request_id_into_managed_os_process(self):
        import sys
        import threading
        import time
        from pathlib import Path
        from types import SimpleNamespace

        from agent.actions.computer_use import ComputerUseActionExecutor
        from agent.computer_use.models import ComputerUseResult
        from agent.process_manager import ProcessManager

        manager = ProcessManager(max_concurrent=1)
        started = threading.Event()
        results = []

        class Engine:
            def execute(self, _request):
                started.set()
                managed = manager.run(
                    sys.executable, ["-c", "import time; time.sleep(30)"],
                    Path.cwd(), 30
                )
                return ComputerUseResult(
                    managed.success, managed.message, {}, cancelled=managed.cancelled
                )

        executor = ComputerUseActionExecutor(Engine())
        request = SimpleNamespace(
            request_id="computer-use-cancel-test",
            parameters={
                "action": "click",
                "parameters": {"x": 1, "y": 1, "target_application": "TextEdit"},
                "timeout_seconds": 30,
            },
        )
        worker = threading.Thread(target=lambda: results.append(executor.execute(request)))
        worker.start()
        self.assertTrue(started.wait(timeout=2))

        deadline = time.monotonic() + 3
        while manager.active_count() == 0 and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(manager.active_count(), 1)
        self.assertEqual(manager.cancel("computer-use-cancel-test"), 1)
        worker.join(timeout=3)

        self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].success)
        manager.shutdown if hasattr(manager, "shutdown") else None


if __name__ == "__main__":
    unittest.main()
