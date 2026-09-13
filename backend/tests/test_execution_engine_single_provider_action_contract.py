import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator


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


class ExecutionEngineSingleProviderActionContractTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        orchestrator = Orchestrator.__new__(Orchestrator)
        orchestrator.execute = Mock()
        return ExecutionEngine(orchestrator, context), context

    async def test_malformed_action_entry_is_rejected_before_orchestrator(self):
        engine, context = self._engine()
        bridge_result = {
            "success": True,
            "provider": "provider_a",
            "request_id": "single-action-001",
            "result": "candidate",
            "actions": [
                {"name": "create_file", "parameters": {"path": "valid.txt"}},
                {"invalid": True},
            ],
        }

        with patch.object(
            engine.bridge,
            "execute",
            new=AsyncMock(return_value=bridge_result),
        ):
            result = await engine.execute(
                project_id="project",
                capability="coding",
                task="create valid.txt",
                request_id="single-action-001",
                provider_name="provider_a",
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["provider"], "provider_a")
        self.assertIn("Invalid provider actions", result["execution"]["reason"])
        self.assertEqual(result["execution"]["actions"], [])
        engine.orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_valid_single_provider_actions_are_still_executed(self):
        engine, context = self._engine()
        bridge_result = {
            "success": True,
            "provider": "provider_a",
            "request_id": "single-action-002",
            "result": "candidate",
            "actions": [
                {"name": "create_file", "parameters": {"path": "valid.txt"}},
            ],
        }
        from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult

        action_request = ActionRequest(
            name="create_file",
            parameters={"path": "valid.txt"},
        )
        orchestrator_result = ActionExecutionResult(
            request=action_request,
            result=ActionResult(success=True, message="ok", data={}),
        )
        engine.orchestrator.execute.return_value = [orchestrator_result]

        with patch.object(
            engine.bridge,
            "execute",
            new=AsyncMock(return_value=bridge_result),
        ):
            result = await engine.execute(
                project_id="project",
                capability="coding",
                task="create valid.txt",
                request_id="single-action-002",
                provider_name="provider_a",
            )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["execution"]["actions"][0]["name"], "create_file")
        engine.orchestrator.execute.assert_called_once()
        self.assertEqual(context.tasks[0]["status"], "completed")


if __name__ == "__main__":
    unittest.main()
