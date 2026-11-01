import asyncio
import unittest
from unittest.mock import patch

from api import task as task_api


class _RequestManager:
    TERMINAL_STATUSES = {"completed", "failed", "cancelled"}

    def __init__(self):
        self.state = {"id": "local-request-1", "status": "queued"}

    def get(self, request_id):
        if request_id != "local-request-1":
            return None
        return dict(self.state)


class _Runner:
    def __init__(self):
        self.request_manager = _RequestManager()

    def get_status(self, request_id):
        return self.request_manager.get(request_id)

    def cancel(self, request_id):
        if request_id != "local-request-1" or self.request_manager.state["status"] != "queued":
            return False
        self.request_manager.state["status"] = "cancelled"
        return True


class TaskApiLocalInferenceCancellationTests(unittest.TestCase):
    def test_cancel_task_signals_the_matching_local_inference_handler(self):
        runner = _Runner()
        with patch.object(task_api, "runner", runner), patch.object(
            task_api, "_cancel_unconsumed_computer_use_proposals", return_value=0
        ), patch.object(task_api, "_persist_terminal_conversation_turn"), patch(
            "agent.inference.request_cancellation.cancel_local_inference_request",
            return_value=True,
        ) as cancel_local:
            result = asyncio.run(task_api.cancel_task("local-request-1"))

        self.assertTrue(result["success"])
        self.assertTrue(result["local_inference_cancelled"])
        self.assertEqual(result["request"]["status"], "cancelled")
        cancel_local.assert_called_once_with("local-request-1")

    def test_terminal_request_does_not_signal_local_inference_cancellation(self):
        runner = _Runner()
        runner.request_manager.state["status"] = "completed"
        with patch.object(task_api, "runner", runner), patch.object(
            task_api, "_cancel_unconsumed_computer_use_proposals", return_value=0
        ), patch.object(task_api, "_persist_terminal_conversation_turn"), patch(
            "agent.inference.request_cancellation.cancel_local_inference_request"
        ) as cancel_local:
            result = asyncio.run(task_api.cancel_task("local-request-1"))

        self.assertFalse(result["success"])
        self.assertNotIn("local_inference_cancelled", result)
        cancel_local.assert_not_called()


if __name__ == "__main__":
    unittest.main()
