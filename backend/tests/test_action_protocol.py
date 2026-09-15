import unittest

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.response.models import ProviderAction


class ActionProtocolTests(unittest.TestCase):

    def test_normalizes_action_request(self):
        result = ActionProtocol.normalize(
            ActionRequest(
                name=" create_file ",
                parameters={"path": "test.py"},
            )
        )
        self.assertIsInstance(result, ActionRequest)
        self.assertEqual(result.name, "create_file")

    def test_normalizes_provider_action(self):
        result = ActionProtocol.normalize(
            ProviderAction(
                name="write",
                parameters={
                    "filename": "test.py",
                    "body": "hello",
                },
            )
        )
        self.assertEqual(result.name, "write_file")
        self.assertEqual(result.parameters["path"], "test.py")
        self.assertEqual(result.parameters["content"], "hello")

    def test_normalizes_dict_action(self):
        result = ActionProtocol.normalize(
            {
                "action": "create",
                "filename": "test.py",
                "content": "hello",
            }
        )
        self.assertEqual(result.name, "create_file")
        self.assertEqual(result.parameters["path"], "test.py")

    def test_deduplicates_actions(self):
        actions = ActionProtocol.normalize_many(
            [
                {"action": "create", "path": "test.py"},
                {"action": "create_file", "path": "test.py"},
            ]
        )
        self.assertEqual(len(actions), 1)

    def test_normalize_many_preserves_first_occurrence_order(self):
        actions = ActionProtocol.normalize_many(
            [
                {"action": "write", "path": "one.py"},
                {"action": "create", "path": "two.py"},
                {"action": "write_file", "path": "one.py"},
                {"action": "read", "path": "three.py"},
            ]
        )

        self.assertEqual(
            [(action.name, action.parameters["path"]) for action in actions],
            [
                ("write_file", "one.py"),
                ("create_file", "two.py"),
                ("read_file", "three.py"),
            ],
        )

    def test_normalize_many_ignores_invalid_entries_without_affecting_order(self):
        actions = ActionProtocol.normalize_many(
            [
                {"action": "read", "path": "one.py"},
                {"parameters": {"path": "invalid.py"}},
                None,
                {"action": "write", "path": "two.py"},
            ]
        )

        self.assertEqual(
            [(action.name, action.parameters["path"]) for action in actions],
            [
                ("read_file", "one.py"),
                ("write_file", "two.py"),
            ],
        )

    def test_strict_normalization_rejects_malformed_action(self):
        with self.assertRaisesRegex(ValueError, "Invalid action at index 1"):
            ActionProtocol.normalize_many_strict(
                [
                    {"action": "create_file", "path": "safe.py"},
                    {"parameters": {"path": "unsafe.py"}},
                ]
            )

    def test_strict_normalization_rejects_non_list(self):
        with self.assertRaisesRegex(ValueError, "Actions must be a list"):
            ActionProtocol.normalize_many_strict({"action": "create_file"})

    def test_strict_normalization_preserves_valid_actions(self):
        actions = ActionProtocol.normalize_many_strict(
            [
                ProviderAction(
                    name="write",
                    parameters={
                        "filename": "test.py",
                        "body": "hello",
                    },
                )
            ]
        )
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "write_file")
        self.assertEqual(
            actions[0].parameters,
            {"path": "test.py", "content": "hello"},
        )

    def test_strict_normalization_rejects_duplicate_actions(self):
        with self.assertRaisesRegex(
            ValueError,
            "Duplicate action at index 1",
        ):
            ActionProtocol.normalize_many_strict(
                [
                    {"action": "create", "path": "test.py"},
                    {"action": "create_file", "path": "test.py"},
                ]
            )

    def test_strict_normalization_does_not_deduplicate_distinct_actions(self):
        actions = ActionProtocol.normalize_many_strict(
            [
                {"action": "create_file", "path": "one.py"},
                {"action": "create_file", "path": "two.py"},
            ]
        )
        self.assertEqual(len(actions), 2)

    def test_strict_normalization_rejects_unexpected_parameters(self):
        with self.assertRaisesRegex(
            ValueError,
            "Unexpected parameters at index 0: force",
        ):
            ActionProtocol.normalize_many_strict(
                [
                    {
                        "action": "delete_file",
                        "path": "safe.py",
                        "force": True,
                    }
                ]
            )

    def test_strict_normalization_rejects_unknown_action(self):
        with self.assertRaisesRegex(
            ValueError,
            "Unknown action at index 0: unknown_action",
        ):
            ActionProtocol.normalize_many_strict(
                [{"action": "unknown_action", "path": "safe.py"}]
            )


if __name__ == "__main__":
    unittest.main()
