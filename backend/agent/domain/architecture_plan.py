from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.models import Project

MAX_ARCHITECTURE_PLAN_ITEMS = 32
MAX_ARCHITECTURE_PLAN_ITEM_CHARS = 400
MAX_TECHNOLOGY_SELECTIONS = 32
MAX_TECHNOLOGY_NAME_CHARS = 128
MAX_TECHNOLOGY_VERSION_CHARS = 64


def _required_text(value: str, field_name: str, *, max_chars: int | None = None) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name} must not be empty")
    if max_chars is not None and len(value) > max_chars:
        raise ValueError(f"{field_name} exceeds {max_chars} characters")
    return value


def _bounded_unique_texts(
    values: tuple[str, ...],
    *,
    field_name: str,
) -> tuple[str, ...]:
    values = tuple(values)
    if len(values) > MAX_ARCHITECTURE_PLAN_ITEMS:
        raise ValueError(f"{field_name} exceeds its maximum size")
    normalized = tuple(
        _required_text(
            value,
            field_name,
            max_chars=MAX_ARCHITECTURE_PLAN_ITEM_CHARS,
        )
        for value in values
    )
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{field_name} must not contain duplicates")
    return tuple(sorted(normalized))


@dataclass(frozen=True, slots=True)
class TechnologySelection:
    category: str
    name: str
    version: str | None = None

    def __post_init__(self) -> None:
        category = _required_text(self.category, "technology.category", max_chars=64)
        name = _required_text(
            self.name,
            "technology.name",
            max_chars=MAX_TECHNOLOGY_NAME_CHARS,
        )
        version = self.version
        if version is not None:
            version = _required_text(
                version,
                "technology.version",
                max_chars=MAX_TECHNOLOGY_VERSION_CHARS,
            )
        object.__setattr__(self, "category", category)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "version", version)


@dataclass(frozen=True, slots=True)
class ProjectArchitecturePlanRequest:
    project: Project
    technology_selections: tuple[TechnologySelection, ...]
    structure_constraints: tuple[str, ...] = field(default_factory=tuple)
    architecture_rules: tuple[str, ...] = field(default_factory=tuple)
    required_phases: tuple[str, ...] = field(default_factory=tuple)
    required_capabilities: tuple[str, ...] = field(default_factory=tuple)
    verification_expectations: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.project, Project):
            raise ValueError("architecture_plan.project must be a Project")

        technologies = tuple(self.technology_selections)
        # Non-software projects may have no technology selection; structure,
        # tools, capabilities and verification expectations remain the plan.
        if len(technologies) > MAX_TECHNOLOGY_SELECTIONS:
            raise ValueError(
                "architecture_plan.technology_selections exceeds its maximum size"
            )
        if any(not isinstance(item, TechnologySelection) for item in technologies):
            raise ValueError(
                "architecture_plan.technology_selections must contain TechnologySelection instances"
            )
        technology_keys = tuple(
            (item.category, item.name, item.version or "")
            for item in technologies
        )
        if len(set(technology_keys)) != len(technology_keys):
            raise ValueError(
                "architecture_plan.technology_selections must not contain duplicates"
            )
        object.__setattr__(
            self,
            "technology_selections",
            tuple(
                sorted(
                    technologies,
                    key=lambda item: (
                        item.category,
                        item.name,
                        item.version or "",
                    ),
                )
            ),
        )

        for field_name in (
            "structure_constraints",
            "architecture_rules",
            "required_phases",
            "required_capabilities",
            "verification_expectations",
        ):
            object.__setattr__(
                self,
                field_name,
                _bounded_unique_texts(
                    tuple(getattr(self, field_name)),
                    field_name=f"architecture_plan.{field_name}",
                ),
            )


@dataclass(frozen=True, slots=True)
class ProjectArchitecturePlan:
    plan_id: str
    project_id: str
    workspace_id: str
    technology_selections: tuple[TechnologySelection, ...]
    structure_constraints: tuple[str, ...] = field(default_factory=tuple)
    architecture_rules: tuple[str, ...] = field(default_factory=tuple)
    required_phases: tuple[str, ...] = field(default_factory=tuple)
    required_capabilities: tuple[str, ...] = field(default_factory=tuple)
    verification_expectations: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        _required_text(self.plan_id, "architecture_plan.plan_id", max_chars=128)
        _required_text(self.project_id, "architecture_plan.project_id", max_chars=128)
        _required_text(self.workspace_id, "architecture_plan.workspace_id", max_chars=128)

        request = ProjectArchitecturePlanRequest(
            project=Project(
                id=self.project_id,
                name="architecture-plan-validation",
                workspace_id=self.workspace_id,
            ),
            technology_selections=self.technology_selections,
            structure_constraints=self.structure_constraints,
            architecture_rules=self.architecture_rules,
            required_phases=self.required_phases,
            required_capabilities=self.required_capabilities,
            verification_expectations=self.verification_expectations,
        )
        for field_name in (
            "technology_selections",
            "structure_constraints",
            "architecture_rules",
            "required_phases",
            "required_capabilities",
            "verification_expectations",
        ):
            object.__setattr__(self, field_name, getattr(request, field_name))

    def matches_project(self, project: Project) -> bool:
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")
        return (
            self.project_id == project.id
            and self.workspace_id == project.workspace_id
        )


class ProjectArchitecturePlanBuilder:
    """Deterministic materialization of a bounded architecture plan."""

    @staticmethod
    def build(
        *,
        plan_id: str,
        request: ProjectArchitecturePlanRequest,
    ) -> ProjectArchitecturePlan:
        if not isinstance(request, ProjectArchitecturePlanRequest):
            raise ValueError("request must be a ProjectArchitecturePlanRequest")
        return ProjectArchitecturePlan(
            plan_id=plan_id,
            project_id=request.project.id,
            workspace_id=request.project.workspace_id,
            technology_selections=request.technology_selections,
            structure_constraints=request.structure_constraints,
            architecture_rules=request.architecture_rules,
            required_phases=request.required_phases,
            required_capabilities=request.required_capabilities,
            verification_expectations=request.verification_expectations,
        )
