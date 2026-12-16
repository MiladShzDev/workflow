import asyncio
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
from agent.core.memory_owner_scope import MemoryOwnerScope
from agent.execution.execution_engine import ExecutionEngine
from agent.project.project_manager import ProjectManager


class ExecutionEngineContextTests(unittest.TestCase):

    def test_task_update_after_execution(self):

        context = ProjectContext(
            "test_engine_context"
        )

        tracker = ContextTracker(
            context
        )

        tracker.task_started(
            "write file"
        )

        data = tracker.snapshot()

        index = len(data["tasks"]) - 1

        context.update_task(
            index,
            "completed",
            "done",
            {
                "success": True
            },
            [
                {
                    "name": "write_file"
                }
            ],
        )

        updated = tracker.snapshot()

        self.assertEqual(
            updated["tasks"][index]["status"],
            "completed",
        )

        self.assertEqual(
            updated["tasks"][index]["message"],
            "done",
        )


    def test_project_contexts_are_isolated_by_project_id(self):
        with tempfile.TemporaryDirectory() as directory:
            default_context = ProjectContext("default", storage_path=directory)
            engine = ExecutionEngine(object(), default_context)

            alpha = engine._context_for_project("alpha")
            beta = engine._context_for_project("beta")

            alpha.add_task("alpha task")
            beta.add_task("beta task")

            self.assertEqual(
                [item["task"] for item in alpha.get_context()["tasks"]],
                ["alpha task"],
            )
            self.assertEqual(
                [item["task"] for item in beta.get_context()["tasks"]],
                ["beta task"],
            )
            self.assertEqual(default_context.get_context()["tasks"], [])
            self.assertIs(alpha, engine._context_for_project("alpha"))

    def test_project_deletion_invalidates_cached_context_and_fences_stale_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProjectManager(base_path=directory)
            manager.create_project("alpha", "Alpha")
            engine = ExecutionEngine(
                object(),
                ProjectContext("default", storage_path=directory),
            )
            cached = engine._context_for_project("alpha")
            cached.add_task("before deletion")

            self.assertTrue(engine.delete_project_context("alpha", manager))
            self.assertFalse(manager.exists("alpha"))

            # An execution retaining the old object cannot recreate the record.
            cached.add_task("late stale write")
            self.assertFalse(manager.exists("alpha"))

            fresh = engine._context_for_project("alpha")
            self.assertEqual(fresh.get_context()["tasks"], [])

    def test_response_only_chat_does_not_enter_project_task_history(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                context = ProjectContext("default", storage_path=directory)
                engine = ExecutionEngine(object(), context)
                engine.bridge.respond = AsyncMock(return_value={
                    "success": True,
                    "provider": "chatgpt",
                    "request_id": "chat-request",
                    "result": "Hello",
                    "actions": [],
                })

                result = await engine.execute(
                    "chat-project",
                    "chat",
                    "hello",
                    "chat-request",
                    provider_name="chatgpt",
                    semantic_intent=SimpleNamespace(requires_execution=False),
                    memory_owner_scope=MemoryOwnerScope.project("chat-project"),
                )

                project_context = engine._context_for_project("chat-project")
                self.assertTrue(result["success"])
                self.assertNotIn("context", result)
                self.assertEqual(project_context.get_context()["tasks"], [])
                self.assertEqual(project_context.get_context()["provider_history"], [])

        asyncio.run(run())


    def test_response_only_multi_provider_does_not_enter_project_memory(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                context = ProjectContext("default", storage_path=directory)
                engine = ExecutionEngine(object(), context)
                engine.multi_provider_executor.execute = AsyncMock(return_value={})
                engine.decision_aggregator.aggregate = Mock(return_value={
                    "success": True,
                    "selected_provider": "chatgpt",
                    "actions": [],
                    "result": "Hello from the selected provider",
                    "metadata": {},
                    "raw": None,
                    "semantic": None,
                })

                result = await engine.execute(
                    "chat-project",
                    "chat",
                    "hello",
                    "multi-chat-request",
                    provider_names=["chatgpt", "copilot"],
                    semantic_intent=SimpleNamespace(requires_execution=False),
                    memory_owner_scope=MemoryOwnerScope.project("chat-project"),
                )

                project_context = engine._context_for_project("chat-project")
                self.assertTrue(result["success"])
                self.assertNotIn("context", result)
                self.assertEqual(project_context.get_context()["tasks"], [])
                self.assertEqual(project_context.get_context()["provider_history"], [])

        asyncio.run(run())



    def test_conversation_scoped_execution_never_reads_or_writes_project_context(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                context = ProjectContext("default", storage_path=directory)
                context.add_task("existing project task")
                before = context.get_context().copy()
                engine = ExecutionEngine(object(), context)
                engine.bridge.execute = AsyncMock(return_value={
                    "success": False,
                    "provider": "chatgpt",
                    "request_id": "conversation-request",
                    "reason": "provider unavailable",
                    "result": "",
                    "actions": [],
                })

                with patch.object(
                    engine,
                    "_context_for_project",
                    side_effect=AssertionError(
                        "Conversation-owned execution must not resolve ProjectContext"
                    ),
                ):
                    result = await engine.execute(
                        None,
                        "text-generation",
                        "hello",
                        "conversation-request",
                        provider_name="chatgpt",
                        semantic_intent=SimpleNamespace(requires_execution=True),
                        persist_project_context=False,
                        memory_owner_scope=MemoryOwnerScope.conversation("conversation-a"),
                    )

                self.assertFalse(result["success"])
                engine.bridge.execute.assert_awaited_once()
                self.assertEqual(context.get_context(), before)

        asyncio.run(run())



    def test_conversation_response_only_never_resolves_project_context(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                engine = ExecutionEngine(
                    object(),
                    ProjectContext("default", storage_path=directory),
                )
                engine.bridge.respond = AsyncMock(return_value={
                    "success": True,
                    "provider": "chatgpt",
                    "request_id": "conversation-response",
                    "result": "Hello",
                    "actions": [],
                })
                with patch.object(
                    engine,
                    "_context_for_project",
                    side_effect=AssertionError("Conversation must not resolve ProjectContext"),
                ):
                    result = await engine.execute(
                        None,
                        "chat",
                        "hello",
                        "conversation-response",
                        provider_name="chatgpt",
                        semantic_intent=SimpleNamespace(requires_execution=False),
                        persist_project_context=False,
                        memory_owner_scope=MemoryOwnerScope.conversation("conversation-projection"),
                        provider_prompt="projected response prompt",
                    )
                self.assertTrue(result["success"])
                self.assertEqual(result["status"], "response_completed")
                self.assertEqual(result["task"], "hello")
                engine.bridge.respond.assert_awaited_once_with(
                    "chatgpt",
                    "projected response prompt",
                    "conversation-response",
                )

        asyncio.run(run())

    def test_conversation_response_only_multi_provider_uses_transient_context(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                engine = ExecutionEngine(
                    object(),
                    ProjectContext("default", storage_path=directory),
                )
                engine.multi_provider_executor.execute = AsyncMock(return_value=[])
                engine.decision_aggregator.aggregate = Mock(return_value={
                    "success": True,
                    "selected_provider": "chatgpt",
                    "actions": [],
                    "result": "Conversation answer",
                    "metadata": {},
                    "raw": None,
                    "semantic": None,
                })
                with patch.object(
                    engine,
                    "_context_for_project",
                    side_effect=AssertionError("Conversation must not resolve ProjectContext"),
                ):
                    result = await engine.execute(
                        None,
                        "chat",
                        "hello",
                        "conversation-multi-response",
                        provider_names=["chatgpt", "copilot"],
                        semantic_intent=SimpleNamespace(requires_execution=False),
                        persist_project_context=False,
                        memory_owner_scope=MemoryOwnerScope.conversation("conversation-a"),
                        provider_prompt="prior turn\\nLatest user message:\\nhello",
                    )
                self.assertTrue(result["success"])
                self.assertEqual(result["status"], "response_completed")
                self.assertEqual(result["task"], "hello")
                self.assertEqual(result["route"]["task"], "hello")
                engine.multi_provider_executor.execute.assert_awaited_once_with(
                    ["chatgpt", "copilot"],
                    "prior turn\\nLatest user message:\\nhello",
                    "conversation-multi-response",
                )

        asyncio.run(run())

    def test_ephemeral_owner_rejects_injected_conversation_prompt(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                engine = ExecutionEngine(
                    object(),
                    ProjectContext("default", storage_path=directory),
                )
                engine.bridge.respond = AsyncMock()
                with self.assertRaisesRegex(ValueError, "response-only Conversation owner"):
                    await engine.execute(
                        None,
                        "chat",
                        "hello",
                        "ephemeral-prompt-rejected",
                        provider_name="chatgpt",
                        semantic_intent=SimpleNamespace(requires_execution=False),
                        persist_project_context=False,
                        memory_owner_scope=MemoryOwnerScope.ephemeral(),
                        provider_prompt="foreign context",
                    )
                engine.bridge.respond.assert_not_awaited()

        asyncio.run(run())

    def test_project_multi_provider_telemetry_stays_in_exact_project(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                default_context = ProjectContext("default", storage_path=directory)
                engine = ExecutionEngine(object(), default_context)
                engine.multi_provider_executor.execute = AsyncMock(return_value=[])
                engine.decision_aggregator.aggregate = Mock(return_value={
                    "success": False,
                    "candidate_results": [],
                    "reason": "No provider candidate was accepted",
                })

                result = await engine.execute(
                    "project-alpha",
                    "coding",
                    "build project feature",
                    "project-multi-execution",
                    provider_names=["provider-a", "provider-b"],
                    semantic_intent=SimpleNamespace(requires_execution=True),
                    memory_owner_scope=MemoryOwnerScope.project("project-alpha"),
                )

                alpha = engine._context_for_project("project-alpha")
                self.assertFalse(result["success"])
                self.assertEqual(
                    [item["provider"] for item in alpha.get_context()["provider_history"]],
                    ["provider-a", "provider-b"],
                )
                self.assertEqual(default_context.get_context()["tasks"], [])
                self.assertEqual(default_context.get_context()["provider_history"], [])

        asyncio.run(run())

    def test_engine_rejects_project_id_that_disagrees_with_request_owner(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                engine = ExecutionEngine(
                    object(),
                    ProjectContext("default", storage_path=directory),
                )
                engine.bridge.execute = AsyncMock()
                with self.assertRaisesRegex(ValueError, "does not match"):
                    await engine.execute(
                        "project-b",
                        "coding",
                        "build project feature",
                        "project-owner-mismatch",
                        provider_name="chatgpt",
                        memory_owner_scope=MemoryOwnerScope.project("project-a"),
                    )
                engine.bridge.execute.assert_not_awaited()

        asyncio.run(run())

if __name__ == "__main__":
    unittest.main()