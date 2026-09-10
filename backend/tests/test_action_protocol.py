import unittest

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.response.models import ProviderAction


class ActionProtocolTests(unittest.TestCase):

    def test_normalizes_action_request(self):
        result = ActionProtocol.normalize(
            ActionRequest(
                name=" create_file ",
                parameters={
                    "path": "test.py",
                },
            )
        )

        self.assertIsInstance(
            result,
            ActionRequest,
        )

        self.assertEqual(
            result.name,
            "create_file",
        )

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

        self.assertEqual(
            result.name,
            "write_file",
        )

        self.assertEqual(
            result.parameters["path"],
            "test.py",
        )

        self.assertEqual(
            result.parameters["content"],
            "hello",
        )

    def test_normalizes_dict_action(self):
        result = ActionProtocol.normalize(
            {
                "action": "create",
                "filename": "test.py",
                "content": "hello",
            }
        )

        self.assertEqual(
            result.name,
            "create_file",
        )

        self.assertEqual(
            result.parameters["path"],
            "test.py",
        )

    def test_deduplicates_actions(self):
        actions = ActionProtocol.normalize_many(
            [
                {
                    "action": "create",
                    "path": "test.py",
                },
                {
                    "action": "create_file",
                    "path": "test.py",
                },
            ]
        )

        self.assertEqual(
            len(actions),
            1,
        )

    def test_strict_normalization_rejects_malformed_action(self):
        with self.assertRaisesRegex(
            ValueError,
            "Invalid action at index 1",
        ):
            ActionProtocol.normalize_many_strict(
                [
                    {
                        "action": "create_file",
                        "path": "safe.py",
                    },
                    {
                        "parameters": {
                            "path": "unsafe.py",
                        },
                    },
                ]
            )

    def test_strict_normalization_rejects_non_list(self):
        with self.assertRaisesRegex(
            ValueError,
            "Actions must be a list",
        ):
            ActionProtocol.normalize_many_strict(
                {"action": "create_file"}
            )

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
            {
                "path": "test.py",
                "content": "hello",
            },
        )


if __name__ == "__main__":
    unittest.main()
