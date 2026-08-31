from pathlib import Path


class WorkspaceManager:
    def __init__(self):
        self._workspace: Path | None = None

    def set_workspace(self, path: str) -> Path:
        workspace = Path(path).expanduser().resolve()

        if not workspace.exists():
            raise FileNotFoundError("Workspace does not exist")

        if not workspace.is_dir():
            raise NotADirectoryError("Workspace is not a directory")

        self._workspace = workspace
        return workspace

    def get_workspace(self) -> Path | None:
        return self._workspace

    def is_configured(self) -> bool:
        return self._workspace is not None

    def list_entries(self) -> list[dict]:
        if self._workspace is None:
            raise RuntimeError("Workspace is not configured")

        entries = []

        for path in sorted(
            self._workspace.iterdir(),
            key=lambda item: (not item.is_dir(), item.name.lower()),
        ):
            entries.append(
                {
                    "name": path.name,
                    "path": str(path),
                    "type": "directory" if path.is_dir() else "file",
                }
            )

        return entries
