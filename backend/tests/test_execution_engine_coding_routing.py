import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.coding_task_decomposer import CodingTaskDecomposer
from agent.execution.execution_engine import ExecutionEngine
from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult


class ExecutionEngineCodingRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_coding_artifact_request_bypasses_local_file_heuristic(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.context = Mock()
        engine.context.get_context.return_value = {"tasks": [{}]}
        engine.context_tracker = Mock()
        engine.router = Mock()
        engine.router.select_provider.return_value = {
            "provider": "mock_provider",
        }
        engine.bridge = Mock()
        engine.bridge.execute = AsyncMock(
            return_value={
                "success": True,
                "provider": "mock_provider",
                "request_id": "coding-routing-1",
                "result": (
                    "import 'package:flutter/material.dart';\n\n"
                    "class CounterTest extends StatelessWidget {}"
                ),
                "actions": [],
            }
        )
        engine.coding_task_decomposer = CodingTaskDecomposer()
        engine._build_local_actions = Mock(
            side_effect=AssertionError(
                "coding artifact requests must not use local semantic file heuristics"
            )
        )
        engine._execute_actions = AsyncMock(
            return_value={"status": "completed"}
        )

        task = (
            "یک فایل test02.dart بساز و داخل آن یک ویدجت counter "
            "با نام CounterTest ایجاد کن"
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ):
            result = await engine.execute(
                project_id="default",
                capability="coding",
                task=task,
                request_id="coding-routing-1",
            )

        self.assertEqual(result["status"], "completed")
        engine.router.select_provider.assert_called_once()
        engine.bridge.execute.assert_awaited_once()

        provider_actions = engine._execute_actions.await_args.args[5]
        self.assertEqual(len(provider_actions), 1)
        self.assertEqual(provider_actions[0].name, "create_file")
        self.assertEqual(
            provider_actions[0].parameters["path"],
            "test02.dart",
        )
        self.assertIn(
            "class CounterTest",
            provider_actions[0].parameters["content"],
        )
        self.assertNotIn(
            "یک فایل test02.dart بساز",
            provider_actions[0].parameters["content"],
        )

    async def test_literal_file_content_uses_local_action_even_with_explicit_provider(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.context = Mock()
        engine.context.get_context.return_value = {"tasks": [{}]}
        engine.context_tracker = Mock()
        engine.router = Mock()
        engine.bridge = Mock()
        engine.bridge.execute = AsyncMock()
        engine.coding_task_decomposer = CodingTaskDecomposer()
        engine.semantic_analyzer = __import__(
            "agent.semantic.analyzer",
            fromlist=["SemanticAnalyzer"],
        ).SemanticAnalyzer()
        engine.intent_converter = __import__(
            "agent.semantic.intent_converter",
            fromlist=["IntentConverter"],
        ).IntentConverter()
        engine.action_mapper = __import__(
            "agent.semantic.action_mapper",
            fromlist=["ActionMapper"],
        ).ActionMapper()
        engine.orchestrator = Mock()
        engine.orchestrator.execute = Mock(
            return_value=[
                ActionExecutionResult(
                    request=ActionRequest(
                        name="create_file",
                        parameters={
                            "path": "acceptance_probe.txt",
                            "content": "MYAGENT_ACCEPTANCE_OK",
                        },
                    ),
                    result=ActionResult(
                        success=True,
                        message="file created",
                        data={"path": "acceptance_probe.txt"},
                    ),
                    request_id="literal-routing-1",
                )
            ]
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ):
            result = await engine.execute(
                project_id="default",
                capability="coding",
                task='task: create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"',
                request_id="literal-routing-1",
                provider_name="openai",
            )

        self.assertEqual(result["status"], "completed")
        engine.bridge.execute.assert_not_awaited()
        engine.orchestrator.execute.assert_called_once()
        actions = engine.orchestrator.execute.call_args.args[0]
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters["path"],
            "acceptance_probe.txt",
        )
        self.assertEqual(
            actions[0].parameters["content"],
            "MYAGENT_ACCEPTANCE_OK",
        )



if __name__ == "__main__":
    unittest.main()
