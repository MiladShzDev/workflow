import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator


class FakeContext:
    def __init__(self):
        self.tasks = []

    def add_task(self, task):
        self.tasks.append({"task": task, "status": "created"})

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


class ExecutionEngineProviderFailureLifecycleTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        orchestrator = Orchestrator.__new__(Orchestrator)
        return ExecutionEngine(orchestrator, context), context

    async def test_provider_failure_emits_terminal_execution_result_event(self):
        engine, context = self._engine()
        bridge_result = {
            "success": False,
            "provider": "provider_a",
            "request_id": "provider-failure-001",
            "result": "",
            "actions": [],
            "reason": "provider unavailable",
            "metadata": {"retryable": True},
        }

        with (
            patch.object(
                engine.bridge,
                "execute",
                new=AsyncMock(return_value=bridge_result),
            ),
            patch(
                "agent.execution.execution_engine.event_manager.publish",
                new=AsyncMock(),
            ) as publish,
        ):
            result = await engine.execute(
                project_id="project",
                capability="coding",
                task="perform task",
                request_id="provider-failure-001",
                provider_name="provider_a",
            )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(context.tasks[0]["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "provider unavailable",
        )
        publish.assert_any_await(
            {
                "type": "execution_result_ready",
                "request_id": "provider-failure-001",
                "provider": "provider_a",
                "result": result["execution"],
            }
        )


if __name__ == "__main__":
    unittest.main()
