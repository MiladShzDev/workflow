import asyncio
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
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
                        "default",
                        "text-generation",
                        "hello",
                        "conversation-request",
                        provider_name="chatgpt",
                        semantic_intent=SimpleNamespace(requires_execution=True),
                        persist_project_context=False,
                    )

                self.assertFalse(result["success"])
                engine.bridge.execute.assert_awaited_once()
                self.assertEqual(context.get_context(), before)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()