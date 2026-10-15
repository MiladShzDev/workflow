from __future__ import annotations

import unittest

from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.nlu import NaturalLanguageIntentResolver


class _FakeInterpreter:
    async def interpret(self, *, text: str, request_id: str):
        return {
            "language": "ar",
            "confidence": 0.96,
            "goal": "CREATE_FILE",
            "entities": {"filename": "acceptance_probe.txt"},
            "requirements": ["exact_content"],
            "constraints": {"exact": True},
            "operations": [
                {
                    "kind": "create_file",
                    "parameters": {
                        "path": "acceptance_probe.txt",
                        "content": "MYAGENT_ACCEPTANCE_OK",
                    },
                    "constraints": {"exact_content": True},
                    "depends_on": [],
                }
            ],
        }


class SemanticNLUIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_provider_language_is_normalized_into_action_contract(self):
        resolver = NaturalLanguageIntentResolver(interpreter=_FakeInterpreter())
        analyzer = SemanticAnalyzer(resolver=resolver)

        semantic = await analyzer.analyze_async(
            "طلب طبيعي بأي صياغة",
            "request-1",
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
        self.assertEqual(semantic.metadata["intent_resolution"], "provider_nlu")
        self.assertEqual(semantic.metadata["language"], "ar")

    async def test_provider_response_envelope_is_unwrapped(self):
        class EnvelopeInterpreter:
            async def interpret(self, *, text: str, request_id: str):
                return {
                    "success": True,
                    "provider": "openai",
                    "request_id": request_id,
                    "response": (
                        '{"language":"en","confidence":0.99,'
                        '"goal":"CREATE_FILE","entities":{},'
                        '"requirements":["exact_content"],"constraints":{},'
                        '"operations":[{"kind":"create_file",'
                        '"parameters":{"path":"acceptance_probe.txt",'
                        '"content":"MYAGENT_ACCEPTANCE_OK"},'
                        '"constraints":{},"depends_on":[]}]}' 
                    ),
                }

        resolver = NaturalLanguageIntentResolver(interpreter=EnvelopeInterpreter())
        semantic = await SemanticAnalyzer(resolver=resolver).analyze_async(
            "create the acceptance probe file",
            "request-envelope",
        )

        self.assertEqual(semantic.intent, "file_operation")
        self.assertTrue(semantic.requires_execution)
        self.assertEqual(semantic.metadata["intent_resolution"], "provider_nlu")
        self.assertEqual(semantic.operations[0].type, "file_operation")
        self.assertEqual(semantic.operations[0].parameters["path"], "acceptance_probe.txt")
        self.assertEqual(semantic.operations[0].parameters["content"], "MYAGENT_ACCEPTANCE_OK")

    async def test_multiple_semantic_operations_are_preserved(self):
        class MultiInterpreter:
            async def interpret(self, *, text: str, request_id: str):
                return {
                    "language": "fr",
                    "confidence": 0.94,
                    "goal": "CREATE_APPLICATION",
                    "entities": {},
                    "requirements": ["implement", "test"],
                    "constraints": {},
                    "operations": [
                        {"kind": "implement", "parameters": {}, "constraints": {}, "depends_on": []},
                        {"kind": "write_tests", "parameters": {}, "constraints": {}, "depends_on": ["implement"]},
                    ],
                }

        semantic = await SemanticAnalyzer(
            resolver=NaturalLanguageIntentResolver(interpreter=MultiInterpreter())
        ).analyze_async("demande multi-intent", "request-2")

        self.assertEqual([item.type for item in semantic.operations], ["implement", "write_tests"])
        self.assertEqual(semantic.metadata["goal"], "CREATE_APPLICATION")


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
