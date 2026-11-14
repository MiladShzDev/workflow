import unittest
from datetime import datetime

from unittest.mock import Mock, patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter


class MacOSTaskPostconditionCaptureTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MacOSComputerAdapter(process_manager=Mock())

    def test_capture_reads_exact_manifest_condition_from_local_application_state(self):
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            self.adapter,
            "_read_unique_application_process_state",
            return_value=(456, True),
        ) as observe:
            result = self.adapter.capture_task_postcondition(
                request_id="request-task-1",
                application_id="com.example.editor",
                condition="application_focused",
            )

        observe.assert_called_once_with(
            "com.example.editor",
            state_property="frontmost",
            timeout_seconds=15,
            request_id="request-task-1",
            identity_property="bundle identifier",
        )
        self.assertEqual(result["application_id"], "com.example.editor")
        self.assertEqual(result["condition"], "application_focused")
        self.assertIs(result["observed"], True)
        self.assertEqual(result["pid"], 456)
        self.assertEqual(result["source_adapter_id"], "macos.accessibility")
        self.assertEqual(result["capability_id"], "ui.accessibility")
        self.assertEqual(result["capability_operation"], "verify_application_state")
        self.assertIsNotNone(datetime.fromisoformat(result["observed_at"]))

    def test_capture_is_unavailable_off_macos(self):
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Linux"), patch.object(
            self.adapter,
            "_read_unique_application_process_state",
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
            self.adapter,
            "_read_unique_application_process_state",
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
