import unittest

from agent.actions.models import Action, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry


class _TestAction(Action):
    name = "test_action"

    def execute(self, request: ActionRequest) -> ActionResult:
        return ActionResult(
            success=True,
            message="ok",
        )


class ActionRegistrySecurityTests(unittest.TestCase):

    def test_register_rejects_non_action(self):
        registry = ActionRegistry()

        with self.assertRaises(TypeError):
            registry.register(object())

    def test_register_rejects_missing_name(self):
        class MissingNameAction(Action):
            name = ""

        registry = ActionRegistry()

        with self.assertRaisesRegex(ValueError, "Action name is required"):
            registry.register(MissingNameAction())

    def test_register_rejects_surrounding_whitespace(self):
        class WhitespaceAction(Action):
            name = " test_action "

        registry = ActionRegistry()

        with self.assertRaisesRegex(
            ValueError,
            "surrounding whitespace",
        ):
            registry.register(WhitespaceAction())

    def test_get_rejects_non_canonical_lookup_name(self):
        registry = ActionRegistry()
        action = _TestAction()
        registry.register(action)

        self.assertIs(registry.get("test_action"), action)
        self.assertIsNone(registry.get(" test_action"))
        self.assertIsNone(registry.get(""))
        self.assertIsNone(registry.get(None))


if __name__ == "__main__":
    unittest.main()
