import tempfile
import unittest
from pathlib import Path

from agent.command_executor import CommandExecutor


class CommandSecurityTests(unittest.TestCase):

    def setUp(self):
        self.executor = CommandExecutor()

    def test_find_delete_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("find . -delete")
        )

    def test_find_exec_variants_are_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("find . -execdir echo ok")
        )
        self.assertFalse(
            self.executor.is_allowed("find . -ok echo ok")
        )

    def test_absolute_command_path_is_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            self.assertFalse(
                self.executor.validate_workspace_arguments(
                    "cat /etc/hosts",
                    workspace,
                )
            )

    def test_parent_traversal_is_outside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            self.assertFalse(
                self.executor.validate_workspace_arguments(
                    "cat ../outside.txt",
                    workspace,
                )
            )

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            target = workspace.parent / "outside.txt"
            target.write_text("outside", encoding="utf-8")
            link = workspace / "link.txt"
            link.symlink_to(target)
            try:
                self.assertFalse(
                    self.executor.validate_workspace_arguments(
                        "cat link.txt",
                        workspace,
                    )
                )
            finally:
                target.unlink(missing_ok=True)

    def test_workspace_relative_paths_are_allowed(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            (workspace / "src").mkdir()
            self.assertTrue(
                self.executor.validate_workspace_arguments(
                    "ls src",
                    workspace,
                )
            )
            self.assertTrue(
                self.executor.validate_workspace_arguments(
                    "find . -name '*.py'",
                    workspace,
                )
            )

    def test_non_filesystem_commands_do_not_require_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory).resolve()
            self.assertTrue(
                self.executor.validate_workspace_arguments(
                    "echo hello",
                    workspace,
                )
            )


if __name__ == "__main__":
    unittest.main()
