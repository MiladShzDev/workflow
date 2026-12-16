import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.computer_use.workflow import (
    IDEWorkflowComposer,
    WorkflowCapability,
    WorkflowRequest,
    WorkflowStep,
)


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


def _composer(action):
    registry = ActionRegistry()
    registry.register(action)
    return IDEWorkflowComposer(ActionExecutor(registry)), action


class WorkflowModelTests(unittest.TestCase):
    def test_workflow_and_step_are_immutable_and_copy_parameters(self):
        parameters = {"x": 10, "nested": {"items": ["a"]}}
        step = WorkflowStep("step-1", WorkflowCapability.CLICK, parameters)
        parameters["x"] = 99
        parameters["nested"]["items"].append("b")

        self.assertEqual(step.parameters["x"], 10)
        self.assertEqual(step.parameters["nested"]["items"], ("a",))
        with self.assertRaises(TypeError):
            step.parameters["x"] = 1

    def test_duplicate_step_ids_are_rejected(self):
        steps = (
            WorkflowStep("same", WorkflowCapability.CLICK, {"x": 1, "y": 2}),
            WorkflowStep("same", WorkflowCapability.CLICK, {"x": 3, "y": 4}),
        )
        with self.assertRaises(ValueError):
            WorkflowRequest("workflow-1", "request-1", steps, 2, 30)

    def test_bounds_are_enforced(self):
        with self.assertRaises(ValueError):
            WorkflowRequest("workflow-1", "request-1", (), 1, 30)
        with self.assertRaises(ValueError):
            WorkflowRequest(
                "workflow-1",
                "request-1",
                (WorkflowStep("step-1", WorkflowCapability.CLICK, {}),),
                1,
                601,
            )

    def test_step_timeout_cannot_exceed_workflow_timeout(self):
        with self.assertRaises(ValueError):
            WorkflowRequest(
                "workflow-1",
                "request-1",
                (WorkflowStep("step-1", WorkflowCapability.CLICK, {}, 31),),
                1,
                30,
            )


class WorkflowCompositionTests(unittest.TestCase):
    def test_translation_uses_canonical_computer_use_action(self):
        composer, action = _composer(_RecordingAction())
        request = composer.to_action_request(
            WorkflowStep(
                "step-1",
                WorkflowCapability.TYPE_TEXT,
                {"text": "hello"},
                5,
            )
        )

        self.assertEqual(request.name, "computer_use")
        self.assertEqual(request.parameters["action"], "type_text")
        self.assertEqual(request.parameters["parameters"], {"text": "hello"})
        self.assertEqual(request.parameters["timeout_seconds"], 5)
        self.assertEqual(action.calls, [])

    def test_execution_is_deterministic_and_stops_after_failure(self):
        action = _RecordingAction(
            [
                ActionResult(True, "first"),
                ActionResult(False, "second failed"),
                ActionResult(True, "must not run"),
            ]
        )
        composer, _ = _composer(action)
        workflow = WorkflowRequest(
            "workflow-1",
            "request-1",
            (
                WorkflowStep("one", WorkflowCapability.CLICK, {"x": 1, "y": 2}),
                WorkflowStep("two", WorkflowCapability.PRESS_KEY, {"key": "return"}),
                WorkflowStep("three", WorkflowCapability.WAIT, {"seconds": 1}),
            ),
            3,
            30,
        )

        result = composer.execute(workflow)

        self.assertFalse(result.success)
        self.assertEqual([item.step_id for item in result.steps], ["one", "two"])
        self.assertEqual(len(action.calls), 2)

    def test_unsupported_verify_fails_closed_without_execution(self):
        composer, action = _composer(_RecordingAction())
        step = WorkflowStep("verify", WorkflowCapability.VERIFY, {"expected": True})

        result = composer.execute(
            WorkflowRequest("workflow-1", "request-1", (step,), 1, 30)
        )

        self.assertFalse(result.success)
        self.assertIn("Unsupported workflow capability", result.message)
        self.assertEqual(action.calls, [])

    def test_later_unsupported_step_is_rejected_before_any_execution(self):
        action = _RecordingAction([ActionResult(True, "must not run")])
        composer, _ = _composer(action)
        workflow = WorkflowRequest(
            "workflow-1",
            "request-1",
            (
                WorkflowStep("first", WorkflowCapability.CLICK, {"x": 1, "y": 2}),
                WorkflowStep("verify", WorkflowCapability.VERIFY, {"expected": True}),
            ),
            2,
            30,
        )

        result = composer.execute(workflow)

        self.assertFalse(result.success)
        self.assertIn("Unsupported workflow capability", result.message)
        self.assertEqual(result.steps, ())
        self.assertEqual(action.calls, [])

    def test_step_timeout_is_bounded_by_remaining_workflow_budget(self):
        action = _RecordingAction([ActionResult(True, "ok")])
        composer, _ = _composer(action)
        workflow = WorkflowRequest(
            "workflow-1",
            "request-1",
            (WorkflowStep("step-1", WorkflowCapability.CLICK, {}, 30),),
            1,
            30,
        )

        result = composer.execute(workflow)

        self.assertTrue(result.success)
        effective_timeout = action.calls[0].parameters["timeout_seconds"]
        self.assertGreaterEqual(effective_timeout, 1)
        self.assertLessEqual(effective_timeout, 30)

    def test_discovery_application_is_currently_unsupported_by_action_boundary(self):
        composer, action = _composer(_RecordingAction())
        step = WorkflowStep(
            "discover",
            WorkflowCapability.DISCOVER_APPLICATION,
            {"application": "Visual Studio Code"},
        )

        result = composer.execute(
            WorkflowRequest("workflow-1", "request-1", (step,), 1, 30)
        )

        self.assertFalse(result.success)
        self.assertIn("Unsupported workflow capability", result.message)
        self.assertEqual(action.calls, [])

    def test_observe_ui_text_maps_to_text_only_computer_use_action(self):
        composer, action = _composer(_RecordingAction())
        request = composer.to_action_request(
            WorkflowStep(
                "observe",
                WorkflowCapability.OBSERVE_UI_TEXT,
                {"application_id": "com.apple.TextEdit"},
            )
        )
        self.assertEqual(request.name, "computer_use")
        self.assertEqual(request.parameters["action"], "observe_ui_text")
        self.assertEqual(
            request.parameters["parameters"],
            {"application_id": "com.apple.TextEdit"},
        )
        self.assertEqual(action.calls, [])

    def test_wait_maps_to_existing_wait_for_capability(self):
        composer, action = _composer(_RecordingAction())
        request = composer.to_action_request(
            WorkflowStep("wait", WorkflowCapability.WAIT, {"condition": "ready"})
        )
        self.assertEqual(request.parameters["action"], "wait_for")
        self.assertEqual(request.parameters["parameters"], {"condition": "ready"})
        self.assertEqual(action.calls, [])


if __name__ == "__main__":
    unittest.main()
