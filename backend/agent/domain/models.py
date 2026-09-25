from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MissionStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProjectStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class TaskStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    return value


def _unique_texts(values: tuple[str, ...], field_name: str) -> tuple[str, ...]:
    if not isinstance(values, tuple):
        values = tuple(values)
    normalized = tuple(_required_text(value, field_name) for value in values)
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return normalized


@dataclass(frozen=True, slots=True)
class Project:
    id: str
    name: str
    workspace_id: str
    status: ProjectStatus = ProjectStatus.PLANNED

    def __post_init__(self) -> None:
        _required_text(self.id, "project.id")
        _required_text(self.name, "project.name")
        _required_text(self.workspace_id, "project.workspace_id")
        if not isinstance(self.status, ProjectStatus):
            raise ValueError("project.status must be a ProjectStatus")


@dataclass(frozen=True, slots=True)
class Mission:
    id: str
    project_id: str
    title: str
    objective: str
    acceptance_criteria: tuple[str, ...] = field(default_factory=tuple)
    status: MissionStatus = MissionStatus.DRAFT

    def __post_init__(self) -> None:
        _required_text(self.id, "mission.id")
        _required_text(self.project_id, "mission.project_id")
        _required_text(self.title, "mission.title")
        _required_text(self.objective, "mission.objective")
        criteria = _unique_texts(
            tuple(self.acceptance_criteria),
            "mission.acceptance_criteria",
        )
        if not criteria:
            raise ValueError("mission.acceptance_criteria must not be empty")
        object.__setattr__(self, "acceptance_criteria", criteria)
        if not isinstance(self.status, MissionStatus):
            raise ValueError("mission.status must be a MissionStatus")


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    mission_id: str
    project_id: str
    title: str
    description: str
    acceptance_criteria: tuple[str, ...]
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    status: TaskStatus = TaskStatus.PENDING
    required_capabilities: tuple[str, ...] = field(default_factory=lambda: ("coding",))
    modality: str = "text"

    def __post_init__(self) -> None:
        _required_text(self.id, "task.id")
        _required_text(self.mission_id, "task.mission_id")
        _required_text(self.project_id, "task.project_id")
        _required_text(self.title, "task.title")
        _required_text(self.description, "task.description")

        criteria = _unique_texts(
            tuple(self.acceptance_criteria),
            "task.acceptance_criteria",
        )
        if not criteria:
            raise ValueError("task.acceptance_criteria must not be empty")
        object.__setattr__(self, "acceptance_criteria", criteria)

        dependencies = _unique_texts(
            tuple(self.depends_on),
            "task.depends_on",
        )
        if self.id in dependencies:
            raise ValueError("task.depends_on must not contain the task itself")
        object.__setattr__(self, "depends_on", dependencies)

        capabilities = _unique_texts(tuple(self.required_capabilities), "task.required_capabilities")
        if not capabilities:
            raise ValueError("task.required_capabilities must not be empty")
        object.__setattr__(self, "required_capabilities", capabilities)
        _required_text(self.modality, "task.modality")
        if not isinstance(self.status, TaskStatus):
            raise ValueError("task.status must be a TaskStatus")

    def with_status(self, status: TaskStatus) -> "Task":
        if not isinstance(status, TaskStatus):
            raise ValueError("status must be a TaskStatus")
        return Task(
            id=self.id,
            mission_id=self.mission_id,
            project_id=self.project_id,
            title=self.title,
            description=self.description,
            acceptance_criteria=self.acceptance_criteria,
            depends_on=self.depends_on,
            status=status,
            required_capabilities=self.required_capabilities,
            modality=self.modality,
        )
