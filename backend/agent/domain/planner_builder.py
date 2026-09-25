from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.models import Task
from agent.domain.planner import ProjectPlan, ProjectPlanRequest


@dataclass(frozen=True, slots=True)
class PlannedTaskSpec:
    id: str
    title: str
    description: str
    acceptance_criteria: tuple[str, ...]
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    required_capabilities: tuple[str, ...] = field(default_factory=lambda: ("coding",))
    modality: str = "text"

    def __post_init__(self) -> None:
        for field_name, value in (("id", self.id), ("title", self.title), ("description", self.description)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"planned_task.{field_name} must not be empty")
        if not isinstance(self.acceptance_criteria, tuple):
            object.__setattr__(self, "acceptance_criteria", tuple(self.acceptance_criteria))
        if not self.acceptance_criteria:
            raise ValueError("planned_task.acceptance_criteria must not be empty")
        if not isinstance(self.depends_on, tuple):
            object.__setattr__(self, "depends_on", tuple(self.depends_on))
        if not isinstance(self.required_capabilities, tuple):
            object.__setattr__(self, "required_capabilities", tuple(self.required_capabilities))
        if not self.required_capabilities:
            raise ValueError("planned_task.required_capabilities must not be empty")
        if not isinstance(self.modality, str) or not self.modality.strip():
            raise ValueError("planned_task.modality must not be empty")


class ProjectPlanBuilder:
    """Pure deterministic materialization of a bounded ProjectPlan."""

    @staticmethod
    def build(*, plan_id: str, request: ProjectPlanRequest, tasks: tuple[PlannedTaskSpec, ...] | list[PlannedTaskSpec]) -> ProjectPlan:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(plan_id, str) or not plan_id.strip():
            raise ValueError("plan_id must not be empty")
        task_specs = tuple(tasks)
        if not task_specs:
            raise ValueError("tasks must not be empty")
        if len(task_specs) > request.max_tasks:
            raise ValueError("tasks exceed plan_request.max_tasks")

        seen_ids: set[str] = set()
        materialized: list[Task] = []
        for spec in task_specs:
            if not isinstance(spec, PlannedTaskSpec):
                raise ValueError("tasks must contain PlannedTaskSpec instances")
            if spec.id in seen_ids:
                raise ValueError("planned task ids must be unique")
            seen_ids.add(spec.id)
            materialized.append(Task(
                id=spec.id, mission_id=request.mission.id, project_id=request.project.id,
                title=spec.title, description=spec.description,
                acceptance_criteria=spec.acceptance_criteria, depends_on=spec.depends_on,
                required_capabilities=spec.required_capabilities, modality=spec.modality,
            ))

        if request.max_parallelism > len(materialized):
            raise ValueError("plan_request.max_parallelism cannot exceed materialized task count")

        return ProjectPlan.from_tasks(
            plan_id=plan_id, mission=request.mission, project=request.project,
            tasks=tuple(materialized), architecture_rules=request.architecture_rules,
            architecture_plan=request.architecture_plan,
            max_parallelism=request.max_parallelism, max_tasks=request.max_tasks,
            max_dependencies_per_task=request.max_dependencies_per_task,
            replan_policy=request.replan_policy,
        )
