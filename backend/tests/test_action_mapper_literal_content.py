import unittest

from agent.semantic.action_mapper import ActionMapper
from agent.semantic.models import Operation, ProviderIntent


class ActionMapperLiteralContentTests(unittest.TestCase):

    def test_maps_exact_english_literal_content(self):
        prompt = (
            'create a file named acceptance_probe.txt '
            'containing exactly the text "MYAGENT_ACCEPTANCE_OK"'
        )
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={"raw": prompt},
                ),
            ],
            explanation=prompt,
        )

        actions = ActionMapper().map(intent)

        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(
            actions[0].parameters["path"],
            "acceptance_probe.txt",
        )
        self.assertEqual(
            actions[0].parameters["content"],
            "MYAGENT_ACCEPTANCE_OK",
        )


if __name__ == "__main__":
    unittest.main()
