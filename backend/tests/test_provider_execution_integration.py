import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.actions.command import CommandAction
from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.command_executor import CommandExecutor
from agent.execution.execution_engine import ExecutionEngine
from agent.filesystem import FileSystemManager
from agent.orchestrator import Orchestrator
from agent.response.models import ProviderAction
from agent.workspace import WorkspaceManager


class FakeProvider:
    name = "fake_provider"

    def __init__(self, response):
        self.response = response
        self.sent = []

    def status(self):
        return {"connected": True}

    async def send(self, message, request_id, *, interaction_kind="execution"):
        self.sent.append((message, request_id, interaction_kind))
        if interaction_kind == "semantic_admission":
            return {
                "success": True,
                "request_id": request_id,
                "response": {
                    "language": "en",
                    "confidence": 0.99,
                    "intent_class": "TASK",
                    "evidence": ["integration test semantic admission"],
                    "goal": "Execute the requested task through the provider action pipeline.",
                    "entities": {},
                    "requirements": [],
                    "constraints": {},
                    "operations": [],
                },
            }
        return self.response


class FakeContext:
    def __init__(self):
        self.tasks = []
        self.provider_events = []
        self.file_changes = []

    def add_task(self, task):
        self.tasks.append({"task": task, "status": "created"})

    def add_provider_event(self, provider, event):
        self.provider_events.append({"provider": provider, "event": event})

    def add_file_change(self, file, action):
        self.file_changes.append({"file": file, "action": action})

    def get_context(self):
        return {
            "tasks": self.tasks,
            "provider_events": self.provider_events,
            "file_changes": self.file_changes,
        }

    def update_task(self, index, status, message, execution, actions):
        self.tasks[index].update(
            {
                "status": status,
                "message": message,
                "execution": execution,
                "actions": actions,
            }
        )


class ProviderExecutionIntegrationTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self._temp_dirs = []

    def tearDown(self):
        for temp_dir in self._temp_dirs:
            temp_dir.cleanup()

    def _engine(self):
        temp_dir = tempfile.TemporaryDirectory()
        self._temp_dirs.append(temp_dir)

        workspace_manager = WorkspaceManager()
        workspace_manager.set_workspace(temp_dir.name)
        filesystem = FileSystemManager(workspace_manager)
        command_executor = CommandExecutor()

        registry = ActionRegistry()
        registry.register(CreateFileAction(filesystem))
        registry.register(CommandAction(command_executor, workspace_manager))

        executor = ActionExecutor(
            registry,
            workspace_manager=workspace_manager,
            command_executor=command_executor,
        )
        orchestrator = Orchestrator(executor)
        context = FakeContext()
        return ExecutionEngine(orchestrator, context), context, Path(temp_dir.name)

    async def test_provider_response_reaches_executor_through_canonical_pipeline(self):
        engine, context, workspace = self._engine()

        provider = FakeProvider(
            {
                "response": "فایل ایجاد شد.",
                "actions": [
                    ProviderAction(
                        name="create",
                        parameters={
                            "file": "integration.txt",
                            "content": "",
                        },
                    )
                ],
            }
        )

        with patch(
            "agent.execution.provider_bridge.get_provider",
            return_value=provider,
        ):
            result = await engine.execute(
                project_id="integration-project",
                capability="coding",
                task="فایل integration.txt را ایجاد کن",
                request_id="provider-integration-001",
                provider_name="fake_provider",
            )

        action_result = result["execution"]["actions"][0]
        self.assertEqual(result["status"], "completed")
        self.assertEqual(action_result["name"], "create_file")
        self.assertTrue(action_result["success"])
        self.assertEqual(action_result["message"], "Created file: integration.txt")
        self.assertEqual(
            (workspace / "integration.txt").read_text(encoding="utf-8"),
            "",
        )
        self.assertEqual(provider.sent[0][1], "provider-integration-001")
        self.assertEqual(context.tasks[0]["status"], "completed")
        self.assertEqual(context.provider_events[0]["provider"], "fake_provider")

    async def test_provider_unsafe_action_is_rejected_before_workspace_execution(self):
        engine, context, workspace = self._engine()

        provider = FakeProvider(
            {
                "response": "",
                "actions": [
                    {
                        "name": "command",
                        "parameters": {
                            "command": "find . -delete",
                        },
                    }
                ],
            }
        )

        with patch(
            "agent.execution.provider_bridge.get_provider",
            return_value=provider,
        ):
            result = await engine.execute(
                project_id="integration-project",
                capability="coding",
                task="فایل‌ها را پاک کن",
                request_id="provider-integration-002",
                provider_name="fake_provider",
            )

        action_result = result["execution"]["actions"][0]
        self.assertEqual(result["status"], "failed")
        self.assertFalse(action_result["success"])
        self.assertEqual(action_result["message"], "Command is not allowed")
        self.assertEqual(context.tasks[0]["status"], "failed")
        self.assertEqual(list(workspace.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
