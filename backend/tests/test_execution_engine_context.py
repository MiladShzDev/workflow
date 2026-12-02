import asyncio
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from agent.context.context_tracker import ContextTracker
from agent.context.project_context import ProjectContext
from agent.execution.execution_engine import ExecutionEngine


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


if __name__ == "__main__":
    unittest.main()