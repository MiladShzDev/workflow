import unittest

from agent.command_executor import CommandExecutor


class CommandExecutorPolicyTests(unittest.TestCase):

    def setUp(self):
        self.executor = CommandExecutor()

    def test_allowed_simple_command(self):
        self.assertTrue(
            self.executor.is_allowed("echo hello")
        )

    def test_unknown_command_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("python test.py")
        )

    def test_blocked_command_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("rm test.txt")
        )

    def test_shell_chain_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("echo hello; rm test.txt")
        )

    def test_shell_pipeline_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("cat test.txt | grep hello")
        )

    def test_command_substitution_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("echo $(pwd)")
        )

    def test_find_exec_is_rejected(self):
        self.assertFalse(
            self.executor.is_allowed("find . -exec echo hello {}")
        )

    def test_execute_uses_argument_vector(self):
        result = self.executor.execute("echo hello")

        self.assertTrue(result["success"])
        self.assertEqual(result["stdout"].strip(), "hello")
        self.assertEqual(result["return_code"], 0)


if __name__ == "__main__":
    unittest.main()
