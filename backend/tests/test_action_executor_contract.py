import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry


class FakeAction(Action):
    name = "fake"

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def execute(self, request):
        if self.error is not None:
            raise self.error
        return self.result


class FakeValidator:
    def validate(self, request):
        return ActionResult(success=True, message="valid", data={})


class ActionExecutorContractTests(unittest.TestCase):
    def _executor(self, action):
        registry = ActionRegistry()
        registry.register(action)
        executor = ActionExecutor(registry)
        executor._validator = FakeValidator()
        return executor

    def test_action_exception_is_converted_to_failure(self):
        executor = self._executor(
            FakeAction(error=RuntimeError("workspace failure"))
        )

        result = executor.execute(ActionRequest(name="fake"))

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action execution failed: workspace failure",
        )
        self.assertEqual(result.data, {})

    def test_non_action_result_is_rejected(self):
        executor = self._executor(
            FakeAction(result={"success": True})
        )

        result = executor.execute(ActionRequest(name="fake"))

        self.assertFalse(result.success)
        self.assertEqual(result.message, "Action returned an invalid result")

    def test_invalid_action_result_fields_are_rejected(self):
        cases = [
            ActionResult(success="true", message="ok", data={}),
            ActionResult(success=True, message=123, data={}),
            ActionResult(success=True, message="ok", data=[]),
        ]
        messages = [
            "Action returned an invalid success flag",
            "Action returned an invalid message",
            "Action returned invalid result data",
        ]

        for action_result, expected_message in zip(cases, messages):
            with self.subTest(expected_message=expected_message):
                executor = self._executor(FakeAction(result=action_result))
                result = executor.execute(ActionRequest(name="fake"))

                self.assertFalse(result.success)
                self.assertEqual(result.message, expected_message)

    def test_valid_action_result_is_preserved(self):
        action_result = ActionResult(
            success=True,
            message="created",
            data={"path": "file.txt"},
        )
        executor = self._executor(FakeAction(result=action_result))

        result = executor.execute(ActionRequest(name="fake"))

        self.assertIs(result, action_result)


if __name__ == "__main__":
    unittest.main()
