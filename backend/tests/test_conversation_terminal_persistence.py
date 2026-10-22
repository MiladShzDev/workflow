import unittest

from api.task import _terminal_response_text


class ConversationTerminalPersistenceTests(unittest.TestCase):
    def test_extracts_response_from_task_runner_status_data(self):
        status = {
            "id": "request-1",
            "status": "completed",
            "data": {"success": True, "status": "completed", "response": "Actual assistant answer"},
        }
        self.assertEqual(_terminal_response_text(status), "Actual assistant answer")

    def test_supports_legacy_response_envelope(self):
        self.assertEqual(_terminal_response_text({"response": {"content": "Legacy answer"}}), "Legacy answer")

    def test_returns_none_when_no_response_is_available(self):
        self.assertIsNone(_terminal_response_text({"status": "failed"}))


if __name__ == "__main__":
    unittest.main()
