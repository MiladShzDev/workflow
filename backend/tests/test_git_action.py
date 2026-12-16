import tempfile
import unittest
from pathlib import Path

from agent.actions.git import GitAction
from agent.actions.models import ActionRequest
from agent.actions.registry import ActionRegistry
from agent.actions.executor import ActionExecutor
from agent.git_sandbox import GitSandbox
from agent.workspace import WorkspaceManager


class TestGitAction(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name)

        import subprocess

        subprocess.run(
            ["git", "init"],
            cwd=self.workspace,
            check=True,
            capture_output=True,
            text=True,
        )

        self.workspace_manager = WorkspaceManager()
        self.workspace_manager.set_workspace(str(self.workspace))

        self.registry = ActionRegistry()
        self.git_sandbox = GitSandbox(self.workspace_manager)
        self.registry.register(GitAction(self.git_sandbox))

        self.executor = ActionExecutor(
            self.registry,
            self.workspace_manager,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_git_status_is_executed_inside_workspace(self):
        result = self.executor.execute(
            ActionRequest(
                name="git",
                parameters={"operation": "status"},
            )
        )

        self.assertTrue(result.success)
        self.assertEqual(result.data["operation"], "status")
        self.assertEqual(result.data["returncode"], 0)

    def test_git_operation_is_rejected_by_validator(self):
        result = self.executor.execute(
            ActionRequest(
                name="git",
                parameters={"operation": "commit"},
            )
        )

        self.assertFalse(result.success)
        self.assertIn("not allowed", result.message.lower())

    def test_git_action_rejects_missing_operation(self):
        result = self.executor.execute(
            ActionRequest(
                name="git",
                parameters={},
            )
        )

        self.assertFalse(result.success)
        self.assertEqual(result.message, "Git operation is required")


if __name__ == "__main__":
    unittest.main()
