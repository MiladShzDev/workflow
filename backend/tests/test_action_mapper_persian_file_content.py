import unittest

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.models import Operation, ProviderIntent


class PersianFileContentParsingTests(unittest.TestCase):

    def test_parses_content_after_inside_file_write_marker(self):
        intent = ProviderIntent(
            intent="file_operation",
            requires_execution=True,
            operations=[
                Operation(
                    type="file_operation",
                    parameters={
                        "raw": (
                            "یک فایل به نام MYAGENT_REAL_TEST.md ایجاد کن "
                            "و داخل آن بنویس: MyAgent real product test passed."
                        ),
                    },
                ),
            ],
        )

        actions = ActionMapper().map(intent)

        self.assertEqual(len(actions), 1)
        self.assertIsInstance(actions[0], ActionRequest)
        self.assertEqual(actions[0].name, "create_file")
        self.assertEqual(actions[0].parameters["path"], "MYAGENT_REAL_TEST.md")
        self.assertEqual(
            actions[0].parameters["content"],
            "MyAgent real product test passed",
        )


if __name__ == "__main__":
    unittest.main()
