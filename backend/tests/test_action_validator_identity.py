import unittest

from agent.actions.models import Action, ActionRequest
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator


class DummyAction(Action):
    name = "create_file"

    def execute(self, request):
        raise NotImplementedError


class ActionValidatorIdentityTests(unittest.TestCase):

    def setUp(self):
        registry = ActionRegistry()
        registry.register(DummyAction())
        self.validator = ActionValidator(registry)

    def test_rejects_non_canonical_alias(self):
        result = self.validator.validate(
            ActionRequest(name="create")
        )

        self.assertFalse(result.success)
        self.assertIn("Non-canonical action name", result.message)

    def test_rejects_action_name_with_whitespace(self):
        result = self.validator.validate(
            ActionRequest(name=" create_file ")
        )

        self.assertFalse(result.success)
        self.assertIn("Non-canonical action name", result.message)

    def test_rejects_unknown_canonical_action(self):
        result = self.validator.validate(
            ActionRequest(name="read_file")
        )

        self.assertFalse(result.success)
        self.assertIn("Action not found", result.message)

    def test_accepts_exact_registered_identity_before_parameter_validation(self):
        result = self.validator.validate(
            ActionRequest(name="create_file")
        )

        self.assertFalse(result.success)
        self.assertEqual(result.message, "Workspace validation is not configured")


if __name__ == "__main__":
    unittest.main()
