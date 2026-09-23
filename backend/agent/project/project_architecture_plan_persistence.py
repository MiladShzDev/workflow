from __future__ import annotations

import json
from pathlib import Path

from agent.domain.architecture_plan import ProjectArchitecturePlan, TechnologySelection
from agent.workspace import ProjectWorkspace


class ProjectArchitecturePlanPersistence:
    """Durable planning-only storage inside a first-class project workspace."""

    FILENAME = "architecture-plan.json"

    @classmethod
    def path_for(cls, workspace: ProjectWorkspace) -> Path:
        cls._validate_workspace(workspace)
        return workspace.planning_path / cls.FILENAME

    @classmethod
    def save(cls, workspace: ProjectWorkspace, plan: ProjectArchitecturePlan) -> Path:
        cls._validate_workspace(workspace)
        if not isinstance(plan, ProjectArchitecturePlan):
            raise ValueError("plan must be a ProjectArchitecturePlan")
        if (
            plan.project_id != workspace.project_id
            or plan.workspace_id != workspace.workspace_id
        ):
            raise ValueError("architecture plan does not match project workspace identity")

        path = cls.path_for(workspace)
        if path.is_symlink():
            raise ValueError("architecture plan file cannot be a symlink")
        payload = {
            "schema_version": 1,
            "plan": {
                "plan_id": plan.plan_id,
                "project_id": plan.project_id,
                "workspace_id": plan.workspace_id,
                "technology_selections": [
                    {
                        "category": item.category,
                        "name": item.name,
                        "version": item.version,
                    }
                    for item in plan.technology_selections
                ],
                "structure_constraints": list(plan.structure_constraints),
                "architecture_rules": list(plan.architecture_rules),
                "required_phases": list(plan.required_phases),
                "required_capabilities": list(plan.required_capabilities),
                "verification_expectations": list(plan.verification_expectations),
            },
        }
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, workspace: ProjectWorkspace) -> ProjectArchitecturePlan:
        cls._validate_workspace(workspace)
        path = cls.path_for(workspace)
        if path.is_symlink():
            raise ValueError("architecture plan file cannot be a symlink")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if payload.get("schema_version") != 1:
                raise ValueError("unsupported architecture plan schema")
            plan = payload["plan"]
            technologies = tuple(
                TechnologySelection(
                    category=item["category"],
                    name=item["name"],
                    version=item.get("version"),
                )
                for item in plan["technology_selections"]
            )
            result = ProjectArchitecturePlan(
                plan_id=plan["plan_id"],
                project_id=plan["project_id"],
                workspace_id=plan["workspace_id"],
                technology_selections=technologies,
                structure_constraints=tuple(plan["structure_constraints"]),
                architecture_rules=tuple(plan["architecture_rules"]),
                required_phases=tuple(plan["required_phases"]),
                required_capabilities=tuple(plan["required_capabilities"]),
                verification_expectations=tuple(plan["verification_expectations"]),
            )
            if (
                result.project_id != workspace.project_id
                or result.workspace_id != workspace.workspace_id
            ):
                raise ValueError("persisted architecture plan identity mismatch")
            return result
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("architecture plan persistence is invalid") from exc

    @staticmethod
    def _validate_workspace(workspace: ProjectWorkspace) -> None:
        if not isinstance(workspace, ProjectWorkspace):
            raise ValueError("workspace must be a ProjectWorkspace")
        if workspace.root_path.is_symlink():
            raise ValueError("project workspace cannot be a symlink")
        try:
            workspace.planning_path.relative_to(workspace.root_path)
        except ValueError as exc:
            raise ValueError("project planning path is outside workspace") from exc
        if workspace.planning_path.is_symlink():
            raise ValueError("project planning path cannot be a symlink")
        if not workspace.planning_path.exists():
            raise FileNotFoundError("project planning path does not exist")
        if not workspace.planning_path.is_dir():
            raise NotADirectoryError("project planning path is not a directory")
