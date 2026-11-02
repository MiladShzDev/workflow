import unittest
from unittest.mock import Mock, patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction
from agent.process_manager import ProcessResult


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
        manager = self._manager(self._ok())
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(ComputerUseAction.CLICK, {"x": 10, "y": 20}, 5)

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "helper_completed")
        self.assertIn("not asserted", result.data["verification"]["claim"])

    def test_cancel_reports_only_confirmed_managed_termination(self):
        manager = Mock()
        manager.cancel.return_value = 1
        adapter = MacOSComputerAdapter(process_manager=manager)

        self.assertTrue(adapter.cancel("request-1"))
        manager.cancel.assert_called_once_with("request-1")

        manager.cancel.return_value = 0
        self.assertFalse(adapter.cancel("request-2"))


if __name__ == "__main__":
    unittest.main()
