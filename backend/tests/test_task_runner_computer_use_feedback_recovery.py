import unittest
from unittest.mock import AsyncMock, Mock

from agent.task_runner import TaskRunner


class ComputerUseFeedbackStartupRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.request_id = "request-feedback-recovery"
        self.operation_id = "a" * 32
        self.request_state = {
            "request_id": self.request_id,
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
        }
        self.request_manager = Mock()
        self.request_manager.requests = {self.request_id: self.request_state}
        self.session_store = Mock()
        self.session_store.find_by_request.return_value = {
            "session_id": "b" * 32,
            "request_id": self.request_id,
        }
        self.session_store.list_events.return_value = [{
            "event_type": "ApprovalDecided",
            "payload": {
                "operation_id": self.operation_id,
                "decision": "rejected",
                "feedback": {"outcome": "approval_rejected"},
            },
        }]
        self.runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(),
            context=Mock(),
            request_manager=self.request_manager,
            computer_use_session_store=self.session_store,
        )
        self.runner.resume_computer_use_feedback = AsyncMock(
            return_value={"success": True, "status": "queued"},
        )

    async def test_recovers_durable_unclaimed_rejection_feedback(self):
        result = await self.runner.recover_pending_computer_use_feedback()

        self.assertEqual(result["scanned"], 1)
        self.assertEqual(result["queued"], 1)
        self.runner.resume_computer_use_feedback.assert_awaited_once_with(
            self.request_id, self.operation_id,
        )

    async def test_does_not_dispatch_feedback_already_claimed_by_request(self):
        self.request_state["computer_use_feedback_operation_id"] = self.operation_id

        result = await self.runner.recover_pending_computer_use_feedback()

        self.assertEqual(result["already_dispatched"], 1)
        self.runner.resume_computer_use_feedback.assert_not_awaited()

    async def test_ignores_requests_without_durable_feedback_event(self):
        self.session_store.list_events.return_value = [{
            "event_type": "ApprovalDecided",
            "payload": {"operation_id": self.operation_id, "decision": "approved"},
        }]

        result = await self.runner.recover_pending_computer_use_feedback()

        self.assertEqual(result["scanned"], 1)
        self.assertEqual(result["queued"], 0)
        self.runner.resume_computer_use_feedback.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
