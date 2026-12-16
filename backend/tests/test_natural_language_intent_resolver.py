from __future__ import annotations

import unittest

from agent.semantic.nlu import (
    IntentKind,
    NaturalLanguageIntentResolver,
    Phase25IntentKind,
)


class NaturalLanguageIntentResolverTests(unittest.IsolatedAsyncioTestCase):
    async def test_generic_request_is_not_sent_to_a_cloud_classifier(self):
        resolver = NaturalLanguageIntentResolver()

        result = await resolver.resolve_async(
            "What is the difference between HTTP and HTTPS?",
            "request-response-only",
        )

        self.assertEqual(result.phase25_kind, Phase25IntentKind.AMBIGUOUS)
        self.assertEqual(result.operations, ())
        self.assertEqual(result.goal, "What is the difference between HTTP and HTTPS?")

    async def test_explicit_literal_file_request_is_resolved_locally(self):
        result = await NaturalLanguageIntentResolver().resolve_async(
            'create a file named acceptance_probe.txt containing exactly "MYAGENT_ACCEPTANCE_OK"',
            "request-local-file",
        )

        self.assertEqual(result.kind, IntentKind.CREATE_FILE)
        self.assertEqual(result.parameters["path"], "acceptance_probe.txt")
        self.assertEqual(result.parameters["content"], "MYAGENT_ACCEPTANCE_OK")
        self.assertEqual(result.operations[0]["kind"], "create_file")

    async def test_empty_request_is_rejected(self):
        with self.assertRaises(ValueError):
            await NaturalLanguageIntentResolver().resolve_async("   ", "request-empty")

    def test_legacy_literal_parser_remains_local_and_bounded(self):
        result = NaturalLanguageIntentResolver().resolve(
            'create a file named acceptance_probe.txt containing "OK"'
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.kind, IntentKind.CREATE_FILE)

    def test_resolver_has_no_provider_interpreter_or_execution_authority(self):
        resolver = NaturalLanguageIntentResolver()
        self.assertFalse(hasattr(resolver, "workspace"))
        self.assertFalse(hasattr(resolver, "executor"))
        self.assertFalse(hasattr(resolver, "_interpreter"))


if __name__ == "__main__":
    unittest.main()
