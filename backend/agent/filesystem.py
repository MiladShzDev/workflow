from pathlib import Path

from agent.workspace import WorkspaceManager


class FileSystemManager:
    def __init__(self, workspace_manager: WorkspaceManager):
        self._workspace_manager = workspace_manager

    def _resolve_safe_path(self, relative_path: str) -> Path:
        workspace = self._workspace_manager.get_workspace()

        requested = (workspace / relative_path).resolve()

        try:
            requested.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        return requested

    def scan(self):
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        entries = []

        ignored = {
            ".git",
            ".venv",
            "node_modules",
            ".dart_tool",
            "build",
            ".idea",
            ".DS_Store",
        }

        for path in workspace.rglob("*"):
            if any(part in ignored for part in path.parts):
                continue

            relative_path = path.relative_to(workspace)

            entries.append(
                {
                    "name": path.name,
                    "path": str(relative_path),
                    "type": "directory" if path.is_dir() else "file",
                }
            )

        return sorted(
            entries,
            key=lambda item: (
                item["type"] != "directory",
                item["path"].lower(),
            ),
        )

    def read_file(self, relative_path: str) -> dict:
        path = self._resolve_safe_path(relative_path)

        if not path.exists():
            raise FileNotFoundError("File not found")

        if not path.is_file():
            raise IsADirectoryError("Path is not a file")

        content = path.read_text(encoding="utf-8")

        return {
            "path": relative_path,
            "content": content,
            "size": len(content),
        }


    def write_text(self, relative_path: str, content: str) -> None:
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        path = workspace / relative_path

        try:
            path.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        if path.exists() and path.is_dir():
            raise IsADirectoryError(relative_path)

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
