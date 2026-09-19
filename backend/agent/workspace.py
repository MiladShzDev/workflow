from pathlib import Path
import sys


class WorkspaceManager:

    DEFAULT_WORKSPACE = (
        Path(__file__).resolve().parents[2].parent / "test"
    )

    def __init__(self):
        self._workspace: Path | None = None
        self._auto_workspace = self.DEFAULT_WORKSPACE.expanduser().resolve()

    @staticmethod
    def _is_trusted_platform_alias(path: Path) -> bool:
        if sys.platform != "darwin":
            return False
        return path in {Path("/var"), Path("/tmp"), Path("/etc")}

    @classmethod
    def _reject_symlink_components(cls, path: Path) -> None:
        current = Path(path.anchor) if path.anchor else Path()
        for component in path.parts[1:] if path.anchor else path.parts:
            current = current / component
            if current.is_symlink() and not cls._is_trusted_platform_alias(current):
                raise ValueError("Workspace path cannot contain symlinks")

    def _validate_workspace_path(self, path: str | Path) -> Path:
        workspace = Path(path).expanduser()
        if not str(workspace).strip():
            raise ValueError("Workspace path must not be empty")

        if workspace.is_symlink():
            raise ValueError("Workspace path cannot be a symlink")

        self._reject_symlink_components(workspace)

        if workspace.exists():
            raise FileExistsError("Workspace already exists")

        parent = workspace.parent
        if not parent.exists():
            raise FileNotFoundError("Workspace parent does not exist")
        if not parent.is_dir():
            raise NotADirectoryError("Workspace parent is not a directory")

        self._reject_symlink_components(parent)
        return workspace

    def create_workspace(self, path: str | Path) -> Path:
        workspace = self._validate_workspace_path(path)
        workspace.mkdir()
        return self.set_workspace(str(workspace))

    def set_workspace(self, path: str) -> Path:
        workspace = Path(path).expanduser()

        # A workspace path itself must not be a symlink.  Resolve only after
        # this boundary check so platform-level aliases such as macOS's
        # /var -> /private/var do not make an otherwise valid workspace fail.
        if workspace.is_symlink():
            raise ValueError("Workspace path cannot contain symlinks")

        workspace = workspace.resolve()

        if not workspace.exists():
            raise FileNotFoundError("Workspace does not exist")
        if not workspace.is_dir():
            raise NotADirectoryError("Workspace is not a directory")

        self._workspace = workspace
        return workspace

    def get_workspace(self) -> Path:
        if self._workspace is not None:
            return self._workspace
        return self._auto_workspace

    def is_configured(self) -> bool:
        return True

    def list_entries(self) -> list[dict]:
        workspace = self.get_workspace()
        entries = []
        for path in sorted(
            workspace.iterdir(),
            key=lambda item: (not item.is_dir(), item.name.lower()),
        ):
            entries.append({
                "name": path.name,
                "path": str(path),
                "type": "directory" if path.is_dir() else "file",
            })
        return entries
