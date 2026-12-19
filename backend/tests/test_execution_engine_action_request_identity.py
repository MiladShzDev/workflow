import asyncio
import unittest

from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult
from agent.execution.execution_engine import ExecutionEngine


class _Context:
    def __init__(self):
        self.tasks = []

    def get_context(self):
        return {"tasks": self.tasks}

    def add_decision(self, decision):
        pass

    def add_file_change(self, file, action):
        pass

    def add_provider_event(self, provider, event):
        pass

    def update_task(self, index, status, message, execution, actions):
        self.tasks[index]["status"] = status


class _Orchestrator:
    def __init__(self, results):
        self.results = results
        self.received_request_id = None

    def execute(self, actions, request_id=None):
        self.received_request_id = request_id
        return self.results


class ExecutionEngineActionRequestIdentityTests(unittest.TestCase):

    def _engine(self, results):
        context = _Context()
        context.tasks.append({})
        orchestrator = _Orchestrator(results)
        return ExecutionEngine(orchestrator, context), orchestrator

    def test_request_identity_is_forwarded_to_orchestrator(self):
        request_id = "request-123"
        request = ActionRequest(name="read_file", parameters={"path": "a.txt"})
        result = ActionExecutionResult(
            request=request,
            result=ActionResult(success=True, message="ok"),
            request_id=request_id,
        )
        engine, orchestrator = self._engine([result])

        output = asyncio.run(
            engine._execute_actions(
                "project",
                "read a.txt",
                request_id,
                "local",
                {"provider": "local"},
                [request],
                0,
                engine.context,
                {"result": "", "metadata": {}, "raw": None, "semantic": {}},
                "action_executed",
                None,
                "completed",
                "failed",
            )
        )

        self.assertEqual(orchestrator.received_request_id, request_id)
        self.assertEqual(output["status"], "completed")

    def test_mismatched_action_result_identity_fails_before_result_processing(self):
        request = ActionRequest(name="read_file", parameters={"path": "a.txt"})
        result = ActionExecutionResult(
            request=request,
            result=ActionResult(success=True, message="ok"),
            request_id="wrong-request",
        )
        engine, orchestrator = self._engine([result])

        output = asyncio.run(
            engine._execute_actions(
                "project",
                "read a.txt",
                "request-123",
                "local",
                {"provider": "local"},
                [request],
                0,
                engine.context,
                {"result": "", "metadata": {}, "raw": None, "semantic": {}},
                "action_executed",
                None,
                "completed",
                "failed",
            )
        )

        self.assertEqual(orchestrator.received_request_id, "request-123")
        self.assertEqual(output["status"], "failed")
        self.assertEqual(output["execution"]["actions"], [])


if __name__ == "__main__":
    unittest.main()
