import unittest

from agent.response.parser import ResponseParser
from agent.response.models import StructuredProviderResponse
from agent.response.pipeline import ResponsePipeline


class ResponseParserTests(unittest.TestCase):

    def test_parse_text_response(self):
        parser = ResponseParser()

        result = parser.parse(
            {
                "result": "hello world"
            }
        )

        self.assertIsInstance(
            result,
            StructuredProviderResponse,
        )

        self.assertEqual(
            result.explanation,
            "hello world",
        )


    def test_extract_code_block(self):
        parser = ResponseParser()

        result = parser.parse(
            {
                "result": """```python
print("hello")
```"""
            }
        )

        self.assertEqual(
            len(result.code_blocks),
            1,
        )


    def test_extract_command(self):
        parser = ResponseParser()

        result = parser.parse(
            {
                "result": """
run command:

$ ls -la
"""
            }
        )

        self.assertEqual(
            result.commands,
            ["ls -la"],
        )


    def test_extract_repaired_json_action(self):
        parser = ResponseParser()

        result = parser.parse(
            {
                "result": """```json
{
  "action": "create_file",
  "path": "repaired.py",
  "content": "print("hello")",
}
```"""
            }
        )

        self.assertEqual(
            len(result.actions),
            1,
        )

        self.assertEqual(
            result.actions[0].name,
            "create_file",
        )

        self.assertEqual(
            result.actions[0].parameters["path"],
            "repaired.py",
        )

        self.assertEqual(
            result.actions[0].parameters["content"],
            'print("hello")',
        )


class ResponsePipelineTests(unittest.TestCase):

    def test_pipeline_returns_structure(self):
        pipeline = ResponsePipeline()

        result = pipeline.process(
            {
                "result": "create file example"
            }
        )

        self.assertIn(
            "response",
            result,
        )

        self.assertIn(
            "actions",
            result,
        )

        self.assertIn(
            "intent",
            result,
        )


if __name__ == "__main__":
    unittest.main()
