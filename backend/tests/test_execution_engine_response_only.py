import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.execution_engine import ExecutionEngine


class FakeContext:
    def __init__(self):
        self.tasks = []
        self.updated = []

    def get_context(self):
        return {"tasks": self.tasks}

    def update_task(self, index, status, message, result, actions):
        self.updated.append(
            {
                "index": index,
                "status": status,
                "message": message,
                "result": result,
                "actions": actions,
            }
        )


class ExecutionEngineResponseOnlyTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_and_question_use_response_only_bridge(self):
        for kind, interaction_kind in (("CHAT", "chat"), ("QUESTION", "question")):
            with self.subTest(kind=kind):
                context = FakeContext()
                bridge = SimpleNamespace(
                    respond=AsyncMock(return_value={"success": True, "result": "plain text"}),
                    execute=AsyncMock(return_value={"success": True, "actions": ["should not run"]}),
                )
                engine = ExecutionEngine.__new__(ExecutionEngine)
                engine.context = context
                engine.context_tracker = SimpleNamespace(task_started=Mock(), provider_used=Mock())
                engine.coding_task_decomposer = SimpleNamespace(decompose=Mock(return_value=None))
                engine._is_canonical_local_intent = Mock(return_value=False)
                engine.bridge = bridge
                intent = SimpleNamespace(phase25_kind=kind)

                with patch(
                    "agent.execution.execution_engine.event_manager.publish",
                    new_callable=AsyncMock,
                ) as publish:
                    result = await ExecutionEngine.execute(
                        engine,
                        "project-test",
                        "general",
                        "answer in text",
                        f"request-{kind.lower()}",
                        provider_name="mock",
                        semantic_intent=intent,
                    )

                self.assertTrue(result["success"])
                self.assertEqual(result["status"], "response_completed")
                bridge.respond.assert_awaited_once_with(
                    "mock",
                    "answer in text",
                    f"request-{kind.lower()}",
                    interaction_kind=interaction_kind,
                )
                bridge.execute.assert_not_awaited()
                self.assertEqual(context.updated[-1]["actions"], [])
                self.assertEqual(context.updated[-1]["status"], "completed")
                publish.assert_awaited_once()
                self.assertEqual(publish.await_args.args[0]["type"], "response_result_ready")


if __name__ == "__main__":
    unittest.main()
