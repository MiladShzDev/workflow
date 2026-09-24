from __future__ import annotations

import unittest

from agent.semantic.nlu import IntentKind, NaturalLanguageIntentResolver


class _FakeLocalInterpreter:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def interpret(self, *, text: str):
        self.calls.append(text)
        return self.payload


class LocalLLMIntentResolutionTests(unittest.TestCase):
    def test_local_llm_is_primary_for_arbitrary_language_and_multiple_intents(self):
        fake = _FakeLocalInterpreter(
            {
                "language": "ja",
                "confidence": 0.97,
                "intents": [
                    {
                        "kind": "create_file",
                        "parameters": {
                            "path": "acceptance_probe.txt",
                            "content": "MYAGENT_ACCEPTANCE_OK",
                        },
                        "constraints": {"exact_content": True},
                        "depends_on": [],
                    },
                    {
                        "kind": "create_file",
                        "parameters": {
                            "path": "second.txt",
                            "content": "second",
                        },
                        "constraints": {},
                        "depends_on": [],
                    },
                ],
            }
        )
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        result = resolver.resolve("任意の自然な日本語の依頼")

        self.assertIsNotNone(result)
        self.assertEqual(result.language, "ja")
        self.assertEqual(result.confidence, 0.97)
        self.assertEqual(result.kind, IntentKind.CREATE_FILE)
        self.assertEqual(result.parameters["path"], "acceptance_probe.txt")
        self.assertEqual(result.parameters["content"], "MYAGENT_ACCEPTANCE_OK")
        self.assertEqual(len(result.operations), 2)
        self.assertEqual(fake.calls, ["任意の自然な日本語の依頼"])

    def test_invalid_local_llm_output_fails_closed_to_deterministic_resolver(self):
        fake = _FakeLocalInterpreter({"language": "en", "confidence": 0.99, "intents": "invalid"})
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        result = resolver.resolve(
            'create a file named acceptance_probe.txt containing exactly the text "OK"'
        )

        self.assertIsNotNone(result)
        self.assertEqual(result.kind, IntentKind.CREATE_FILE)
        self.assertEqual(result.parameters["path"], "acceptance_probe.txt")
        self.assertEqual(result.parameters["content"], "OK")

    def test_missing_required_slots_do_not_create_executable_intent(self):
        fake = _FakeLocalInterpreter(
            {
                "language": "en",
                "confidence": 0.95,
                "intents": [
                    {
                        "kind": "create_file",
                        "parameters": {"path": ""},
                        "constraints": {},
                        "depends_on": [],
                    }
                ],
            }
        )
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        self.assertIsNone(resolver.resolve("create something"))

    def test_resolver_has_no_execution_authority(self):
        resolver = NaturalLanguageIntentResolver(interpreter=_FakeLocalInterpreter({"intents": []}))
        self.assertFalse(hasattr(resolver, "workspace"))
        self.assertFalse(hasattr(resolver, "executor"))
        self.assertFalse(hasattr(resolver, "provider"))


if __name__ == "__main__":
    unittest.main()
