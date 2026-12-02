import unittest
from typing import ClassVar
from unittest.mock import AsyncMock

from agent.execution.request_worker import RequestWorker


class _RequestManager:
    TERMINAL_STATUSES: ClassVar[set[str]] = {"completed", "failed", "cancelled"}

    def __init__(self, *, conversation_id=None):
        self.state = {
            "request_id": "request-context-scope",
            "status": "created",
            "conversation_id": conversation_id,
            "computer_use_enabled": False,
        }

    def get(self, request_id):
        if request_id != self.state["request_id"]:
            return None
        return dict(self.state)

    def update_status(self, request_id, status):
        if request_id != self.state["request_id"]:
            return False
        self.state["status"] = status
        return True

    def set_response(self, request_id, response, **kwargs):
        if request_id != self.state["request_id"]:
            return False
        self.state["response"] = response
        self.state["status"] = (
            "completed" if response.get("success") is True else "failed"
        )
        return True


class RequestWorkerContextScopeTests(unittest.IsolatedAsyncioTestCase):
    async def test_conversation_request_disables_project_context_persistence(self):
        engine = type("Engine", (), {})()
        engine.execute = AsyncMock(
            return_value={"success": True, "status": "completed"}
        )
        manager = _RequestManager(conversation_id="conversation-123")
        worker = RequestWorker(
            engine,
            max_concurrent_requests=1,
            max_pending_requests=1,
            timeout_seconds=5,
        )

        result = await worker.process(
            request_id="request-context-scope",
            project_id="default",
            capability="text-generation",
            task="hello",
            request_manager=manager,
            provider_name="chatgpt",
        )

        self.assertTrue(result["success"])
        self.assertIs(
            engine.execute.await_args.kwargs["persist_project_context"],
            False,
        )

    async def test_unscoped_request_preserves_project_context_default(self):
        engine = type("Engine", (), {})()
        engine.execute = AsyncMock(
            return_value={"success": True, "status": "completed"}
        )
        manager = _RequestManager()
        worker = RequestWorker(
            engine,
            max_concurrent_requests=1,
            max_pending_requests=1,
            timeout_seconds=5,
        )

        result = await worker.process(
            request_id="request-context-scope",
            project_id="default",
            capability="text-generation",
            task="run task",
            request_manager=manager,
            provider_name="chatgpt",
        )

        self.assertTrue(result["success"])
        self.assertNotIn(
            "persist_project_context",
            engine.execute.await_args.kwargs,
        )


if __name__ == "__main__":
    unittest.main()
