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



    def test_markdown_artifact_uses_document_prompt_not_source_code_prompt(self):
        task = (
            "فقط فایل workspace_e2e_test.md را در workspace فعلی ایجاد کن. "
            "داخل آن یک عنوان و سه bullet قرار بده. هیچ پروژه‌ای ایجاد نکن "
            "و هیچ فایل دیگری را تغییر نده."
        )

        plan = self.decomposer.decompose(task)

        self.assertIsNotNone(plan)
        self.assertEqual(plan.path, "workspace_e2e_test.md")
        self.assertEqual(plan.intent, "markdown_file_generation")
        self.assertIn("actual, complete Markdown document", plan.provider_prompt)
        self.assertIn("Do not describe Markdown formatting", plan.provider_prompt)
        self.assertNotIn("source code", plan.provider_prompt.lower())

    def test_markdown_artifact_extracts_heading_and_requested_bullet_count(self):
        task = (
            "Create workspace_e2e_test.md with one title and three bullet points."
        )
        response = (
            "# Workspace E2E Test\n\n"
            "- First item\n"
            "- Second item\n"
            "- Third item"
        )

        source = self.decomposer.extract_source(
            response,
            path="workspace_e2e_test.md",
            task=task,
        )

        self.assertEqual(source, response)

    def test_markdown_extraction_strips_provider_chrome_before_document(self):
        task = "Create workspace_e2e_test.md with one title and three bullet points."
        response = (
            "Skip to content\nChatGPT\nHere is the file:\n\n"
            "# Workspace E2E Test\n\n"
            "- First item\n- Second item\n- Third item"
        )

        source = self.decomposer.extract_source(
            response,
            path="workspace_e2e_test.md",
            task=task,
        )

        self.assertEqual(
            source,
            "# Workspace E2E Test\n\n"
            "- First item\n- Second item\n- Third item"
        )

    def test_markdown_extraction_rejects_provider_description_instead_of_document(self):
        task = (
            "فقط فایل workspace_e2e_test.md را ایجاد کن؛ "
            "داخل آن یک عنوان و سه bullet قرار بده."
        )
        response = (
            "Markdown heading and bullet formatting.\n"
            "- Confirm no other files are modified."
        )

        source = self.decomposer.extract_source(
            response,
            path="workspace_e2e_test.md",
            task=task,
        )

        self.assertIsNone(source)

    def test_plain_text_artifact_accepts_text_content_and_rejects_refusal(self):
        content = self.decomposer.extract_source(
            "A short note for the workspace.",
            path="note.txt",
            task="Create note.txt with a short note.",
        )
        refusal = self.decomposer.extract_source(
            "I cannot create the file in your local computer.",
            path="note.txt",
            task="Create note.txt with a short note.",
        )

        self.assertEqual(content, "A short note for the workspace.")
        self.assertIsNone(refusal)

    def test_markdown_artifact_preserves_fenced_code_examples(self):
        task = "Create README.md with a heading and a Python code example."
        response = (
            "# Example\n\n"
            + "```" + "python\n"
            "print('hello')\n"
            + "```"
        )

        source = self.decomposer.extract_source(
            response,
            path="README.md",
            task=task,
        )

        self.assertEqual(source, response)

    def test_plain_text_artifact_preserves_fenced_literal_content(self):
        response = "Example follows:\n\n" + "```" + "\nkeep this literal\n" + "```"
        content = self.decomposer.extract_source(
            response,
            path="note.txt",
            task="Create note.txt with the supplied example.",
        )

        self.assertEqual(content, response)

if __name__ == "__main__":
    unittest.main()
