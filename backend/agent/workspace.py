from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


MAX_WORKSPACE_ID_LENGTH = 128
MAX_PROJECT_ID_LENGTH = 128


class ProjectWorkspaceLifecycle(str, Enum):
    READY = "ready"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class ProjectWorkspace:
    project_id: str
    workspace_id: str
    root_path: Path
    lifecycle: ProjectWorkspaceLifecycle
    metadata_path: Path
    architecture_path: Path
    planning_path: Path
    rules_path: Path
    state_path: Path

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must not be empty")
        if not isinstance(self.workspace_id, str) or not self.workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if not isinstance(self.root_path, Path):
            raise TypeError("root_path must be a Path")
        if not isinstance(self.lifecycle, ProjectWorkspaceLifecycle):
            raise ValueError("lifecycle must be a ProjectWorkspaceLifecycle")


class WorkspaceManager:
    DEFAULT_WORKSPACE = Path(__file__).resolve().parents[2].parent / "test"
    PROJECT_WORKSPACES_ROOT = DEFAULT_WORKSPACE.parent / "myagent-workspaces"

    def __init__(self, project_workspaces_root: str | Path | None = None):
        self._workspace: Path | None = None
        self._auto_workspace = self.DEFAULT_WORKSPACE.expanduser().resolve()
        self._project_workspaces_root = (
            Path(project_workspaces_root).expanduser()
            if project_workspaces_root is not None
            else self.PROJECT_WORKSPACES_ROOT.expanduser()
        )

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

    @staticmethod
    def _validate_identity(value: str, field_name: str, max_length: int) -> str:
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a string")
        value = value.strip()
        if not value:
            raise ValueError(f"{field_name} must not be empty")
        if len(value) > max_length:
            raise ValueError(f"{field_name} exceeds {max_length} characters")
        if value in {".", ".."} or "/" in value or "\\" in value:
            raise ValueError(f"{field_name} must not contain path separators")
        return value

    @classmethod
    def _validate_project_identity(cls, project_id: str, workspace_id: str) -> tuple[str, str]:
        return (
            cls._validate_identity(project_id, "project_id", MAX_PROJECT_ID_LENGTH),
            cls._validate_identity(workspace_id, "workspace_id", MAX_WORKSPACE_ID_LENGTH),
        )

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

    def project_workspace_path(self, project_id: str) -> Path:
        project_id = self._validate_identity(
            project_id,
            "project_id",
            MAX_PROJECT_ID_LENGTH,
        )
        root = self._project_workspaces_root
        self._reject_symlink_components(root)
        path = root / project_id
        try:
            path.relative_to(root)
        except ValueError as exc:
            raise ValueError("Project workspace is outside workspace root") from exc
        return path

    @staticmethod
    def _workspace_layout(root: Path) -> dict[str, Path]:
        internal = root / ".myagent"
        return {
            "metadata": internal / "project.json",
            "architecture": internal / "architecture",
            "planning": internal / "planning",
            "rules": internal / "rules",
            "state": internal / "state",
        }

    def _read_workspace_identity(self, metadata_path: Path) -> tuple[str, str] | None:
        if not metadata_path.exists():
            return None
        if metadata_path.is_symlink():
            raise ValueError("Workspace metadata cannot be a symlink")
        try:
            data = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError("Workspace metadata is invalid") from exc
        project = data.get("project") or {}
        project_id = project.get("id")
        workspace_id = project.get("workspace_id")
        if not isinstance(project_id, str) or not isinstance(workspace_id, str):
            raise ValueError("Workspace metadata identity is invalid")
        return project_id, workspace_id

    def _build_project_workspace(
        self,
        project_id: str,
        workspace_id: str,
        root: Path,
    ) -> ProjectWorkspace:
        layout = self._workspace_layout(root)
        return ProjectWorkspace(
            project_id=project_id,
            workspace_id=workspace_id,
            root_path=root,
            lifecycle=ProjectWorkspaceLifecycle.READY,
            metadata_path=layout["metadata"],
            architecture_path=layout["architecture"],
            planning_path=layout["planning"],
            rules_path=layout["rules"],
            state_path=layout["state"],
        )

    def create_project_workspace(
        self,
        project_id: str,
        workspace_id: str,
    ) -> ProjectWorkspace:
        project_id, workspace_id = self._validate_project_identity(project_id, workspace_id)
        root = self.project_workspace_path(project_id)
        parent = root.parent
        self._reject_symlink_components(parent)
        parent.mkdir(parents=True, exist_ok=True)
        self._reject_symlink_components(parent)

        if root.exists():
            if root.is_symlink() or not root.is_dir():
                raise ValueError("Project workspace root is not a safe directory")
            identity = self._read_workspace_identity(root / ".myagent" / "project.json")
            if identity != (project_id, workspace_id):
                raise FileExistsError("Project workspace collision")
            return self._build_project_workspace(project_id, workspace_id, root)

        root.mkdir()
        internal = root / ".myagent"
        internal.mkdir()
        layout = self._workspace_layout(root)
        for directory in (
            layout["architecture"],
            layout["planning"],
            layout["rules"],
            layout["state"],
        ):
            directory.mkdir()

        metadata = {
            "schema_version": 1,
            "project": {
                "id": project_id,
                "workspace_id": workspace_id,
            },
        }
        layout["metadata"].write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return self._build_project_workspace(project_id, workspace_id, root)

    def get_project_workspace(
        self,
        project_id: str,
        workspace_id: str,
    ) -> ProjectWorkspace:
        project_id, workspace_id = self._validate_project_identity(project_id, workspace_id)
        root = self.project_workspace_path(project_id)
        if not root.exists():
            raise FileNotFoundError("Project workspace does not exist")
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Project workspace root is not a safe directory")
        identity = self._read_workspace_identity(root / ".myagent" / "project.json")
        if identity != (project_id, workspace_id):
            raise ValueError("Project/workspace identity mismatch")
        return self._build_project_workspace(project_id, workspace_id, root)

    def has_selected_workspace(self) -> bool:
        return self._workspace is not None

    def create_project_workspace_at(
        self,
        root_path: str | Path,
        project_id: str,
        workspace_id: str,
    ) -> ProjectWorkspace:
        project_id, workspace_id = self._validate_project_identity(project_id, workspace_id)
        root = Path(root_path).expanduser()
        if root.is_symlink() or not root.exists() or not root.is_dir():
            raise ValueError("selected project workspace must be an existing safe directory")
        self._reject_symlink_components(root)
        layout = self._workspace_layout(root)
        internal = root / ".myagent"
        if internal.exists():
            identity = self._read_workspace_identity(layout["metadata"])
            if identity not in (None, (project_id, workspace_id)):
                raise ValueError("selected workspace already belongs to another project")
        internal.mkdir(exist_ok=True)
        for directory in (
            layout["architecture"],
            layout["planning"],
            layout["rules"],
            layout["state"],
        ):
            directory.mkdir(exist_ok=True)
        layout["metadata"].write_text(
            json.dumps({
                "schema_version": 1,
                "project": {"id": project_id, "workspace_id": workspace_id},
            }, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        self.set_workspace(str(root))
        return self._build_project_workspace(project_id, workspace_id, root)

    def get_project_workspace_at(
        self,
        root_path: str | Path,
        project_id: str,
        workspace_id: str,
    ) -> ProjectWorkspace:
        project_id, workspace_id = self._validate_project_identity(project_id, workspace_id)
        root = Path(root_path).expanduser()
        if root.is_symlink() or not root.exists() or not root.is_dir():
            raise FileNotFoundError("project workspace does not exist")
        self._reject_symlink_components(root)
        identity = self._read_workspace_identity(root / ".myagent" / "project.json")
        if identity != (project_id, workspace_id):
            raise ValueError("Project/workspace identity mismatch")
        return self._build_project_workspace(project_id, workspace_id, root)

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
