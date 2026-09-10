import unittest

from agent.response.pipeline import ResponsePipeline


class ProviderActionExtractionTests(unittest.TestCase):

    def test_provider_text_to_action(self):

        pipeline = ResponsePipeline()

        response = {
            "response": """
            فایل provider_flow_test.txt را بساز.
            content: hello from provider
            """
        }

        result = pipeline.process(
            response
        )

        actions = result["actions"]

        self.assertEqual(
            len(actions),
            1,
        )

        self.assertEqual(
            actions[0].name,
            "create_file",
        )

        self.assertEqual(
            actions[0].parameters["path"],
            "provider_flow_test.txt",
        )


if __name__ == "__main__":
    unittest.main()
