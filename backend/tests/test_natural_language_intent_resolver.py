from __future__ import annotations

import unittest
from unittest.mock import patch

from agent.semantic import nlu

from agent.semantic.nlu import (
    IntentKind,
    NaturalLanguageIntentResolver,
    ProviderRequiredError,
)


class _FakeInterpreter:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error
        self.calls = []

    async def interpret(self, *, text: str, request_id: str):
        self.calls.append((text, request_id))
        if self.error is not None:
            raise self.error
        return self.payload


class NaturalLanguageIntentResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_arbitrary_language_and_multi_intent_share_canonical_graph(self):
        fake = _FakeInterpreter(
            {
                "language": "ja",
                "confidence": 0.97,
                "goal": "CREATE_APPLICATION",
                "entities": {"framework": "flutter"},
                "requirements": ["add_task", "delete_task"],
                "constraints": {"simple_ui": True},
                "operations": [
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
                        "kind": "write_tests",
                        "parameters": {"scope": "acceptance"},
                        "constraints": {},
                        "depends_on": ["create_file"],
                    },
                ],
            }
        )
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        result = await resolver.resolve_async(
            "任意の自然な日本語の依頼",
            "request-1",
        )

        self.assertEqual(result.language, "ja")
        self.assertEqual(result.confidence, 0.97)
        self.assertEqual(result.kind, IntentKind.CREATE_FILE)
        self.assertEqual(result.parameters["path"], "acceptance_probe.txt")
        self.assertEqual(result.parameters["content"], "MYAGENT_ACCEPTANCE_OK")
        self.assertEqual(len(result.operations), 2)
        self.assertEqual(result.goal, "CREATE_APPLICATION")
        self.assertEqual(result.entities, {"framework": "flutter"})
        self.assertEqual(fake.calls, [("任意の自然な日本語の依頼", "request-1")])


    async def test_connected_provider_is_selected_without_noncanonical_available_flag(self):
        class _Provider:
            name = "openai"

            def status(self):
                return {"provider": "openai", "connected": True, "login_time": "now"}

            def capabilities(self):
                return ["coding"]

            async def send(self, message, request_id, *, interaction_kind=None):
                return {
                    "language": "en",
                    "confidence": 1.0,
                    "goal": "CREATE_FILE",
                    "entities": {},
                    "requirements": [],
                    "constraints": {},
                    "operations": [
                        {
                            "kind": "create_file",
                            "parameters": {
                                "path": "acceptance_probe.txt",
                                "content": "MYAGENT_ACCEPTANCE_OK",
                            },
                            "constraints": {},
                            "depends_on": [],
                        }
                    ],
                }

        with patch.object(nlu, "get_all_providers", return_value=[_Provider()]):
            result = await NaturalLanguageIntentResolver().resolve_async(
                "create the acceptance probe",
                "request-provider-selection",
            )

        self.assertEqual(result.kind, IntentKind.CREATE_FILE)
        self.assertEqual(result.parameters["path"], "acceptance_probe.txt")

    async def test_invalid_provider_output_fails_closed(self):
        fake = _FakeInterpreter({"language": "en", "confidence": 0.99, "operations": "invalid"})
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        with self.assertRaises(ValueError):
            await resolver.resolve_async("create something", "request-2")

    async def test_missing_provider_is_explicit_configuration_failure(self):
        fake = _FakeInterpreter(error=ProviderRequiredError("provider required"))
        resolver = NaturalLanguageIntentResolver(interpreter=fake)

        with self.assertRaises(ProviderRequiredError):
            await resolver.resolve_async("create something", "request-3")

    def test_legacy_literal_parser_is_not_the_production_nlu_path(self):
        result = NaturalLanguageIntentResolver().resolve(
            'create a file named acceptance_probe.txt containing "OK"'
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.kind, IntentKind.CREATE_FILE)

    def test_resolver_has_no_execution_authority(self):
        resolver = NaturalLanguageIntentResolver(interpreter=_FakeInterpreter({}))
        self.assertFalse(hasattr(resolver, "workspace"))
        self.assertFalse(hasattr(resolver, "executor"))


if __name__ == "__main__":
    unittest.main()
