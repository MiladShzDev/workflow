from __future__ import annotations

import unittest

from agent.semantic.nlu import (
    IntentKind,
    NaturalLanguageIntentResolver,
)


class NaturalLanguageIntentResolverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.resolver = NaturalLanguageIntentResolver()

    def test_semantically_equivalent_literal_file_requests_share_canonical_intent(self) -> None:
        requests = (
            'create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"',
            'فایلی به نام acceptance_probe.txt بساز که دقیقاً شامل متن "MYAGENT_ACCEPTANCE_OK" باشد',
            'Erstelle eine Datei namens acceptance_probe.txt, die genau den Text "MYAGENT_ACCEPTANCE_OK" enthält',
        )

        resolved = [self.resolver.resolve(request) for request in requests]

        self.assertTrue(all(item is not None for item in resolved))
        self.assertEqual(
            [item.kind for item in resolved if item is not None],
            [IntentKind.CREATE_FILE] * 3,
        )
        self.assertEqual(
            [item.parameters for item in resolved if item is not None],
            [
                {"path": "acceptance_probe.txt", "content": "MYAGENT_ACCEPTANCE_OK"},
            ] * 3,
        )
        self.assertEqual(
            [item.language for item in resolved if item is not None],
            ["en", "fa", "de"],
        )

    def test_project_language_is_not_downgraded_to_literal_file_operation(self) -> None:
        result = self.resolver.resolve("create a Flutter calendar project")

        self.assertIsNotNone(result)
        self.assertEqual(result.kind, IntentKind.CREATE_PROJECT)

    def test_ambiguous_text_fails_closed(self) -> None:
        self.assertIsNone(self.resolver.resolve("make something useful"))

    def test_provider_output_is_not_part_of_the_resolver_contract(self) -> None:
        self.assertFalse(hasattr(self.resolver, "provider"))
        self.assertFalse(hasattr(self.resolver, "workspace"))
        self.assertFalse(hasattr(self.resolver, "executor"))


if __name__ == "__main__":
    unittest.main()
