import unittest

from agent.semantic.models import (
    StructuredIntent,
    SemanticOperation,
)

from agent.semantic.action_mapper import ActionMapper


class SemanticPipelineTests(unittest.TestCase):


    def test_intent_to_action_request(self):

        intent = StructuredIntent(
            intent="create_file",
            requires_execution=True,
            operations=[
                SemanticOperation(
                    name="create_file",
                    parameters={
                        "path": "semantic_test.txt",
                        "content": "hello semantic",
                    },
                )
            ],
        )


        mapper = ActionMapper()

        actions = mapper.map(
            intent
        )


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
            "semantic_test.txt",
        )


if __name__ == "__main__":
    unittest.main()