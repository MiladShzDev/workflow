from __future__ import annotations

import unittest

from agent.semantic.action_mapper import ActionMapper
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter


class SemanticNLUIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_literal_file_operation_is_resolved_locally_into_action_contract(self):
        semantic = await SemanticAnalyzer().analyze_async(
            'create a file named acceptance_probe.txt containing exactly "MYAGENT_ACCEPTANCE_OK"',
            "request-local-nlu",
        )
        structured = IntentConverter().convert(semantic)
        mapped = ActionMapper().map(structured)

        self.assertEqual(semantic.intent, "file_operation")
        self.assertTrue(semantic.requires_execution)
        self.assertEqual(len(mapped), 1)
        self.assertEqual(mapped[0].name, "create_file")
        self.assertEqual(
            mapped[0].parameters,
            {
                "path": "acceptance_probe.txt",
                "content": "MYAGENT_ACCEPTANCE_OK",
            },
        )
        self.assertEqual(semantic.metadata["intent_resolution"], "local_literal")

    async def test_generic_question_is_response_only_without_semantic_provider_call(self):
        semantic = await SemanticAnalyzer().analyze_async(
            "What is the difference between HTTP and HTTPS?",
            "request-direct-answer",
        )

        self.assertEqual(semantic.intent, "explanation_only")
        self.assertFalse(semantic.requires_execution)
        self.assertEqual(semantic.operations, [])

    async def test_generic_multigoal_request_is_not_converted_to_provider_operations(self):
        semantic = await SemanticAnalyzer().analyze_async(
            "Build a small application, write tests and run them",
            "request-no-classification",
        )

        self.assertEqual(semantic.intent, "explanation_only")
        self.assertFalse(semantic.requires_execution)
        self.assertEqual(semantic.operations, [])

    def test_explicit_multi_file_parameters_are_not_overridden_by_version_number(self):
        from agent.semantic.models import Operation, ProviderIntent

        semantic = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            explanation=(
                "Create the Batch 25.7 acceptance artifacts: "
                "README.md and acceptance.txt."
            ),
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "_canonical_action": "create_file",
                        "path": "README.md",
                        "content": "Batch 25.7 acceptance artifact.",
                    },
                ),
                Operation(
                    type="file_operation",
                    parameters={
                        "_canonical_action": "create_file",
                        "path": "acceptance.txt",
                        "content": "PROJECT_E2E_OK",
                    },
                ),
            ],
        )

        structured = IntentConverter().convert(semantic)
        actions = ActionMapper().map(structured)

        self.assertEqual(
            [(action.parameters["path"], action.parameters["content"]) for action in actions],
            [
                ("README.md", "Batch 25.7 acceptance artifact."),
                ("acceptance.txt", "PROJECT_E2E_OK"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
