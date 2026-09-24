import unittest

from agent.semantic.intent_converter import IntentConverter
from agent.semantic.models import Operation, ProviderIntent


class IntentConverterLiteralContentTests(unittest.TestCase):

    def test_parses_exact_english_literal_content(self):
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "raw": (
                            'task: create a file named acceptance_probe.txt '
                            'containing exactly the text "MYAGENT_ACCEPTANCE_OK"'
                        ),
                    },
                ),
            ],
            explanation=(
                'task: create a file named acceptance_probe.txt '
                'containing exactly the text "MYAGENT_ACCEPTANCE_OK"'
            ),
        )

        structured = IntentConverter().convert(intent)

        self.assertEqual(len(structured.operations), 1)
        self.assertEqual(structured.operations[0].name, "create_file")
        self.assertEqual(
            structured.operations[0].parameters["path"],
            "acceptance_probe.txt",
        )
        self.assertEqual(
            structured.operations[0].parameters["content"],
            "MYAGENT_ACCEPTANCE_OK",
        )


if __name__ == "__main__":
    unittest.main()
