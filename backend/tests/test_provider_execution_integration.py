import unittest
from unittest.mock import patch

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.actions.registry import ActionRegistry
from agent.execution.execution_engine import ExecutionEngine
from agent.execution.provider_bridge import ProviderBridge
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

    async def send(self, message, request_id):
        self.sent.append((message, request_id))
        return self.response


class FakeContext:
    def __init__(self):
        self.tasks = []

    def get_context(self):
        return {"tasks": self.tasks}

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

    def _engine(self):
        registry = ActionRegistry()
        executor = ActionExecutor(registry)
        orchestrator = Orchestrator(executor)
        context = FakeContext()
        return ExecutionEngine(orchestrator, context), context

    async def test_provider_response_reaches_executor_through_canonical_pipeline(self):
        engine, context = self._engine()
        context.tasks.append({"status": "created"})

        provider = FakeProvider(
            {
                "response": "فایل ایجاد شد.",
                "actions": [
                    ProviderAction(
                        name="create",
                        parameters={"file": "integration.txt"},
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

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["actions"][0]["name"],
            "create_file",
        )
        self.assertFalse(result["execution"]["actions"][0]["success"])
        self.assertEqual(
            result["execution"]["actions"][0]["message"],
            "Workspace manager is required",
        )
        self.assertEqual(provider.sent[0][1], "provider-integration-001")

    async def test_provider_unsafe_action_is_rejected_before_workspace_execution(self):
        engine, context = self._engine()
        context.tasks.append({"status": "created"})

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
        self.assertIn("blocked", action_result["message"].lower())
        self.assertEqual(context.tasks[0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
