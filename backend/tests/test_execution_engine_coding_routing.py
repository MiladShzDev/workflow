import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.coding_task_decomposer import CodingTaskDecomposer
from agent.execution.execution_engine import ExecutionEngine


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

        with patch.object(
            engine.coding_task_decomposer,
            "extract_source",
            wraps=engine.coding_task_decomposer.extract_source,
        ) as extract_source, patch(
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
        extract_source.assert_called_once_with(
            engine.bridge.execute.return_value["result"],
            path="test02.dart",
            task=task,
        )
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


if __name__ == "__main__":
    unittest.main()
