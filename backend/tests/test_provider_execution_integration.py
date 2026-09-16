import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agent.actions.executor import ActionExecutor
from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator
from agent.response.models import ProviderAction
from agent.execution.provider_bridge import ProviderBridge


class FakeContext:
    def __init__(self):
        self.tasks = []
        self.provider_events = []

    def get_context(self):
        return {
            "tasks": self.tasks,
            "files": [],
            "providers": [],
        }

    def update_task(self, index, status, message, result, actions):
        self.tasks[index]["status"] = status
        self.tasks[index]["message"] = message
        self.tasks[index]["result"] = result
        self.tasks[index]["actions"] = actions


class FakeProvider:
    def __init__(self, response):
        self.response = response
        self.sent = []

    async def send_prompt(self, task, request_id=None):
        self.sent.append((task, request_id))
        return self.response


class ProviderExecutionIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        temp_dir = TemporaryDirectory()
        workspace_manager = WorkspaceManager(Path(temp_dir.name))
        command_executor = CommandExecutor(workspace_manager)
        executor = ActionExecutor(
            workspace_manager=workspace_manager,
            command_executor=command_executor,
        )
        orchestrator = Orchestrator(executor)
        context = FakeContext()
        context.tasks.append({"status": "running"})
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
                task="پاک کن",
                request_id="provider-integration-unsafe-001",
                provider_name="fake_provider",
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["execution"]["actions"], [])
        self.assertFalse((workspace / "integration.txt").exists())
        self.assertEqual(context.tasks[0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
