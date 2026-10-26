import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from api.task import _terminal_response_text, create_task
from agent.core.request_state import RequestStateManager
from agent.storage.conversation_store import ConversationStore
from agent.storage.request_store import RequestStore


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

    def test_restart_recovery_persists_terminal_conversation_turn_idempotently(self):
        """Reopen durable stores, recover an interrupted task, and read its status twice."""
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from api.task import router

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            conversations = ConversationStore(str(root / "conversations"))
            conversation = conversations.create("restart recovery")
            conversation_id = conversation["conversation_id"]
            request_id = "restart-recovery-request"
            conversations.append_message(
                conversation_id,
                "user",
                "Please do work that is interrupted",
                status="pending",
                request_id=request_id,
            )

            # Persist an in-flight request, then construct a fresh manager over the same store,
            # matching the durable-state boundary crossed when the backend process relaunches.
            initial_manager = RequestStateManager(RequestStore(str(root / "requests")))
            initial_manager.create(request_id, "auto", "Please do work that is interrupted")
            self.assertTrue(initial_manager.update_status(request_id, "queued"))

            restarted_manager = RequestStateManager(RequestStore(str(root / "requests")))
            self.assertEqual(restarted_manager.recover_interrupted_requests(), 1)
            recovered_state = restarted_manager.get(request_id)
            self.assertEqual(recovered_state["status"], "failed")
            self.assertEqual(
                recovered_state["response"]["reason"],
                "Execution interrupted by process restart",
            )

            def get_recovered_status(request_id_arg):
                state = restarted_manager.get(request_id_arg)
                if state is None:
                    return None
                return {
                    "id": request_id_arg,
                    "task": state["prompt"],
                    "status": state["status"],
                    "message": state["response"].get("reason", ""),
                    "created_at": state["created_at"],
                    "updated_at": state["updated_at"],
                    "data": state["response"],
                    "actions": [],
                }

            fake_runner = SimpleNamespace(
                request_manager=restarted_manager,
                get_status=get_recovered_status,
            )
            app = FastAPI()
            app.include_router(router)
            client = TestClient(app)

            with patch("api.task.runner", fake_runner), patch("api.task.conversation_store", conversations):
                first = client.get(f"/api/v1/task/{request_id}")
                second = client.get(f"/api/v1/task/{request_id}")

            self.assertEqual(first.status_code, 200)
            self.assertEqual(first.json()["request"]["status"], "failed")
            self.assertEqual(second.status_code, 200)

            transcript = conversations.get_transcript(conversation_id)
            messages = transcript["messages"]
            self.assertEqual(
                [message["role"] for message in messages],
                ["user", "assistant"],
            )
            self.assertEqual(messages[0]["status"], "failed")
            self.assertEqual(messages[1]["status"], "failed")
            self.assertEqual(messages[1]["request_id"], request_id)
            self.assertIn("Execution interrupted by process restart", messages[1]["content"])


if __name__ == "__main__":
    unittest.main()
