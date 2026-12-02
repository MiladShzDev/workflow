import unittest

from agent.computer_use.workspace_tool_handlers import (
    WorkspaceToolError,
    WorkspaceToolHandlers,
)


class WorkspaceToolPathContractTests(unittest.TestCase):
    def test_canonical_relative_paths_are_accepted(self):
        self.assertEqual(
            WorkspaceToolHandlers._relative_parts(".", allow_root=True),
            (),
        )
        self.assertEqual(
            WorkspaceToolHandlers._relative_parts("src/agent.py", allow_root=False),
            ("src", "agent.py"),
        )

    def test_traversal_absolute_and_alternate_separator_paths_are_rejected(self):
        for value in ("../outside", "src/../outside", "/etc/passwd", "src\\secret"):
            with self.subTest(path=value), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._relative_parts(value, allow_root=False)

    def test_noncanonical_and_control_character_paths_are_rejected(self):
        for value in ("src//agent.py", "src/./agent.py", "src/agent.py\n"):
            with self.subTest(path=value), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._relative_parts(value, allow_root=False)

    def test_file_tool_cannot_target_workspace_root(self):
        with self.assertRaises(WorkspaceToolError):
            WorkspaceToolHandlers._relative_parts(".", allow_root=False)


if __name__ == "__main__":
    unittest.main()
