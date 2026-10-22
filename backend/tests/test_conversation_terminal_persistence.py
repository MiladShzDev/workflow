import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from api.task import _terminal_response_text, create_task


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

    def test_invalid_conversation_id_returns_controlled_error_before_runner(self):
        runner = AsyncMock()
        with patch("api.task.runner", runner):
            result = asyncio.run(create_task({"task": "hello", "conversation_id": "invalid-id"}))
        self.assertEqual(result["status"], "invalid_request")
        runner.run.assert_not_awaited()

    def test_empty_conversation_id_is_rejected(self):
        result = asyncio.run(create_task({"task": "hello", "conversation_id": "  "}))
        self.assertEqual(result["status"], "invalid_request")


if __name__ == "__main__":
    unittest.main()
