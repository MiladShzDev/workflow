import unittest
from datetime import datetime

from unittest.mock import Mock, patch

from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.macos_adapter import MacOSComputerAdapter


class MacOSTaskPostconditionCaptureTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter(process_manager=Mock())
        self.observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.example.editor",
            "condition": "application_focused",
            "observed": True,
            "pid": 456,
            "process_instance_id": "456:1793872800000",
            "observed_at": "2026-11-15T10:00:00+00:00",
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }

    def test_capture_uses_exact_ax_postcondition_and_process_instance(self):
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            MacOSAccessibilityObserver,
            "capture_task_postcondition",
            return_value=self.observation,
        ) as observe, patch.object(
            self.adapter,
            "_read_unique_application_process_state",
        ) as system_events:
            result = self.adapter.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.example.editor",
                condition="application_focused",
            )

        observe.assert_called_once_with(
            request_id="request-task-1",
            application_id="com.example.editor",
            condition="application_focused",
            timeout_seconds=15,
        )
        system_events.assert_not_called()
        self.assertEqual(result["schema_version"], 1)
        self.assertEqual(result["application_id"], "com.example.editor")
        self.assertEqual(result["condition"], "application_focused")
        self.assertIs(result["observed"], True)
        self.assertEqual(result["pid"], 456)
        self.assertEqual(result["process_instance_id"], "456:1793872800000")
        self.assertEqual(result["source_adapter_id"], "macos.accessibility")
        self.assertEqual(result["capability_id"], "ui.accessibility")
        self.assertEqual(result["capability_operation"], "verify_application_state")
        self.assertIsNotNone(datetime.fromisoformat(result["observed_at"]))

    def test_capture_is_unavailable_off_macos(self):
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux"), patch.object(
            MacOSAccessibilityObserver,
            "capture_task_postcondition",
        ) as observe:
            result = self.adapter.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.example.editor",
                condition="application_running",
            )
        self.assertIsNone(result)
        observe.assert_not_called()

    def test_capture_rejects_unsupported_condition(self):
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            MacOSAccessibilityObserver,
            "capture_task_postcondition",
        ) as observe:
            result = self.adapter.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.example.editor",
                condition="window_contains_text",
            )
        self.assertIsNone(result)
        observe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
