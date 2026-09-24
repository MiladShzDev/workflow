import unittest

from agent.execution.coding_task_decomposer import CodingTaskDecomposer


class CodingTaskDecomposerTest(unittest.TestCase):
    def setUp(self):
        self.decomposer = CodingTaskDecomposer()

    def test_flutter_textfield_request_is_decomposed_before_provider_execution(self):
        plan = self.decomposer.decompose(
            "یک فایل dart با اسم test01 بساز و داخل آن یک widget textfield بذار"
        )

        self.assertIsNotNone(plan)
        self.assertEqual(plan.path, "test01.dart")
        self.assertEqual(plan.intent, "flutter_textfield_file")
        self.assertIn("Flutter TextField", plan.provider_prompt)
        self.assertIn("Return only the source code", plan.provider_prompt)
        self.assertIn("test01.dart", plan.provider_prompt)

    def test_explicit_literal_content_request_stays_on_local_semantic_path(self):
        plan = self.decomposer.decompose(
            "فایل test_engine.txt را بساز content: hello"
        )

        self.assertIsNone(plan)

    def test_natural_language_literal_content_request_stays_on_local_semantic_path(self):
        plan = self.decomposer.decompose(
            'task: create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"'
        )

        self.assertIsNone(plan)

    def test_provider_source_is_extracted_from_markdown_code_fence(self):
        source = self.decomposer.extract_source(
            "Here is the file:\n\n```dart\n"
            "import 'package:flutter/material.dart';\n\n"
            "class Test01 extends StatelessWidget {}\n"
            "```"
        )

        self.assertEqual(
            source,
            "import 'package:flutter/material.dart';\n\n"
            "class Test01 extends StatelessWidget {}",
        )

    def test_provider_webview_chrome_is_not_written_to_source(self):
        source = self.decomposer.extract_source(
            "Skip to content\n"
            "ChatGPT\n\n"
            "import 'package:flutter/material.dart';\n\n"
            "class Test01 extends StatelessWidget {\n"
            "  const Test01({super.key});\n\n"
            "  @override\n"
            "  Widget build(BuildContext context) {\n"
            "    return const TextField();\n"
            "  }\n"
            "}\n\n"
            "ChatGPT can make mistakes. Check important info.\n"
        )

        self.assertEqual(
            source,
            "import 'package:flutter/material.dart';\n\n"
            "class Test01 extends StatelessWidget {\n"
            "  const Test01({super.key});\n\n"
            "  @override\n"
            "  Widget build(BuildContext context) {\n"
            "    return const TextField();\n"
            "  }\n"
            "}",
        )

    def test_provider_refusal_is_not_treated_as_source(self):
        source = self.decomposer.extract_source(
            "I cannot create the file in your local computer."
        )

        self.assertIsNone(source)


if __name__ == "__main__":
    unittest.main()
