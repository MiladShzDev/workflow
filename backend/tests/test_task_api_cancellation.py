import asyncio
import unittest
from typing import ClassVar
from unittest.mock import patch

from api import task as task_api


class _RequestManager:
    TERMINAL_STATUSES: ClassVar[set[str]] = {"completed", "failed", "cancelled"}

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


    def test_cancelled_request_stops_processes_and_clears_ax_and_visual_evidence(self):
        from api import computer_use_approvals as approval_api

        state = {"status": "cancelled"}
        with (
            patch.object(task_api.container.process_manager, "cancel_request", return_value=True) as cancel_processes,
            patch.object(approval_api.approval_store, "cancel_unconsumed_for_request", return_value=1) as cancel_proposals,
            patch.object(approval_api.approval_store, "cancel_unconsumed_operations_for_request", return_value=2) as cancel_operations,
            patch.object(task_api.container.computer_use_observation_registry, "clear_request", return_value=1) as clear_ax,
            patch.object(approval_api.visual_evidence_store, "clear_request", return_value=1) as clear_visual,
        ):
            cancelled = task_api._cancel_unconsumed_computer_use_proposals("local-request-1", state)

        self.assertEqual(cancelled, 3)
        cancel_processes.assert_called_once_with("local-request-1")
        cancel_proposals.assert_called_once_with("local-request-1")
        cancel_operations.assert_called_once_with("local-request-1")
        clear_ax.assert_called_once_with("local-request-1")
        clear_visual.assert_called_once_with("local-request-1")


if __name__ == "__main__":
    unittest.main()
