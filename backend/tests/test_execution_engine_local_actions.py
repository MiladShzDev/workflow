import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator
from agent.semantic.models import SemanticOperation, StructuredIntent


class ExecutionEngineLocalActionsTests(unittest.TestCase):
    def test_execute_runs_pre_admitted_structured_intent_through_local_actions(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        context = Mock()
        context.get_context.return_value = {"tasks": [{}]}
        engine.context = context
        engine.context_tracker = Mock()
        engine.coding_task_decomposer = Mock()
        engine.coding_task_decomposer.decompose.return_value = None
        action = ActionRequest(
            name="create_file",
            parameters={
                "path": "Batch25Acceptance/README.md",
                "content": "Batch 25.7 acceptance artifact.",
            },
        )
        engine.action_mapper = Mock()
        engine.action_mapper.map.return_value = [action]
        engine._execute_actions = AsyncMock(return_value={"status": "completed"})
        intent = StructuredIntent(
            intent="create_file",
            requires_execution=True,
            operations=[
                SemanticOperation(
                    name="create_file",
                    parameters={
                        "path": "Batch25Acceptance/README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                )
            ],
            metadata={"intent_resolution": "provider_nlu"},
        )

        result = asyncio.run(
            engine.execute(
                project_id="default",
                capability="text-generation",
                task="Create the acceptance README.",
                request_id="request-admitted-action",
                semantic_intent=intent,
            )
        )

        self.assertEqual(result, {"status": "completed"})
        engine.action_mapper.map.assert_called_once_with(intent)
        engine._execute_actions.assert_awaited_once()
        self.assertEqual(
            engine._execute_actions.await_args.args[5],
            [action],
        )

    def test_batch25_acceptance_artifacts_are_written_and_read_back_through_real_actions(self):
        import tempfile
        from pathlib import Path

        from agent.actions.create_file import CreateFileAction
        from agent.actions.executor import ActionExecutor
        from agent.actions.registry import ActionRegistry
        from agent.context.project_context import ProjectContext
        from agent.filesystem import FileSystemManager
        from agent.planner.planner import ActionPlanner
        from agent.workspace import WorkspaceManager

        expected = {
            "Batch25Acceptance/README.md": "Batch 25.7 acceptance artifact.",
            "Batch25Acceptance/acceptance.txt": "PROJECT_E2E_OK",
        }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace_manager = WorkspaceManager(project_workspaces_root=root)
            # Keep this isolated test from persisting a workspace choice in user settings.
            workspace_manager._workspace = root
            filesystem = FileSystemManager(workspace_manager)
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            executor = ActionExecutor(registry, workspace_manager)
            orchestrator = Orchestrator(executor, ActionPlanner())
            engine = ExecutionEngine(orchestrator, ProjectContext("batch25_acceptance"))

            operations = [
                SemanticOperation(name="create_file", parameters={"path": path, "content": content})
                for path, content in expected.items()
            ]
            intent = StructuredIntent(
                intent="create_file",
                requires_execution=True,
                operations=operations,
                metadata={"intent_resolution": "provider_nlu"},
            )

            result = asyncio.run(
                engine.execute(
                    project_id="default",
                    capability="text-generation",
                    task="Create both Batch 25.7 acceptance artifacts with their exact required contents.",
                    request_id="batch25-acceptance-real-actions",
                    semantic_intent=intent,
                )
            )

            self.assertTrue(result["success"], result)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(len(result["execution"]["actions"]), 2)
            for path, expected_content in expected.items():
                read_back = filesystem.read_file(path)
                self.assertEqual(read_back["path"], path)
                self.assertEqual(read_back["content"], expected_content)
                self.assertTrue((root / path).is_file())

    def test_build_local_actions_does_not_normalize_mapped_actions_twice(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.semantic_analyzer = Mock()
        engine.intent_converter = Mock()
        engine.action_mapper = Mock()

        semantic_intent = object()
        structured_intent = StructuredIntent(
            intent="create_file",
            requires_execution=True,
            operations=[],
        )
        mapped_actions = [
            ActionRequest(
                name="create_file",
                parameters={"path": "example.txt", "content": "hello"},
            )
        ]
        engine.semantic_analyzer.analyze.return_value = semantic_intent
        engine.intent_converter.convert.return_value = structured_intent
        engine.action_mapper.map.return_value = mapped_actions

        with patch.object(ActionProtocol, "normalize_many") as normalize_many:
            actions, returned_intent = engine._build_local_actions("create example.txt")

        self.assertIs(returned_intent, structured_intent)
        self.assertIs(actions, mapped_actions)
        normalize_many.assert_not_called()
        engine.action_mapper.map.assert_called_once_with(structured_intent)


if __name__ == "__main__":
    unittest.main()
