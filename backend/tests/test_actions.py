import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator


class MockAction(Action):
    name = "mock_action"

    def execute(
        self,
        request: ActionRequest,
    ) -> ActionResult:
        return ActionResult(
            success=True,
            message="Mock action executed",
            data=request.parameters,
        )


class ActionValidatorTests(unittest.TestCase):

    def setUp(self):
        self.registry = ActionRegistry()
        self.registry.register(MockAction())
        self.validator = ActionValidator(self.registry)

    def test_valid_action(self):
        request = ActionRequest(
            name="mock_action",
            parameters={"value": "test"},
        )

        result = self.validator.validate(request)

        self.assertTrue(result.success)
        self.assertEqual(result.message, "Action is valid")
        self.assertEqual(
            result.data,
            {"action": "mock_action"},
        )

    def test_invalid_request_type(self):
        result = self.validator.validate("invalid")

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid action request",
        )

    def test_missing_action_name(self):
        request = ActionRequest(
            name="",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action name is required",
        )

    def test_invalid_parameters(self):
        request = ActionRequest(
            name="mock_action",
            parameters=[],
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid parameters for action: mock_action",
        )

    def test_unknown_action(self):
        request = ActionRequest(
            name="unknown_action",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action not found: unknown_action",
        )

    def test_action_name_is_trimmed(self):
        request = ActionRequest(
            name="  mock_action  ",
            parameters={},
        )

        result = self.validator.validate(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.data,
            {"action": "mock_action"},
        )


class ActionExecutorTests(unittest.TestCase):

    def setUp(self):
        self.registry = ActionRegistry()
        self.registry.register(MockAction())
        self.executor = ActionExecutor(self.registry)

    def test_execute_valid_action(self):
        request = ActionRequest(
            name="mock_action",
            parameters={"value": "hello"},
        )

        result = self.executor.execute(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.message,
            "Mock action executed",
        )
        self.assertEqual(
            result.data,
            {"value": "hello"},
        )

    def test_execute_unknown_action(self):
        request = ActionRequest(
            name="unknown_action",
            parameters={},
        )

        result = self.executor.execute(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Action not found: unknown_action",
        )

    def test_execute_invalid_request(self):
        result = self.executor.execute("invalid")

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid action request",
        )

    def test_execute_invalid_parameters(self):
        request = ActionRequest(
            name="mock_action",
            parameters=[],
        )

        result = self.executor.execute(request)

        self.assertFalse(result.success)
        self.assertEqual(
            result.message,
            "Invalid parameters for action: mock_action",
        )

    def test_execute_trimmed_action_name(self):
        request = ActionRequest(
            name="  mock_action  ",
            parameters={"value": 123},
        )

        result = self.executor.execute(request)

        self.assertTrue(result.success)
        self.assertEqual(
            result.data,
            {"value": 123},
        )


if __name__ == "__main__":
    unittest.main()