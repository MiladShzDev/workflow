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



class WorkspaceTestToolContractTests(unittest.TestCase):
    def test_only_canonical_python_test_files_are_accepted(self):
        self.assertEqual(
            WorkspaceToolHandlers._test_target_parts("tests/test_workspace.py"),
            ("tests", "test_workspace.py"),
        )
        for target in (
            "../test_escape.py",
            "/tmp/test_escape.py",
            "tests/conftest.py",
            "tests/not_a_test.py",
            "tests\\\\test_escape.py",
        ):
            with self.subTest(target=target), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._test_target_parts(target)

    def test_test_command_is_backend_owned_and_contains_no_shell_or_provider_executable(self):
        self.assertEqual(
            WorkspaceToolHandlers._test_command_arguments("tests/test_workspace.py"),
            [
                "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                "--disable-warnings", "--maxfail=1", "tests/test_workspace.py",
            ],
        )

    def test_test_output_is_bounded(self):
        output, truncated = WorkspaceToolHandlers._bounded_test_output(
            "x" * (WorkspaceToolHandlers.MAX_TEST_OUTPUT_BYTES + 10)
        )
        self.assertTrue(truncated)
        self.assertLessEqual(
            len(output.encode("utf-8")),
            WorkspaceToolHandlers.MAX_TEST_OUTPUT_BYTES,
        )


if __name__ == "__main__":
    unittest.main()
