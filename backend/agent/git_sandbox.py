from __future__ import annotations

import subprocess
from pathlib import Path

from agent.workspace import WorkspaceManager


class GitSandbox:
    """Execute controlled Git operations strictly inside the workspace."""

    ALLOWED_OPERATIONS = frozenset({"status", "diff", "log", "branch"})

    def __init__(self, workspace_manager: WorkspaceManager):
        self._workspace_manager = workspace_manager

    @staticmethod
    def _reject_symlink_components(path: Path) -> None:
        current = Path(path.anchor)
        for component in path.parts[1:]:
            current = current / component
            if current.is_symlink():
                raise ValueError("Git workspace path cannot use symlinks")

    def _workspace(self) -> Path:
        workspace = self._workspace_manager.get_workspace()
        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        workspace = Path(workspace)
        self._reject_symlink_components(workspace)
        workspace = workspace.resolve()

        if not workspace.exists():
            raise FileNotFoundError("Workspace does not exist")
        if not workspace.is_dir():
            raise NotADirectoryError("Workspace is not a directory")
        return workspace

    def _ensure_repository(self, workspace: Path) -> None:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=10,
            shell=False,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError("Workspace is not a Git repository")

        repository_path = Path(result.stdout.strip())
        self._reject_symlink_components(repository_path)
        repository_root = repository_path.resolve()

        try:
            workspace.relative_to(repository_root)
        except ValueError as exc:
            raise RuntimeError("Git repository is outside workspace") from exc

    def run(self, operation: str) -> dict:
        operation = operation.strip().lower()
        if operation not in self.ALLOWED_OPERATIONS:
            raise ValueError(f"Git operation is not allowed: {operation}")

        workspace = self._workspace()
        self._ensure_repository(workspace)

        result = subprocess.run(
            ["git", operation],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=30,
            shell=False,
            check=False,
        )

        return {
            "success": result.returncode == 0,
            "operation": operation,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
