import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.git_sandbox import GitSandbox
from agent.workspace import WorkspaceManager


class GitSandboxSecurityTests(unittest.TestCase):

    def _sandbox(self, workspace: Path) -> GitSandbox:
        manager = WorkspaceManager()
        return GitSandbox(manager), manager

    def test_workspace_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            real_workspace = root / "real"
            real_workspace.mkdir()
            link = root / "link"
            link.symlink_to(real_workspace, target_is_directory=True)

            sandbox, manager = self._sandbox(link)
            with self.assertRaises(ValueError):
                manager.set_workspace(str(link))

    def test_repository_symlink_component_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            workspace = root / "workspace"
            workspace.mkdir()
            repository = root / "repository"
            repository.mkdir()
            repository_link = root / "repository-link"
            repository_link.symlink_to(repository, target_is_directory=True)

            sandbox, manager = self._sandbox(workspace)
            manager.set_workspace(str(workspace))
            with patch(
                "agent.git_sandbox.subprocess.run",
                return_value=type("Result", (), {"returncode": 0, "stdout": str(repository_link), "stderr": ""})(),
            ):
                with self.assertRaises(ValueError):
                    sandbox._ensure_repository(workspace)

    def test_allowed_operations_remain_restricted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir) / "workspace"
            workspace.mkdir()
            sandbox, manager = self._sandbox(workspace)
            manager.set_workspace(str(workspace))

            for operation in ("status", "diff", "log", "branch"):
                self.assertIn(operation, sandbox.ALLOWED_OPERATIONS)
            self.assertNotIn("commit", sandbox.ALLOWED_OPERATIONS)
            self.assertNotIn("checkout", sandbox.ALLOWED_OPERATIONS)


if __name__ == "__main__":
    unittest.main()
