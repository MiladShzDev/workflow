import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent.execution.execution_engine import ExecutionEngine
from agent.orchestrator import Orchestrator


class FakeContext:
    def __init__(self):
        self.tasks = []

    def add_task(self, task):
        self.tasks.append({"task": task, "status": "created"})

    def add_provider_event(self, provider, event):
        pass

    def add_file_change(self, file, action):
        pass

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


class ExecutionEngineFalsePositiveCompletionTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        context.add_task("create test01.dart")
        orchestrator = Orchestrator.__new__(Orchestrator)
        orchestrator.execute = Mock()
        return ExecutionEngine(orchestrator, context), context

    async def test_coding_explanation_only_response_cannot_complete_task(self):
        engine, context = self._engine()

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ):
            result = await engine._execute_actions(
                project_id="project",
                task="create test01.dart with a TextField",
                request_id="false-positive-001",
                provider="openai",
                route={"provider": "openai"},
                actions=[],
                task_index=0,
                context=context,
                execution_result={
                    "result": "Data analysis isn't available right now.",
                    "metadata": {},
                    "raw": {"response": "Data analysis isn't available right now."},
                    "semantic": {
                        "intent": "explanation_only",
                        "requires_execution": False,
                    },
                },
                event_type="response_action_executed",
                started_event_type=None,
                completion_message="provider execution completed",
                failure_message="provider action execution failed",
                capability="coding",
            )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "provider_response_not_executable",
        )
        self.assertEqual(context.tasks[0]["status"], "failed")
        self.assertEqual(context.tasks[0]["actions"], [])

    async def test_non_coding_explanation_only_response_keeps_existing_semantics(self):
        engine, context = self._engine()

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ):
            result = await engine._execute_actions(
                project_id="project",
                task="explain dependency injection",
                request_id="false-positive-002",
                provider="openai",
                route={"provider": "openai"},
                actions=[],
                task_index=0,
                context=context,
                execution_result={
                    "result": "Dependency injection is...",
                    "metadata": {},
                    "raw": {"response": "Dependency injection is..."},
                    "semantic": {
                        "intent": "explanation_only",
                        "requires_execution": False,
                    },
                },
                event_type="response_action_executed",
                started_event_type=None,
                completion_message="provider execution completed",
                failure_message="provider action execution failed",
            )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(context.tasks[0]["status"], "completed")


    async def test_provider_execution_path_rejects_non_executable_coding_response(self):
        engine, context = self._engine()
        engine.router.select_provider = Mock(
            return_value={
                "provider": "openai",
                "reason": "test route",
            }
        )
        engine.bridge.execute = AsyncMock(
            return_value={
                "success": True,
                "provider": "openai",
                "request_id": "false-positive-003",
                "result": "I cannot perform that action.",
                "actions": [],
                "metadata": {},
                "raw": {"response": "I cannot perform that action."},
                "semantic": {
                    "intent": "explanation_only",
                    "requires_execution": False,
                },
            }
        )

        with patch(
            "agent.execution.execution_engine.event_manager.publish",
            new=AsyncMock(),
        ):
            result = await engine.execute(
                project_id="project",
                capability="coding",
                task="create test01.dart with a TextField",
                request_id="false-positive-003",
            )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["execution"]["reason"],
            "provider_response_not_executable",
        )
        self.assertEqual(context.tasks[-1]["status"], "failed")

if __name__ == "__main__":
    unittest.main()
