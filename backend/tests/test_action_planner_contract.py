import unittest

from agent.actions.models import ActionRequest
from agent.planner.planner import ActionPlanner


class ActionPlannerContractTests(unittest.TestCase):

    def setUp(self):
        self.planner = ActionPlanner()

    def test_plan_strict_rejects_non_list(self):
        with self.assertRaisesRegex(ValueError, "Actions must be a list"):
            self.planner.plan_strict({})

    def test_plan_strict_rejects_malformed_action(self):
        with self.assertRaisesRegex(ValueError, "Invalid action at index 1"):
            self.planner.plan_strict([
                ActionRequest(name="read_file", parameters={"path": "."}),
                object(),
            ])

    def test_plan_strict_rejects_invalid_name_and_parameters(self):
        with self.assertRaisesRegex(ValueError, "Invalid action name at index 0"):
            self.planner.plan_strict([
                ActionRequest(name="", parameters={}),
            ])

        with self.assertRaisesRegex(ValueError, "Invalid action parameters at index 0"):
            request = ActionRequest(name="read_file", parameters={})
            request.parameters = None
            self.planner.plan_strict([request])

    def test_plan_strict_preserves_valid_actions_and_priority(self):
        actions = [
            ActionRequest(name="read_file", parameters={"path": "a"}),
            ActionRequest(name="write_file", parameters={"path": "b", "content": "x"}),
            ActionRequest(name="create_file", parameters={"path": "c", "content": "x"}),
        ]

        planned = self.planner.plan_strict(actions)

        self.assertEqual(
            [action.name for action in planned],
            ["create_file", "write_file", "read_file"],
        )


if __name__ == "__main__":
    unittest.main()
