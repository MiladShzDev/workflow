import unittest

from agent.semantic.models import (
    StructuredIntent,
    SemanticOperation,
    ProviderIntent,
    Operation,
)
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.intent_converter import IntentConverter
from agent.response.pipeline import ResponsePipeline


class SemanticPipelineTests(unittest.TestCase):

    def test_intent_to_action_request(self):
        intent = StructuredIntent(
            intent="create_file",
            requires_execution=True,
            operations=[
                SemanticOperation(
                    name="create_file",
                    parameters={
                        "path": "semantic_test.txt",
                        "content": "hello semantic",
                    },
                )
            ],
        )

        mapper = ActionMapper()
        actions = mapper.map(intent)

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters["path"],
            "semantic_test.txt",
        )

    def test_provider_intent_preserves_requested_file_content(self):
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "raw": (
                            "یک فایل به نام e2e_provider_test.txt "
                            "بساز و داخل آن PROVIDER_E2E_OK بنویس"
                        ),
                    },
                )
            ],
        )

        actions = ActionMapper().map(intent)

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters["path"],
            "e2e_provider_test.txt",
        )
        self.assertEqual(
            actions[0].parameters["content"],
            "PROVIDER_E2E_OK",
        )

    def test_provider_intent_preserves_content_after_content_marker(self):
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "raw": (
                            "فایل result.txt را بساز. "
                            "محتوا: PROVIDER_E2E_OK"
                        ),
                    },
                )
            ],
        )

        actions = ActionMapper().map(intent)

        self.assertEqual(
            actions[0].parameters["content"],
            "PROVIDER_E2E_OK",
        )

    def test_intent_converter_preserves_requested_file_content(self):
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "raw": (
                            "یک فایل به نام e2e_provider_test.txt "
                            "بساز و داخل آن PROVIDER_E2E_OK بنویس"
                        ),
                    },
                )
            ],
            explanation=(
                "یک فایل به نام e2e_provider_test.txt "
                "بساز و داخل آن PROVIDER_E2E_OK بنویس"
            ),
        )

        structured = IntentConverter().convert(intent)

        self.assertEqual(len(structured.operations), 1)
        self.assertEqual(
            structured.operations[0].parameters["path"],
            "e2e_provider_test.txt",
        )
        self.assertEqual(
            structured.operations[0].parameters["content"],
            "PROVIDER_E2E_OK",
        )

    def test_response_pipeline_preserves_provider_file_content(self):
        raw_response = (
            "You said: یک فایل به نام e2e_provider_test.txt "
            "بساز و داخل آن PROVIDER_E2E_OK بنویس\n"
            "Claude: فایل e2e_provider_test.txt با محتوای "
            "PROVIDER_E2E_OK ساخته شد."
        )

        result = ResponsePipeline().process(raw_response)
        actions = result["actions"]

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters["path"],
            "e2e_provider_test.txt",
        )
        self.assertEqual(
            actions[0].parameters["content"],
            "PROVIDER_E2E_OK",
        )


if __name__ == "__main__":
    unittest.main()
