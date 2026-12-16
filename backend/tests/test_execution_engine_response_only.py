import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.context.project_context import ProjectContext
from agent.core.memory_owner_scope import MemoryOwnerScope
from agent.execution.execution_engine import ExecutionEngine


class ExecutionEngineResponseOnlyTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_and_question_use_response_only_bridge(self):
        for kind in ("CHAT", "QUESTION"):
            with self.subTest(kind=kind):
                request_id = f"request-{kind.lower()}"
                with tempfile.TemporaryDirectory() as directory:
                    context = ProjectContext("default", storage_path=directory)
                    engine = ExecutionEngine(object(), context)
                    bridge = engine.bridge
                    bridge.respond = AsyncMock(return_value={
                        "success": True,
                        "provider": "mock",
                        "request_id": request_id,
                        "result": "plain text",
                        "actions": [],
                    })
                    bridge.execute = AsyncMock(
                        return_value={"success": True, "actions": ["should not run"]}
                    )

                    with (
                        patch.object(
                            engine,
                            "_context_for_project",
                            side_effect=AssertionError(
                                "Conversation response-only turns must not resolve ProjectContext"
                            ),
                        ),
                        patch(
                            "agent.execution.execution_engine.event_manager.publish",
                            new_callable=AsyncMock,
                        ) as publish,
                    ):
                        result = await engine.execute(
                            None,
                            "general",
                            "answer in text",
                            request_id,
                            provider_name="mock",
                            semantic_intent=SimpleNamespace(requires_execution=False),
                            persist_project_context=False,
                            memory_owner_scope=MemoryOwnerScope.conversation(
                                f"conversation-{kind.lower()}"
                            ),
                        )

                    self.assertTrue(result["success"])
                    self.assertEqual(result["status"], "response_completed")
                    bridge.respond.assert_awaited_once_with(
                        "mock",
                        "answer in text",
                        request_id,
                    )
                    bridge.execute.assert_not_awaited()
                    self.assertEqual(context.get_context()["tasks"], [])
                    self.assertEqual(context.get_context()["provider_history"], [])
                    publish.assert_awaited_once()
                    self.assertEqual(
                        publish.await_args.args[0]["type"],
                        "response_result_ready",
                    )


if __name__ == "__main__":
    unittest.main()
