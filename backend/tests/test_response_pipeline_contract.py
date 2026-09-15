import unittest
from unittest.mock import Mock

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.response.models import ProviderAction, StructuredProviderResponse
from agent.response.pipeline import ResponsePipeline


class ResponsePipelineContractTests(unittest.TestCase):

    def test_mapped_actions_are_not_normalized_twice(self):
        pipeline = ResponsePipeline()
        structured = StructuredProviderResponse(
            explanation="map this request",
        )
        mapped_action = ActionRequest(
            name="create_file",
            parameters={
                "path": "main.py",
                "content": "print(1)",
            },
        )
        intent = object()

        pipeline.parser.parse = Mock(return_value=structured)
        pipeline.extractor.extract = Mock(return_value=[])
        pipeline.semantic_analyzer.analyze = Mock(return_value=object())
        pipeline.intent_converter.convert = Mock(return_value=intent)
        pipeline.action_mapper.map = Mock(return_value=[mapped_action])

        original_normalize_many = ActionProtocol.normalize_many
        normalize_many_mock = Mock(wraps=original_normalize_many)
        ActionProtocol.normalize_many = normalize_many_mock
        try:
            result = pipeline.process("map this request")
        finally:
            ActionProtocol.normalize_many = original_normalize_many

        self.assertEqual(result["actions"], [mapped_action])
        self.assertEqual(normalize_many_mock.call_count, 0)

    def test_explicit_actions_still_cross_normalization_boundary(self):
        pipeline = ResponsePipeline()
        structured = StructuredProviderResponse(
            explanation="create a file",
            actions=[
                ProviderAction(
                    name=" create ",
                    parameters={
                        "filename": "main.py",
                        "text": "print(1)",
                    },
                )
            ],
        )

        pipeline.parser.parse = Mock(return_value=structured)
        pipeline.semantic_analyzer.analyze = Mock(return_value=object())
        pipeline.intent_converter.convert = Mock(return_value=object())

        result = pipeline.process("create a file")

        self.assertEqual(
            result["actions"],
            [
                ActionRequest(
                    name="create_file",
                    parameters={
                        "path": "main.py",
                        "content": "print(1)",
                    },
                )
            ],
        )


if __name__ == "__main__":
    unittest.main()
