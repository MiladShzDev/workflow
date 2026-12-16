import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path

from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.context.project_context import ProjectContext
from agent.execution.execution_engine import ExecutionEngine
from agent.filesystem import FileSystemManager
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.router.provider_registry import init_registry
from agent.workspace import WorkspaceManager


class ProviderActionValidationE2ETests(unittest.IsolatedAsyncioTestCase):

    async def test_provider_path_traversal_action_is_rejected_before_workspace_write(self):
        class MockProvider:
            name = "mock_validation_provider"

            def status(self):
                return {"connected": True}

            async def send(self, prompt, request_id):
                return {
                    "result": """```json
{
  "action": "create_file",
  "path": "../escaped.txt",
  "content": "must not be written"
}
```"""
                }

        class MockManager:
            def __init__(self):
                self.providers = {
                    "mock_validation_provider": MockProvider()
                }

            def get(self, name):
                return self.providers.get(name)

        with tempfile.TemporaryDirectory() as temp_dir:
            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(Path(temp_dir))

            filesystem = FileSystemManager(workspace_manager)
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            executor = ActionExecutor(registry, workspace_manager)
            orchestrator = Orchestrator(executor, ActionPlanner())

            init_registry(MockManager())

            engine = ExecutionEngine(
                orchestrator,
                ProjectContext("provider_action_validation_e2e"),
            )

            result = await engine.execute(
                project_id="provider_action_validation_e2e",
                capability="coding",
                task="create a provider file",
                request_id="provider-validation-e2e-1",
                provider_name="mock_validation_provider",
                semantic_intent=SimpleNamespace(requires_execution=True, operations=[]),
            )

            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["provider"], "mock_validation_provider")
            self.assertFalse(result["execution"]["success"])
            self.assertEqual(len(result["execution"]["actions"]), 1)
            self.assertFalse(result["execution"]["actions"][0]["success"])
            self.assertEqual(
                result["execution"]["actions"][0]["message"],
                "Path is outside workspace",
            )

            self.assertFalse(Path(temp_dir, "escaped.txt").exists())
            self.assertFalse(Path(temp_dir).parent.joinpath("escaped.txt").exists())


if __name__ == "__main__":
    unittest.main()
