import unittest

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.actions.registry import ActionRegistry
from agent.response.pipeline import ResponsePipeline
from agent.response.models import ProviderAction


class ProviderResponseContractTests(unittest.TestCase):

    def setUp(self):
        self.pipeline = ResponsePipeline()

    def test_explicit_structured_action_is_canonicalized(self):
        result = self.pipeline.process(
            {
                "response": "فایل ایجاد شد.",
                "actions": [
                    {
                        "name": "write",
                        "parameters": {
                            "filename": "contract.txt",
                            "body": "hello",
                        },
                    }
                ],
            }
        )

        self.assertEqual(len(result["actions"]), 1)
        action = result["actions"][0]
        self.assertIsInstance(action, ActionRequest)
        self.assertEqual(action.name, "write_file")
        self.assertEqual(action.parameters["path"], "contract.txt")
        self.assertEqual(action.parameters["content"], "hello")

    def test_provider_action_alias_is_normalized_through_protocol(self):
        result = self.pipeline.process(
            {
                "response": "",
                "actions": [
                    ProviderAction(
                        name="create",
                        parameters={"file": "contract.py"},
                    )
                ],
            }
        )

        self.assertEqual(len(result["actions"]), 1)
        self.assertEqual(result["actions"][0].name, "create_file")
        self.assertEqual(result["actions"][0].parameters["path"], "contract.py")

    def test_command_text_is_converted_to_command_action(self):
        result = self.pipeline.process(
            {
                "response": "$ python -m unittest tests.test_provider_response_contract"
            }
        )

        self.assertEqual(len(result["actions"]), 1)
        action = result["actions"][0]
        self.assertEqual(action.name, "command")
        self.assertEqual(
            action.parameters["command"],
            "python -m unittest tests.test_provider_response_contract",
        )

    def test_explanation_only_response_requires_no_execution(self):
        result = self.pipeline.process(
            {"response": "این پاسخ فقط توضیح است و عملیاتی لازم نیست."}
        )

        self.assertEqual(result["actions"], [])
        self.assertFalse(result["intent"].requires_execution)
        self.assertEqual(result["intent"].intent, "explanation_only")

    def test_unknown_action_is_rejected_before_execution(self):
        result = self.pipeline.process(
            {
                "response": "",
                "actions": [
                    {
                        "name": "unknown_action",
                        "parameters": {},
                    }
                ],
            }
        )

        self.assertEqual(len(result["actions"]), 1)
        self.assertEqual(result["actions"][0].name, "unknown_action")

        executor = ActionExecutor(ActionRegistry())
        execution = executor.execute(result["actions"][0])

        self.assertFalse(execution.success)
        self.assertEqual(
            execution.message,
            "Action not found: unknown_action",
        )


if __name__ == "__main__":
    unittest.main()
