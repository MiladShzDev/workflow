from copy import deepcopy
from pathlib import Path
from typing import Any

from agent.context.project_context import ProjectContext


MAX_PROJECT_ID_LENGTH = 128


class ProjectManager:

    def __init__(
        self,
        base_path: str = "data/projects",
    ):
        self.base_path = Path(base_path)
        self.base_path.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def _validate_project_id(project_id: str) -> str:
        if not isinstance(project_id, str):
            raise ValueError("project_id must be a string")
        project_id = project_id.strip()
        if not project_id:
            raise ValueError("project_id must not be empty")
        if len(project_id) > MAX_PROJECT_ID_LENGTH:
            raise ValueError(
                f"project_id exceeds {MAX_PROJECT_ID_LENGTH} characters"
            )
        if project_id in {".", ".."}:
            raise ValueError("project_id must not be a path component")
        if "/" in project_id or "\\" in project_id:
            raise ValueError("project_id must not contain path separators")
        return project_id

    def create_project(
        self,
        project_id: str,
        name: str,
    ):
        project_id = self._validate_project_id(project_id)

        context = ProjectContext(
            project_id,
            storage_path=str(self.base_path),
        )

        context.update_project(
            "name",
            name,
        )

        return context.get_context()

    def initialize_bootstrap_metadata(
        self,
        project_id: str,
        *,
        name: str,
        workspace_id: str,
        mission_id: str,
        objective: str,
        workspace_path: str | None = None,
    ) -> dict:
        project_id = self._validate_project_id(project_id)

        context = ProjectContext(
            project_id,
            storage_path=str(self.base_path),
        )
        context.update_project("name", name)
        context.update_project("workspace_id", workspace_id)
        context.update_project("mission_id", mission_id)
        context.update_project("objective", objective)
        if workspace_path is not None:
            context.update_project("workspace_path", workspace_path)
        return context.get_context()

    def snapshot_project(
        self,
        project_id: str,
    ) -> dict[str, Any] | None:
        project_id = self._validate_project_id(project_id)
        context = ProjectContext(
            project_id,
            storage_path=str(self.base_path),
        )
        if not context.store.exists(project_id):
            return None
        return deepcopy(context.get_context())

    def restore_project(
        self,
        project_id: str,
        snapshot: dict[str, Any] | None,
    ) -> None:
        project_id = self._validate_project_id(project_id)
        context = ProjectContext(
            project_id,
            storage_path=str(self.base_path),
        )
        if snapshot is None:
            context.store.delete(project_id)
            return
        context.store.save(project_id, snapshot)

    def get_project(
        self,
        project_id: str,
    ):
        project_id = self._validate_project_id(project_id)

        return ProjectContext(
            project_id,
            storage_path=str(self.base_path),
        ).get_context()

    def list_projects(self):
        projects = []

        for file in self.base_path.glob("*.json"):
            projects.append(
                file.stem
            )

        return projects

    def delete_project(
        self,
        project_id: str,
    ):
        project_id = self._validate_project_id(project_id)

        path = (
            self.base_path /
            f"{project_id}.json"
        )

        if path.exists():
            path.unlink()
            return True

        return False

    def update_project(self, project_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        """Update editable project metadata without mutating project files."""
        project_id = self._validate_project_id(project_id)
        if not isinstance(updates, dict):
            raise ValueError("updates must be an object")
        allowed = {"name", "objective"}
        unknown = set(updates) - allowed
        if unknown:
            raise ValueError(f"unsupported project fields: {', '.join(sorted(unknown))}")
        if not updates:
            raise ValueError("at least one editable field is required")
        context = ProjectContext(project_id, storage_path=str(self.base_path))
        if not context.store.exists(project_id):
            raise FileNotFoundError("Project not found")
        for key, value in updates.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{key} must be a non-empty string")
            if len(value.strip()) > (200 if key == "name" else 10000):
                raise ValueError(f"{key} exceeds the allowed length")
        for key, value in updates.items():
            context.update_project(key, value.strip())
        return deepcopy(context.get_context())

    def exists(
        self,
        project_id: str,
    ):
        project_id = self._validate_project_id(project_id)

        return (
            self.base_path /
            f"{project_id}.json"
        ).exists()

    def load_control_plane(
        self,
        project_id: str,
    ) -> dict[str, Any] | None:
        snapshot = self.snapshot_project(project_id)
        if snapshot is None:
            return None
        control_plane = snapshot.get("project", {}).get("control_plane")
        if control_plane is None:
            return None
        return deepcopy(control_plane)

    def persist_control_plane(
        self,
        project_id: str,
        *,
        workspace_id: str,
        mission_id: str,
        objective: str,
        control_plane: dict[str, Any],
    ) -> dict[str, Any]:
        project_id = self._validate_project_id(project_id)
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if not isinstance(mission_id, str) or not mission_id.strip():
            raise ValueError("mission_id must not be empty")
        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("objective must not be empty")
        if not isinstance(control_plane, dict):
            raise ValueError("control_plane must be a dict")

        context = ProjectContext(project_id, storage_path=str(self.base_path))
        existing = context.get_context()
        project = existing.setdefault("project", {})
        existing_workspace = project.get("workspace_id")
        existing_mission = project.get("mission_id")
        if existing_workspace is not None and existing_workspace != workspace_id:
            raise ValueError("existing workspace identity conflicts")
        if existing_mission is not None and existing_mission != mission_id:
            raise ValueError("existing mission identity conflicts")
        project.update({
            "workspace_id": workspace_id,
            "mission_id": mission_id,
            "objective": objective,
            "control_plane": deepcopy(control_plane),
        })
        context._save()
        return deepcopy(existing)
