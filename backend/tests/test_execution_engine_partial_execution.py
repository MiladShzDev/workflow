import unittest
from unittest.mock import Mock

from agent.actions.models import ActionExecutionResult, ActionResult
from agent.actions.protocol import ActionProtocol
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

    def add_decision(self, decision):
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


class ExecutionEnginePartialExecutionTests(unittest.IsolatedAsyncioTestCase):
    def _engine(self):
        context = FakeContext()
        orchestrator = Orchestrator.__new__(Orchestrator)
        orchestrator.execute = Mock()
        return ExecutionEngine(orchestrator, context), context

    async def test_partial_action_execution_preserves_executed_prefix_and_omits_unexecuted_actions(self):
        engine, context = self._engine()
        actions = ActionProtocol.normalize_many_strict(
            [
                {
                    "name": "create_file",
                    "parameters": {"path": "one.txt", "content": "one"},
                },
                {
                    "name": "create_file",
                    "parameters": {"path": "two.txt", "content": "two"},
                },
                {
                    "name": "create_file",
                    "parameters": {"path": "three.txt", "content": "three"},
                },
            ]
        )
        orchestrator_results = [
            ActionExecutionResult(
                request=actions[0],
                result=ActionResult(success=True, message="created", data={"path": "one.txt"}),
                request_id="partial-001",
            ),
            ActionExecutionResult(
                request=actions[1],
                result=ActionResult(success=False, message="write failed", data={}),
                request_id="partial-001",
            ),
        ]
        engine.orchestrator.execute.return_value = orchestrator_results

        result = await engine._execute_actions(
            project_id="project",
            task="create three files",
            request_id="partial-001",
            provider="local",
            route={"provider": "local"},
            actions=actions,
            task_index=0,
            context=context,
            execution_result={"result": "created", "metadata": {}, "raw": None, "semantic": {}},
            event_type="action_executed",
            started_event_type=None,
            completion_message="completed",
            failure_message="failed",
        ) if context.tasks else None

        if result is None:
            context.add_task("create three files")
            result = await engine._execute_actions(
                project_id="project",
                task="create three files",
                request_id="partial-001",
                provider="local",
                route={"provider": "local"},
                actions=actions,
                task_index=0,
                context=context,
                execution_result={"result": "created", "metadata": {}, "raw": None, "semantic": {}},
                event_type="action_executed",
                started_event_type=None,
                completion_message="completed",
                failure_message="failed",
            )

        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["execution"]["success"])
        self.assertEqual(len(result["execution"]["actions"]), 2)
        self.assertEqual(result["execution"]["actions"][0]["data"]["path"], "one.txt")
        self.assertTrue(result["execution"]["actions"][0]["success"])
        self.assertFalse(result["execution"]["actions"][1]["success"])
        self.assertEqual(result["execution"]["actions"][1]["message"], "write failed")
        self.assertEqual(
            [item["name"] for item in result["execution"]["actions"]],
            ["create_file", "create_file"],
        )
        engine.orchestrator.execute.assert_called_once_with(actions, request_id="partial-001")
        self.assertEqual(context.tasks[0]["status"], "failed")
        self.assertEqual(len(context.tasks[0]["actions"]), 2)


if __name__ == "__main__":
    unittest.main()
