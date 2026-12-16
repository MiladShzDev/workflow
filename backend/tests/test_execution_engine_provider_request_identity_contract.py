import unittest
from types import SimpleNamespace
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


class ExecutionEngineProviderRequestIdentityContractTests(
    unittest.IsolatedAsyncioTestCase
):
    def _engine(self):
        context = FakeContext()
        orchestrator = Mock(spec=Orchestrator)
        return ExecutionEngine(orchestrator, context), context, orchestrator

    async def test_request_identity_mismatch_fails_closed_before_actions(self):
        engine, context, orchestrator = self._engine()
        bridge_result = {
            "success": True,
            "provider": "provider_a",
            "request_id": "different-request",
            "result": "candidate",
            "actions": [
                {"name": "create_file", "parameters": {"path": "blocked.txt"}}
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
                task="create blocked.txt",
                request_id="request-001",
                provider_name="provider_a",
                semantic_intent=SimpleNamespace(requires_execution=True, operations=[]),
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["execution"]["reason"], "Request identity mismatch")
        self.assertEqual(result["execution"]["request_id"], "request-001")
        orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")

    async def test_non_string_request_identity_fails_closed_before_actions(self):
        engine, context, orchestrator = self._engine()
        bridge_result = {
            "success": True,
            "provider": "provider_a",
            "request_id": 123,
            "result": "candidate",
            "actions": [],
        }

        with patch.object(
            engine.bridge,
            "execute",
            new=AsyncMock(return_value=bridge_result),
        ):
            result = await engine.execute(
                project_id="project",
                capability="research",
                task="explain result",
                request_id="request-002",
                provider_name="provider_a",
                semantic_intent=SimpleNamespace(requires_execution=True, operations=[]),
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["execution"]["reason"], "Request identity mismatch")
        self.assertEqual(result["execution"]["request_id"], "request-002")
        orchestrator.execute.assert_not_called()
        self.assertEqual(context.tasks[0]["status"], "failed")


if __name__ == "__main__":
    unittest.main()
