"""Deterministic structured mission-plan specification contracts.

This module deliberately performs no NLP, provider calls, persistence, or graph
construction. It only validates and normalizes explicit task specifications.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec


@dataclass(frozen=True, slots=True)
class MissionPlanSpecification:
    """Immutable, provider-independent ordered task specification."""

    tasks: tuple[PlannedTaskSpec, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        tasks = tuple(self.tasks)
        if not tasks:
            raise ValueError("mission_plan_specification.tasks must not be empty")
        if any(not isinstance(task, PlannedTaskSpec) for task in tasks):
            raise ValueError(
                "mission_plan_specification.tasks must contain PlannedTaskSpec instances"
            )
        ids = tuple(task.id for task in tasks)
        if len(set(ids)) != len(ids):
            raise ValueError("mission_plan_specification task ids must be unique")
        object.__setattr__(self, "tasks", tasks)


class MissionPlanSpecificationCompiler:
    """Pure compiler from explicit specification to ordered task specs."""

    @staticmethod
    def compile(
        *,
        request: ProjectPlanRequest,
        specification: MissionPlanSpecification,
    ) -> tuple[PlannedTaskSpec, ...]:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(specification, MissionPlanSpecification):
            raise ValueError("specification must be a MissionPlanSpecification")
        if len(specification.tasks) > request.max_tasks:
            raise ValueError("specification tasks exceed plan_request.max_tasks")
        # Return a new tuple while preserving exact order and task objects.
        return tuple(specification.tasks)
