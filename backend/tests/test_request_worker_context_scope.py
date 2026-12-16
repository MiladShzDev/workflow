import unittest
from typing import ClassVar
from unittest.mock import AsyncMock

from agent.core.memory_owner_scope import MemoryOwnerScope
from agent.execution.request_worker import RequestWorker


class _RequestManager:
    TERMINAL_STATUSES: ClassVar[set[str]] = {"completed", "failed", "cancelled"}

    def __init__(self, *, conversation_id=None, project_id=None, owner_scope=None):
        self.state = {
            "request_id": "request-context-scope",
            "status": "created",
            "conversation_id": conversation_id,
            "project_id": project_id,
            "memory_owner_scope": (
                owner_scope.to_dict()
                if isinstance(owner_scope, MemoryOwnerScope)
                else owner_scope
            ),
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
            provider_prompt="bounded conversation projection",
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            engine.execute.await_args.kwargs["provider_prompt"],
            "bounded conversation projection",
        )
        self.assertIs(
            engine.execute.await_args.kwargs["persist_project_context"],
            False,
        )
        self.assertIsNone(engine.execute.await_args.args[0])
        self.assertEqual(
            engine.execute.await_args.kwargs["memory_owner_scope"],
            MemoryOwnerScope.conversation("conversation-123"),
        )

    async def test_legacy_unscoped_request_is_treated_as_ephemeral(self):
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
        self.assertIs(
            engine.execute.await_args.kwargs["persist_project_context"],
            False,
        )
        self.assertEqual(engine.execute.await_args.args[0], None)
        self.assertEqual(
            engine.execute.await_args.kwargs["memory_owner_scope"],
            MemoryOwnerScope.ephemeral(),
        )

    async def test_ephemeral_request_never_receives_project_context(self):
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
        self.assertIs(
            engine.execute.await_args.kwargs["persist_project_context"],
            False,
        )
        self.assertEqual(engine.execute.await_args.args[0], None)

    async def test_explicit_project_request_uses_exact_project_context(self):
        engine = type("Engine", (), {})()
        engine.execute = AsyncMock(
            return_value={"success": True, "status": "completed"}
        )
        manager = _RequestManager(
            project_id="project-alpha",
            owner_scope=MemoryOwnerScope.project("project-alpha"),
        )
        worker = RequestWorker(
            engine,
            max_concurrent_requests=1,
            max_pending_requests=1,
            timeout_seconds=5,
        )

        result = await worker.process(
            request_id="request-context-scope",
            project_id="project-alpha",
            capability="text-generation",
            task="run project task",
            request_manager=manager,
            provider_name="chatgpt",
        )

        self.assertTrue(result["success"])
        self.assertIs(
            engine.execute.await_args.kwargs["persist_project_context"],
            True,
        )
        self.assertEqual(engine.execute.await_args.args[0], "project-alpha")
        self.assertEqual(
            engine.execute.await_args.kwargs["memory_owner_scope"],
            MemoryOwnerScope.project("project-alpha"),
        )

    async def test_project_request_rejects_mismatched_worker_project_id(self):
        engine = type("Engine", (), {})()
        engine.execute = AsyncMock()
        manager = _RequestManager(
            project_id="project-alpha",
            owner_scope=MemoryOwnerScope.project("project-alpha"),
        )
        worker = RequestWorker(
            engine,
            max_concurrent_requests=1,
            max_pending_requests=1,
            timeout_seconds=5,
        )

        result = await worker.process(
            request_id="request-context-scope",
            project_id="project-beta",
            capability="text-generation",
            task="run project task",
            request_manager=manager,
            provider_name="chatgpt",
        )

        self.assertFalse(result["success"])
        engine.execute.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
