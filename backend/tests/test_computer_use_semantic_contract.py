import unittest

from agent.actions.models import ActionRequest
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter


class ComputerUseSemanticContractTests(unittest.TestCase):
    def setUp(self):
        self.analyzer = SemanticAnalyzer()
        self.converter = IntentConverter()
        self.mapper = ActionMapper()

    def test_analyzer_parses_structured_computer_use_action(self):
        intent = self.analyzer.analyze(
            '{"action":"computer_use","parameters":{'
            '"action":"launch_application",'
            '"parameters":{"application":"Calculator"}'
            '}}'
        )

        self.assertTrue(intent.requires_execution)
        self.assertEqual(intent.intent, "computer_use")
        self.assertEqual(len(intent.operations), 1)
        self.assertEqual(intent.operations[0].type, "computer_use")
        self.assertEqual(
            intent.operations[0].parameters["action"],
            "launch_application",
        )
        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "Calculator",
        )

    def test_analyzer_accepts_fenced_structured_action(self):
        intent = self.analyzer.analyze(
            "```json\n"
            '{"action":"computer","parameters":{'
            '"action":"read_screen","parameters":{}'
            '}}\n'
            "```"
        )

        self.assertEqual(intent.intent, "computer_use")
        self.assertEqual(
            intent.operations[0].parameters["action"],
            "read_screen",
        )

    def test_analyzer_parses_persian_natural_language_launch(self):
        intent = self.analyzer.analyze(
            "Calculator را باز کن"
        )

        self.assertTrue(intent.requires_execution)
        self.assertEqual(intent.intent, "computer_use")
        self.assertEqual(
            intent.operations[0].parameters["action"],
            "launch_application",
        )
        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "com.apple.calculator",
        )

    def test_analyzer_resolves_persian_calculator_to_canonical_bundle_id(self):
        intent = self.analyzer.analyze("ماشین حساب را باز کن")

        self.assertTrue(intent.requires_execution)
        self.assertEqual(intent.intent, "computer_use")
        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "com.apple.calculator",
        )

    def test_analyzer_preserves_unknown_application_names(self):
        intent = self.analyzer.analyze("open My Custom Tool")

        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "My Custom Tool",
        )

    def test_analyzer_parses_english_natural_language_launch(self):
        intent = self.analyzer.analyze(
            "open Calculator"
        )

        self.assertTrue(intent.requires_execution)
        self.assertEqual(intent.intent, "computer_use")
        self.assertEqual(
            intent.operations[0].parameters["action"],
            "launch_application",
        )
        self.assertEqual(
            intent.operations[0].parameters["parameters"]["application"],
            "com.apple.calculator",
        )

    def test_natural_language_file_request_is_not_promoted_to_computer_use(self):
        intent = self.analyzer.analyze(
            "open file report.txt"
        )

        self.assertFalse(intent.requires_execution)
        self.assertEqual(intent.intent, "explanation_only")
        self.assertEqual(intent.operations, [])

    def test_converter_and_mapper_preserve_computer_use_parameters(self):
        intent = self.analyzer.analyze(
            '{"action":"computer_use","parameters":{'
            '"action":"type_text",'
            '"parameters":{"text":"hello"},'
            '"timeout_seconds":15'
            '}}'
        )

        structured = self.converter.convert(intent)
        actions = self.mapper.map(structured)

        self.assertEqual(len(actions), 1)
        self.assertIsInstance(actions[0], ActionRequest)
        self.assertEqual(actions[0].name, "computer_use")
        self.assertEqual(actions[0].parameters["action"], "type_text")
        self.assertEqual(
            actions[0].parameters["parameters"]["text"],
            "hello",
        )
        self.assertEqual(actions[0].parameters["timeout_seconds"], 15)

    def test_non_computer_json_is_not_promoted_to_execution(self):
        intent = self.analyzer.analyze(
            '{"action":"write_file","parameters":{'
            '"path":"x.txt","content":"hello"'
            '}}'
        )

        self.assertFalse(intent.requires_execution)
        self.assertEqual(intent.intent, "explanation_only")
        self.assertEqual(intent.operations, [])


if __name__ == "__main__":
    unittest.main()
