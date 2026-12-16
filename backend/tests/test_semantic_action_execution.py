import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionResult
from agent.actions.validator import ActionValidator
from agent.domain.provider_intelligence_assignment import StructuredIntelligenceResult
from agent.semantic.intelligence_action_execution import (
    StructuredIntelligenceActionExecutionBoundary,
)
from agent.semantic.action_mapper import ActionMapper


class _Validator(ActionValidator):
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    def validate(self, request):
        self.calls.append(request)
        return ActionResult(
            success=self.accepted,
            message="accepted" if self.accepted else "rejected",
        )


class _Executor(ActionExecutor):
    def __init__(self):
        self.calls = []

    def execute(self, request):
        self.calls.append(request)
        return ActionResult(
            success=True,
            message="executed",
            data={"action": request.name},
        )


def _result(actions, *, semantic=None, task_id="task-1", request_id="request-1"):
    return StructuredIntelligenceResult(
        task_id=task_id,
        request_id=request_id,
        provider_id="provider-1",
        success=True,
        result="structured execution request",
        actions=tuple(actions),
        semantic=semantic,
    )


class StructuredIntelligenceActionExecutionTests(unittest.TestCase):
    def _boundary(self, *, accepted=True):
        validator = _Validator(accepted=accepted)
        executor = _Executor()
        boundary = StructuredIntelligenceActionExecutionBoundary(
            action_mapper=ActionMapper(),
            action_validator=validator,
            action_executor=executor,
        )
        return boundary, validator, executor

    def test_prepare_maps_structured_result_through_semantic_and_action_protocol(self):
        boundary, _, _ = self._boundary()
        actions = boundary.prepare(
            _result(
                [
                    {
                        "action": "create",
                        "parameters": {
                            "path": "hello.txt",
                            "content": "hello",
                        },
                    }
                ],
                semantic={"intent": "file_creation", "requires_execution": True},
            )
        )

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters,
            {"path": "hello.txt", "content": "hello"},
        )

    def test_malformed_structured_action_fails_closed(self):
        boundary, _, _ = self._boundary()

        with self.assertRaisesRegex(ValueError, "Structured action name is required"):
            boundary.prepare(_result([{"parameters": {"path": "hello.txt"}}]))

    def test_unknown_action_fails_at_canonical_action_protocol(self):
        boundary, _, _ = self._boundary()

        with self.assertRaisesRegex(ValueError, "Unknown action at index 0"):
            boundary.prepare(
                _result(
                    [{"action": "unknown_action", "path": "hello.txt"}]
                )
            )

    def test_identity_mismatch_is_rejected_before_execution(self):
        boundary, _, executor = self._boundary()

        with self.assertRaisesRegex(ValueError, "task_id does not match"):
            boundary.execute(
                _result([{"action": "create_file", "path": "hello.txt"}]),
                expected_task_id="other-task",
            )

        self.assertEqual(executor.calls, [])

    def test_failed_intelligence_result_cannot_execute_actions(self):
        boundary, _, executor = self._boundary()
        result = StructuredIntelligenceResult(
            task_id="task-1",
            request_id="request-1",
            provider_id="provider-1",
            success=False,
            result="provider failed",
            actions=(),
            reason="provider failure",
        )

        with self.assertRaisesRegex(ValueError, "unsuccessful"):
            boundary.execute(result)

        self.assertEqual(executor.calls, [])

    def test_validator_rejection_prevents_any_execution(self):
        boundary, validator, executor = self._boundary(accepted=False)

        with self.assertRaisesRegex(ValueError, "validation rejected"):
            boundary.execute(
                _result(
                    [
                        {"action": "create_file", "path": "one.txt"},
                        {"action": "create_file", "path": "two.txt"},
                    ]
                )
            )

        self.assertEqual(len(validator.calls), 1)
        self.assertEqual(executor.calls, [])

    def test_execution_starts_only_after_all_actions_validate(self):
        boundary, validator, executor = self._boundary(accepted=True)

        executions = boundary.execute(
            _result(
                [
                    {"action": "create_file", "path": "one.txt"},
                    {"action": "create_file", "path": "two.txt"},
                ]
            )
        )

        self.assertEqual(len(validator.calls), 2)
        self.assertEqual(len(executor.calls), 2)
        self.assertEqual(len(executions), 2)
        self.assertTrue(all(item.result.success for item in executions))
        self.assertTrue(
            all(item.request_id == "request-1" for item in executions)
        )

    def test_semantic_requires_execution_false_rejects_nonempty_actions(self):
        boundary, _, executor = self._boundary()

        with self.assertRaisesRegex(ValueError, "requires_execution=true"):
            boundary.prepare(
                _result(
                    [{"action": "create_file", "path": "hello.txt"}],
                    semantic={
                        "intent": "explanation",
                        "requires_execution": False,
                    },
                )
            )

        self.assertEqual(executor.calls, [])


if __name__ == "__main__":
    unittest.main()
