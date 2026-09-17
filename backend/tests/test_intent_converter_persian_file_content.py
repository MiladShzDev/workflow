import unittest

from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter


class IntentConverterPersianFileContentTests(unittest.TestCase):

    def test_converts_real_product_file_prompt_with_content(self):
        prompt = (
            "یک فایل به نام MYAGENT_REAL_TEST.md در workspace فعلی ایجاد کن "
            "و داخل آن بنویس: MyAgent real product test passed."
        )

        intent = SemanticAnalyzer().analyze(prompt)
        structured = IntentConverter().convert(intent)

        self.assertEqual(structured.intent, "file_operation")
        self.assertTrue(structured.requires_execution)
        self.assertEqual(len(structured.operations), 1)
        self.assertEqual(structured.operations[0].name, "create_file")
        self.assertEqual(
            structured.operations[0].parameters["path"],
            "MYAGENT_REAL_TEST.md",
        )
        self.assertEqual(
            structured.operations[0].parameters["content"],
            "MyAgent real product test passed",
        )


if __name__ == "__main__":
    unittest.main()
