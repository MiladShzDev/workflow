from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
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
    WORKSPACE_FOLDER_NAME = "MyAgentWorkSpaces"

    @classmethod
    def default_workspace_path(cls) -> Path:
        return (Path.home() / cls.WORKSPACE_FOLDER_NAME).expanduser().resolve()

    @classmethod
    def default_config_path(cls) -> Path:
        if sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support" / "MyAgent"
        elif sys.platform == "win32":
            base = Path.home() / "AppData" / "Roaming" / "MyAgent"
        else:
            base = Path.home() / ".config" / "myagent"
        return base / "workspace.json"

    def __init__(self, project_workspaces_root: str | Path | None = None):
        self._workspace: Path | None = self._load_active_workspace()
        self._default_workspace = self._load_default_workspace()
        self._ensure_directory(self._default_workspace)
        self._project_workspaces_root = (
            Path(project_workspaces_root).expanduser()
            if project_workspaces_root is not None
            else self._default_workspace
        )

    @classmethod
    def _load_active_workspace(cls) -> Path | None:
        try:
            data = json.loads(cls.default_config_path().read_text(encoding="utf-8"))
            configured = data.get("active_workspace")
            if isinstance(configured, str) and configured.strip():
                candidate = Path(configured).expanduser()
                if not candidate.is_symlink() and candidate.exists() and candidate.is_dir():
                    return candidate.resolve()
        except (OSError, ValueError):
            pass
        return None

    @staticmethod
    def _ensure_directory(path: Path) -> Path:
        if path.exists():
            if path.is_symlink():
                raise ValueError("Workspace path cannot be a symlink")
            if not path.is_dir():
                raise NotADirectoryError("Workspace path is not a directory")
            return path.resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    @classmethod
    def _load_default_workspace(cls) -> Path:
        config_path = cls.default_config_path()
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            configured = data.get("default_workspace")
            if isinstance(configured, str) and configured.strip():
                candidate = Path(configured).expanduser()
                if not candidate.is_symlink() and (candidate.exists() or candidate.parent.exists()):
                    return candidate.resolve()
        except (OSError, ValueError):
            pass
        return cls.default_workspace_path()

    def _read_workspace_config(self) -> dict:
        config_path = self.default_config_path()
        try:
            value = json.loads(config_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as exc:
            raise ValueError("Workspace configuration is unreadable") from exc
        if not isinstance(value, dict):
            raise ValueError("Workspace configuration must be an object")
        return value

    def _persist_default_workspace(self) -> None:
        config_path = self.default_config_path()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config = self._read_workspace_config()
        config.update({
            "default_workspace": str(self._default_workspace),
            "active_workspace": str(self._workspace) if self._workspace is not None else None,
        })
        fd, temporary = tempfile.mkstemp(prefix=".workspace-", suffix=".tmp", dir=config_path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(config, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, config_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def get_workspace_identity(self) -> str:
        """Return a Backend-owned UUID persisted for the canonical active workspace path.

        The identity survives process restarts and workspace selection changes.
        Moving a workspace to a new path intentionally creates a new identity; this
        path binding invalidates prior scope instead of silently inheriting it.
        """
        root = self.get_workspace().expanduser().resolve(strict=True)
        if not root.is_dir() or root.is_symlink():
            raise ValueError("Active workspace root is not a trusted directory")
        key = str(root)
        config = self._read_workspace_config()
        identities = config.get("workspace_identities", {})
        if not isinstance(identities, dict):
            raise ValueError("Workspace identity registry is invalid")
        existing = identities.get(key)
        if existing is not None:
            if (
                not isinstance(existing, str)
                or len(existing) != 32
                or any(character not in "0123456789abcdef" for character in existing)
            ):
                raise ValueError("Persisted workspace identity is invalid")
            return existing
        identity = uuid.uuid4().hex
        identities[key] = identity
        if len(identities) > 256:
            raise ValueError("Workspace identity registry capacity has been reached")
        config["workspace_identities"] = identities
        config_path = self.default_config_path()
        config_path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".workspace-", suffix=".tmp", dir=config_path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(config, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, config_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return identity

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

    def get_default_workspace(self) -> Path:
        return self._default_workspace

    def set_default_workspace(self, path: str | Path) -> Path:
        candidate = Path(path).expanduser()
        if candidate.is_symlink():
            raise ValueError("Default workspace path cannot be a symlink")
        self._reject_symlink_components(candidate)
        candidate = self._ensure_directory(candidate)
        self._default_workspace = candidate
        self._project_workspaces_root = candidate
        self._persist_default_workspace()
        return candidate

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
        self._persist_default_workspace()
        return workspace

    def get_workspace(self) -> Path:
        if self._workspace is not None:
            return self._workspace
        return self._default_workspace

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

    def delete_project_workspace(
        self,
        project_id: str,
        workspace_id: str,
    ) -> bool:
        """Delete one project workspace only after identity validation."""
        import shutil

        project_id, workspace_id = self._validate_project_identity(
            project_id,
            workspace_id,
        )
        root = self.project_workspace_path(project_id)
        if not root.exists():
            return False
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Project workspace root is not a safe directory")
        identity = self._read_workspace_identity(
            root / ".myagent" / "project.json"
        )
        if identity != (project_id, workspace_id):
            raise ValueError("Project/workspace identity mismatch")
        shutil.rmtree(root)
        return True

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

    def persist_project_plan_files(
        self,
        project_id: str,
        workspace_id: str,
        payload: dict,
        *,
        repair_project_plan_file: bool = False,
    ) -> dict[str, str]:
        """Materialize immutable plan files, optionally repairing the canonical JSON projection."""
        if not isinstance(payload, dict):
            raise ValueError("project plan payload must be a dictionary")
        workspace = self.get_project_workspace(project_id, workspace_id)
        task_graph = payload.get("task_graph")
        if not isinstance(task_graph, dict):
            raise ValueError("project plan payload is missing its task graph")
        phases = payload.get("phases")
        batches = payload.get("batches")
        tasks = task_graph.get("tasks")
        if not all(isinstance(value, list) for value in (phases, batches, tasks)):
            raise ValueError("project plan phase, batch and task collections must be lists")

        architecture = payload.get("architecture_plan")
        architecture = architecture if isinstance(architecture, dict) else {}
        technology_selections = architecture.get("technology_selections", [])
        if not isinstance(technology_selections, list):
            raise ValueError("technology selections must be a list")

        def lines(title: str, values: list, formatter) -> str:
            result = [f"# {title}", ""]
            if not values:
                result.append("- No entries recorded.")
            else:
                result.extend(formatter(value) for value in values)
            return "\n".join(result) + "\n"

        files = {
            workspace.planning_path / "project-plan.json": (
                json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
            ),
            workspace.planning_path / "requirements.md": lines(
                "Project requirements",
                [payload.get("mission_objective", "")],
                lambda value: f"- {value}",
            ),
            workspace.architecture_path / "architecture.md": lines(
                "Architecture",
                payload.get("architecture_intent", []),
                lambda value: f"- {value}",
            ),
            workspace.architecture_path / "technology-decisions.md": lines(
                "Technology decisions",
                technology_selections,
                lambda value: (
                    f"- {value.get('category', 'technology')}: {value.get('name', 'unspecified')}"
                    + (f" (version: {value['version']})" if value.get("version") else "")
                ),
            ),
            workspace.planning_path / "phases.md": lines(
                "Phases",
                phases,
                lambda value: (
                    f"## Phase {value.get('order', '?')}: {value.get('id', 'unknown')}\n"
                    + "- Batches: " + (", ".join(value.get("batch_ids", [])) or "none")
                ),
            ),
            workspace.planning_path / "batches.md": lines(
                "Batches",
                batches,
                lambda value: (
                    f"## Batch {value.get('order', '?')}: {value.get('id', 'unknown')}\n"
                    + f"- Phase: {value.get('phase_id', 'unknown')}\n"
                    + "- Tasks: " + (", ".join(value.get("task_ids", [])) or "none")
                ),
            ),
            workspace.planning_path / "tasks.md": lines(
                "Tasks and dependencies",
                tasks,
                lambda value: (
                    f"## {value.get('id', 'unknown')} — {value.get('title', 'Untitled')}\n"
                    + f"- Description: {value.get('description', '')}\n"
                    + f"- Depends on: {', '.join(value.get('depends_on', [])) or 'none'}\n"
                    + f"- Acceptance criteria: {', '.join(value.get('acceptance_criteria', [])) or 'not specified'}"
                ),
            ),
        }
        files[workspace.planning_path / "routing.md"] = lines(
            "Provider routing requirements",
            payload.get("routing_requirements", []),
            lambda value: (
                f"- Task {value.get('task_id', 'unknown')}: "
                + ", ".join(value.get("required_capabilities", []))
                + f"; modality={value.get('modality', 'unspecified')}"
            ),
        )
        files[workspace.planning_path / "verification.md"] = lines(
            "Verification expectations",
            payload.get("verification_intent", []),
            lambda value: f"- {value}",
        )

        # Validate every existing plan target before creating implementation roots
        # or publishing any new plan file.
        for path, content in files.items():
            if path.is_symlink():
                raise ValueError("Project plan file cannot be a symlink")
            if path.exists() and (
                not path.is_file() or path.read_text(encoding="utf-8") != content
            ):
                if (
                    repair_project_plan_file
                    and path.name == "project-plan.json"
                    and path.is_file()
                ):
                    continue
                raise FileExistsError(f"Conflicting pre-existing project plan file: {path.name}")

        written: dict[str, str] = {}

        def slug(value: str) -> str:
            return "".join(character.lower() if character.isalnum() else "_" for character in value).strip("_")

        for selection in technology_selections:
            if not isinstance(selection, dict):
                continue
            name = str(selection.get("name", "")).strip()
            category = str(selection.get("category", "")).strip().lower()
            normalized_name = name.lower()
            root_name = None
            if "flutter" in normalized_name:
                root_name = "flutter_app"
            elif "fastapi" in normalized_name:
                root_name = "fastapi_backend"
            elif category in {"frontend", "web_frontend", "client", "mobile", "desktop", "cli", "application", "tool"} and name:
                root_name = f"{slug(category)}_{slug(name)}"
            elif category in {"backend", "server", "api"} and name:
                root_name = f"{slug(name)}_backend"
            if not root_name:
                continue
            root_path = workspace.root_path / root_name
            if root_path.is_symlink():
                raise ValueError("Implementation root cannot be a symlink")
            if root_path.exists() and not root_path.is_dir():
                raise FileExistsError(f"Implementation root conflicts with a file: {root_name}")
            root_path.mkdir(exist_ok=True)
            written[root_name] = str(root_path)

        for path, content in files.items():
            if path.is_symlink():
                raise ValueError("Project plan file cannot be a symlink")
            if path.exists():
                if path.is_file() and path.read_text(encoding="utf-8") == content:
                    written[path.name] = str(path)
                    continue
                if (
                    repair_project_plan_file
                    and path.name == "project-plan.json"
                    and path.is_file()
                ):
                    descriptor, temporary_name = tempfile.mkstemp(
                        prefix=f".{path.name}.",
                        suffix=".tmp",
                        dir=path.parent,
                    )
                    try:
                        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                            handle.write(content)
                            handle.flush()
                            os.fsync(handle.fileno())
                        os.replace(temporary_name, path)
                    except Exception:
                        try:
                            os.unlink(temporary_name)
                        except FileNotFoundError:
                            pass
                        raise
                    written[path.name] = str(path)
                    continue
                raise FileExistsError(f"Conflicting pre-existing project plan file: {path.name}")
            try:
                with path.open("x", encoding="utf-8") as handle:
                    handle.write(content)
                    handle.flush()
                    os.fsync(handle.fileno())
            except FileExistsError:
                if not path.is_file() or path.read_text(encoding="utf-8") != content:
                    raise FileExistsError(f"Conflicting pre-existing project plan file: {path.name}")
            written[path.name] = str(path)
        return written

    def persist_project_lifecycle_state(
        self,
        project_id: str,
        workspace_id: str,
        status: str,
    ) -> str:
        """Write a project lifecycle mirror after the canonical state transition."""
        if not isinstance(status, str) or not status.strip():
            raise ValueError("project lifecycle status must not be empty")
        workspace = self.get_project_workspace(project_id, workspace_id)
        path = workspace.state_path / "project-lifecycle.json"
        if path.is_symlink():
            raise ValueError("Project lifecycle state cannot be a symlink")
        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise FileExistsError("Existing project lifecycle state is malformed") from exc
            if (
                not isinstance(existing, dict)
                or existing.get("project_id") != project_id
                or existing.get("workspace_id") != workspace_id
            ):
                raise FileExistsError("Existing project lifecycle state identity conflicts")
        payload = {
            "schema_version": 1,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "status": status,
        }
        content = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        with path.open("w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        return str(path)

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
