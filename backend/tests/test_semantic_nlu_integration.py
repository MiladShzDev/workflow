from __future__ import annotations

import unittest

from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter
from agent.semantic.action_mapper import ActionMapper


class SemanticNLUIntegrationTests(unittest.TestCase):
    def test_multilingual_literal_file_requests_reach_same_action_contract(self) -> None:
        analyzer = SemanticAnalyzer()
        converter = IntentConverter()
        mapper = ActionMapper()

        requests = (
            'create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"',
            'فایلی به نام acceptance_probe.txt بساز که دقیقاً شامل متن "MYAGENT_ACCEPTANCE_OK" باشد',
            'Erstelle eine Datei namens acceptance_probe.txt, die genau den Text "MYAGENT_ACCEPTANCE_OK" enthält',
        )

        actions = []
        for request in requests:
            semantic = analyzer.analyze(request)
            structured = converter.convert(semantic)
            mapped = mapper.map(structured)
            self.assertEqual(semantic.intent, "create_file")
            self.assertTrue(semantic.requires_execution)
            self.assertEqual(len(mapped), 1)
            actions.append(mapped[0])

        for action in actions:
            self.assertEqual(action.name, "create_file")
            self.assertEqual(
                action.parameters,
                {
                    "path": "acceptance_probe.txt",
                    "content": "MYAGENT_ACCEPTANCE_OK",
                },
            )

    def test_high_level_project_request_is_not_mapped_to_file_action(self) -> None:
        semantic = SemanticAnalyzer().analyze(
            "create a Flutter calendar project"
        )
        structured = IntentConverter().convert(semantic)
        mapped = ActionMapper().map(structured)

        self.assertNotEqual(semantic.intent, "file_operation")
        self.assertEqual(mapped, [])


if __name__ == "__main__":
    unittest.main()
