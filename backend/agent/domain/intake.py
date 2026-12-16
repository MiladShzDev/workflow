from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

MAX_INTAKE_TEXT_CHARS = 8000
MAX_TITLE_CHARS = 200
MAX_OBJECTIVE_CHARS = 4000
MAX_ACCEPTANCE_CRITERIA = 32
MAX_ACCEPTANCE_CRITERION_CHARS = 500
MAX_PROJECT_NAME_CHARS = 200

def _text(value: str, field_name: str, max_chars: int) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if len(value) > max_chars:
        raise ValueError(f"{field_name} exceeds {max_chars} characters")
    return value

def _unique_bounded_texts(values, field_name, max_items, max_chars):
    values = tuple(values)
    if len(values) > max_items:
        raise ValueError(f"{field_name} exceeds {max_items} items")
    normalized = tuple(_text(value, field_name, max_chars) for value in values)
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return normalized

class IntakeKind(str, Enum):
    TASK = "task"
    PROJECT = "project"
    MISSION = "mission"
    AMBIGUOUS = "ambiguous"

@dataclass(frozen=True, slots=True)
class MissionIntakeRequest:
    request_id: str
    text: str
    locale: str | None = None

    def __post_init__(self):
        _text(self.request_id, "intake.request_id", 200)
        _text(self.text, "intake.text", MAX_INTAKE_TEXT_CHARS)
        if self.locale is not None:
            _text(self.locale, "intake.locale", 32)

@dataclass(frozen=True, slots=True)
class MissionIntakeClassification:
    request_id: str
    kind: IntakeKind
    confidence: float
    normalized_objective: str
    title: str
    acceptance_criteria: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self):
        _text(self.request_id, "classification.request_id", 200)
        if not isinstance(self.kind, IntakeKind):
            raise ValueError("classification.kind must be an IntakeKind")
        if not isinstance(self.confidence, (int, float)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("classification.confidence must be between 0 and 1")
        _text(self.normalized_objective, "classification.normalized_objective", MAX_OBJECTIVE_CHARS)
        _text(self.title, "classification.title", MAX_TITLE_CHARS)
        criteria = _unique_bounded_texts(
            self.acceptance_criteria,
            "classification.acceptance_criteria",
            MAX_ACCEPTANCE_CRITERIA,
            MAX_ACCEPTANCE_CRITERION_CHARS,
        )
        if self.kind in (IntakeKind.MISSION, IntakeKind.PROJECT) and not criteria:
            raise ValueError("project/mission classification requires acceptance criteria")
        object.__setattr__(self, "acceptance_criteria", criteria)

@dataclass(frozen=True, slots=True)
class ProjectBootstrapRequest:
    project_id: str
    workspace_id: str
    name: str
    mission_id: str
    objective: str

    def __post_init__(self):
        _text(self.project_id, "bootstrap.project_id", 200)
        _text(self.workspace_id, "bootstrap.workspace_id", 200)
        _text(self.name, "bootstrap.name", MAX_PROJECT_NAME_CHARS)
        _text(self.mission_id, "bootstrap.mission_id", 200)
        _text(self.objective, "bootstrap.objective", MAX_OBJECTIVE_CHARS)

@dataclass(frozen=True, slots=True)
class ProjectBootstrapPlan:
    project: ProjectBootstrapRequest
    create_workspace: bool = False

    def __post_init__(self):
        if not isinstance(self.project, ProjectBootstrapRequest):
            raise ValueError("bootstrap.project must be a ProjectBootstrapRequest")
        if not isinstance(self.create_workspace, bool):
            raise ValueError("bootstrap.create_workspace must be a bool")

    @property
    def requires_workspace_creation(self) -> bool:
        return self.create_workspace
