from pathlib import Path

from agent.workspace import WorkspaceManager


class FileSystemManager:
    def __init__(self, workspace_manager: WorkspaceManager):
        self._workspace_manager = workspace_manager

    def _resolve_safe_path(self, relative_path: str) -> Path:
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        requested = (workspace / relative_path).resolve()

        try:
            requested.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        return requested

    def scan(self, relative_path: str = "."):
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        target = self._resolve_safe_path(relative_path)

        if not target.exists():
            raise FileNotFoundError("Directory not found")

        if not target.is_dir():
            raise NotADirectoryError("Path is not a directory")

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

        for path in target.iterdir():
            if path.name in ignored:
                continue

            relative = path.relative_to(workspace)

            entries.append(
                {
                    "name": path.name,
                    "path": str(relative),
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

    def search(
        self,
        query: str,
        relative_path: str = ".",
        search_content: bool = True,
    ) -> list[dict]:
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty")

        target = self._resolve_safe_path(relative_path)

        if not target.exists():
            raise FileNotFoundError("Search path not found")

        if not target.is_dir():
            raise NotADirectoryError("Search path is not a directory")

        ignored = {
            ".git",
            ".venv",
            "node_modules",
            ".dart_tool",
            "build",
            ".idea",
            ".DS_Store",
        }

        query_lower = query.lower()
        results = []

        for path in target.rglob("*"):
            if any(part in ignored for part in path.parts):
                continue

            if not path.is_file():
                continue

            relative = path.relative_to(workspace)
            relative_string = str(relative)

            if query_lower in path.name.lower():
                results.append(
                    {
                        "path": relative_string,
                        "type": "filename",
                    }
                )
                continue

            if not search_content:
                continue

            try:
                content = path.read_text(
                    encoding="utf-8",
                    errors="ignore",
                )
            except (OSError, UnicodeError):
                continue

            lines = content.splitlines()

            for line_number, line in enumerate(lines, start=1):
                if query_lower in line.lower():
                    results.append(
                        {
                            "path": relative_string,
                            "type": "content",
                            "line": line_number,
                            "text": line.strip(),
                        }
                    )

        return results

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

        path = self._resolve_safe_path(relative_path)

        if path.exists() and path.is_dir():
            raise IsADirectoryError(relative_path)

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def delete_file(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)

        if not path.exists():
            raise FileNotFoundError("File not found")

        if not path.is_file():
            raise IsADirectoryError("Path is not a file")

        path.unlink()

    def move_file(
        self,
        source: str,
        destination: str,
    ) -> None:
        source_path = self._resolve_safe_path(source)
        destination_path = self._resolve_safe_path(destination)

        if not source_path.exists():
            raise FileNotFoundError("Source file not found")

        destination_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        source_path.rename(destination_path)

    def create_directory(
        self,
        relative_path: str,
    ) -> None:
        path = self._resolve_safe_path(relative_path)

        if path.exists() and not path.is_dir():
            raise FileExistsError(
                "Path exists and is not a directory"
            )

        path.mkdir(
            parents=True,
            exist_ok=True,
        )