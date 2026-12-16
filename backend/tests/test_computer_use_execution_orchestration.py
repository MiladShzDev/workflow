import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.computer_use.orchestration import (
    ComputerUseExecutionOrchestrator,
    ExecutionStatus,
)
from agent.computer_use.workflow import WorkflowCapability, WorkflowRequest, WorkflowStep


class _RecordingAction(Action):
    name = "computer_use"

    def __init__(self, results=None):
        self.calls = []
        self.results = list(results or [])

    def execute(self, request: ActionRequest) -> ActionResult:
        self.calls.append(request)
        if self.results:
            return self.results.pop(0)
        return ActionResult(True, "ok")


def _orchestrator(action, is_cancelled=None):
    registry = ActionRegistry()
    registry.register(action)
    return ComputerUseExecutionOrchestrator(
        ActionExecutor(registry), is_cancelled=is_cancelled
    ), action


def _workflow(*steps, timeout=30):
    return WorkflowRequest("workflow-1", "request-1", tuple(steps), len(steps), timeout)


class ExecutionOrchestrationTests(unittest.TestCase):
    def test_steps_execute_in_order_and_complete(self):
        orchestrator, action = _orchestrator(_RecordingAction())
        result = orchestrator.execute(
            _workflow(
                WorkflowStep("one", WorkflowCapability.CLICK, {"x": 1, "y": 2}),
                WorkflowStep("two", WorkflowCapability.PRESS_KEY, {"key": "return"}),
            )
        )
        self.assertEqual(result.status, ExecutionStatus.COMPLETED)
        self.assertEqual([step.step_id for step in result.steps], ["one", "two"])
        self.assertEqual([call.parameters["action"] for call in action.calls], ["click", "press_key"])

    def test_failure_stops_following_steps(self):
        orchestrator, action = _orchestrator(
            _RecordingAction([ActionResult(True, "ok"), ActionResult(False, "failed"), ActionResult(True, "no")])
        )
        result = orchestrator.execute(
            _workflow(
                WorkflowStep("one", WorkflowCapability.CLICK, {}),
                WorkflowStep("two", WorkflowCapability.PRESS_KEY, {"key": "return"}),
                WorkflowStep("three", WorkflowCapability.CLICK, {}),
            )
        )
        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual([step.status for step in result.steps], [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED])
        self.assertEqual(len(action.calls), 2)

    def test_unsupported_later_step_is_rejected_before_execution(self):
        orchestrator, action = _orchestrator(_RecordingAction())
        result = orchestrator.execute(
            _workflow(
                WorkflowStep("one", WorkflowCapability.CLICK, {}),
                WorkflowStep("verify", WorkflowCapability.VERIFY, {"expected": True}),
            )
        )
        self.assertEqual(result.status, ExecutionStatus.FAILED)
        self.assertEqual(result.steps, ())
        self.assertEqual(action.calls, [])

    def test_cancellation_stops_before_next_step(self):
        state = {"cancelled": False}

        def cancelled():
            return state["cancelled"]

        action = _RecordingAction([ActionResult(True, "ok")])
        orchestrator, _ = _orchestrator(action, cancelled)
        state["cancelled"] = True
        result = orchestrator.execute(_workflow(WorkflowStep("one", WorkflowCapability.CLICK, {})))
        self.assertEqual(result.status, ExecutionStatus.CANCELLED)
        self.assertEqual(action.calls, [])

    def test_timeout_is_bounded_in_forwarded_request(self):
        orchestrator, action = _orchestrator(_RecordingAction())
        result = orchestrator.execute(
            _workflow(WorkflowStep("one", WorkflowCapability.CLICK, {}, 2), timeout=5)
        )
        self.assertEqual(result.status, ExecutionStatus.COMPLETED)
        self.assertGreaterEqual(action.calls[0].parameters["timeout_seconds"], 1)
        self.assertLessEqual(action.calls[0].parameters["timeout_seconds"], 2)


if __name__ == "__main__":
    unittest.main()
