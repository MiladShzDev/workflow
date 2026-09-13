import tempfile
import unittest
from pathlib import Path

from agent.command_executor import CommandExecutor


class CommandExecutorPolicyTests(unittest.TestCase):

    def setUp(self):
        self.executor = CommandExecutor()

    def test_allowed_simple_command(self):
        self.assertTrue(self.executor.is_allowed("echo hello"))

    def test_unknown_command_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("python test.py"))

    def test_blocked_command_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("rm test.txt"))

    def test_shell_chain_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("echo hello; rm test.txt"))

    def test_shell_pipeline_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("cat test.txt | grep hello"))

    def test_command_substitution_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("echo $(pwd)"))

    def test_find_exec_is_rejected(self):
        self.assertFalse(self.executor.is_allowed("find . -exec echo hello {}"))

    def test_execute_uses_argument_vector(self):
        result = self.executor.execute("echo hello")
        self.assertTrue(result["success"])
        self.assertEqual(result["stdout"].strip(), "hello")
        self.assertEqual(result["return_code"], 0)

    def test_runtime_cwd_must_remain_inside_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "workspace"
            outside = Path(directory) / "outside"
            root.mkdir()
            outside.mkdir()

            result = self.executor.execute(
                "pwd",
                cwd=str(outside),
                workspace=root,
            )

            self.assertFalse(result["success"])
            self.assertIn("outside workspace", result["message"])

    def test_runtime_cwd_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "workspace"
            outside = Path(directory) / "outside"
            root.mkdir()
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)

            result = self.executor.execute(
                "pwd",
                cwd=str(root / "link"),
                workspace=root,
            )

            self.assertFalse(result["success"])
            self.assertIn("symlinks", result["message"])

    def test_runtime_workspace_argument_validation_is_enforced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "workspace"
            outside = Path(directory) / "outside.txt"
            root.mkdir()
            outside.write_text("outside", encoding="utf-8")

            result = self.executor.execute(
                f"cat {outside}",
                cwd=str(root),
                workspace=root,
            )

            self.assertFalse(result["success"])
            self.assertIn("outside workspace", result["message"])


if __name__ == "__main__":
    unittest.main()
