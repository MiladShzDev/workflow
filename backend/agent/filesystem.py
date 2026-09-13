import os
from pathlib import Path

from agent.workspace import WorkspaceManager


class FileSystemManager:
    def __init__(self, workspace_manager: WorkspaceManager):
        self._workspace_manager = workspace_manager

    def _workspace_root(self) -> Path:
        workspace = self._workspace_manager.get_workspace()

        if workspace is None:
            raise RuntimeError("Workspace is not configured")

        return workspace.resolve()

    def _resolve_safe_path(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError("Path is required")

        workspace = self._workspace_root()
        requested = (workspace / relative_path).resolve()

        try:
            requested.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        self._reject_symlink_components(requested, workspace)
        return requested

    @staticmethod
    def _reject_symlink_components(path: Path, workspace: Path) -> None:
        """Reject symlink components before any filesystem operation."""
        try:
            relative = path.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        current = workspace
        for component in relative.parts:
            current = current / component
            try:
                if current.is_symlink():
                    raise ValueError("Symlink paths are not allowed")
            except OSError as exc:
                raise ValueError("Unable to validate workspace path") from exc

    def _prepare_parent(self, path: Path) -> None:
        workspace = self._workspace_root()
        try:
            parent = path.parent.relative_to(workspace)
        except ValueError:
            raise ValueError("Path is outside workspace")

        current = workspace
        for component in parent.parts:
            current = current / component
            if current.exists():
                if current.is_symlink():
                    raise ValueError("Symlink paths are not allowed")
                if not current.is_dir():
                    raise NotADirectoryError(str(current))
                continue
            current.mkdir()

        self._reject_symlink_components(path.parent, workspace)

    def scan(self, relative_path: str = "."):
        workspace = self._workspace_root()
        target = self._resolve_safe_path(relative_path)

        if not target.exists():
            raise FileNotFoundError("Directory not found")
        if not target.is_dir():
            raise NotADirectoryError("Path is not a directory")

        entries = []
        ignored = {
            ".git", ".venv", "node_modules", ".dart_tool",
            "build", ".idea", ".DS_Store",
        }

        for path in target.iterdir():
            if path.name in ignored or path.is_symlink():
                continue
            relative = path.relative_to(workspace)
            entries.append({
                "name": path.name,
                "path": str(relative),
                "type": "directory" if path.is_dir() else "file",
            })

        return sorted(
            entries,
            key=lambda item: (item["type"] != "directory", item["path"].lower()),
        )

    def search(self, query: str, relative_path: str = ".", search_content: bool = True) -> list[dict]:
        workspace = self._workspace_root()
        query = query.strip()
        if not query:
            raise ValueError("Search query cannot be empty")

        target = self._resolve_safe_path(relative_path)
        if not target.exists():
            raise FileNotFoundError("Search path not found")
        if not target.is_dir():
            raise NotADirectoryError("Search path is not a directory")

        ignored = {
            ".git", ".venv", "node_modules", ".dart_tool",
            "build", ".idea", ".DS_Store",
        }
        query_lower = query.lower()
        results = []

        for path in target.rglob("*"):
            if any(part in ignored for part in path.parts) or path.is_symlink():
                continue
            if not path.is_file():
                continue

            relative_string = str(path.relative_to(workspace))
            if query_lower in path.name.lower():
                results.append({"path": relative_string, "type": "filename"})
                continue
            if not search_content:
                continue

            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except (OSError, UnicodeError):
                continue

            for line_number, line in enumerate(content.splitlines(), start=1):
                if query_lower in line.lower():
                    results.append({
                        "path": relative_string,
                        "type": "content",
                        "line": line_number,
                        "text": line.strip(),
                    })

        return results

    def read_file(self, relative_path: str) -> dict:
        path = self._resolve_safe_path(relative_path)
        if not path.exists():
            raise FileNotFoundError("File not found")
        if not path.is_file():
            raise IsADirectoryError("Path is not a file")

        content = path.read_text(encoding="utf-8")
        return {"path": relative_path, "content": content, "size": len(content)}

    def write_text(self, relative_path: str, content: str) -> None:
        path = self._resolve_safe_path(relative_path)
        if path.exists() and path.is_dir():
            raise IsADirectoryError(relative_path)

        self._prepare_parent(path)
        self._reject_symlink_components(path, self._workspace_root())

        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags | nofollow, 0o644)
        try:
            data = content.encode("utf-8")
            with os.fdopen(descriptor, "wb") as handle:
                descriptor = -1
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            if descriptor >= 0:
                os.close(descriptor)

    def delete_file(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        if not path.exists():
            raise FileNotFoundError("File not found")
        if not path.is_file():
            raise IsADirectoryError("Path is not a file")
        path.unlink()

    def move_file(self, source: str, destination: str) -> None:
        source_path = self._resolve_safe_path(source)
        destination_path = self._resolve_safe_path(destination)

        if not source_path.exists():
            raise FileNotFoundError("Source file not found")

        self._prepare_parent(destination_path)
        self._reject_symlink_components(destination_path, self._workspace_root())
        source_path.rename(destination_path)

    def create_directory(self, relative_path: str) -> None:
        path = self._resolve_safe_path(relative_path)
        if path.exists() and not path.is_dir():
            raise FileExistsError("Path exists and is not a directory")

        self._prepare_parent(path)
        if not path.exists():
            path.mkdir()
        self._reject_symlink_components(path, self._workspace_root())
