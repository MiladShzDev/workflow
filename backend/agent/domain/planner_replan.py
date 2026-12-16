"""Bounded deterministic validation for explicit planner replan proposals."""

from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec


@dataclass(frozen=True, slots=True)
class ReplanProposal:
    """Immutable explicit replacement task specification."""

    attempt: int
    tasks: tuple[PlannedTaskSpec, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool):
            raise ValueError("replan_proposal.attempt must be an integer")
        tasks = tuple(self.tasks)
        if not tasks:
            raise ValueError("replan_proposal.tasks must not be empty")
        if any(not isinstance(task, PlannedTaskSpec) for task in tasks):
            raise ValueError(
                "replan_proposal.tasks must contain PlannedTaskSpec instances"
            )
        ids = tuple(task.id for task in tasks)
        if len(set(ids)) != len(ids):
            raise ValueError("replan_proposal task ids must be unique")
        object.__setattr__(self, "tasks", tasks)


class BoundedReplanValidator:
    """Pure policy and invariant validation for explicit replan proposals."""

    @staticmethod
    def validate(
        *,
        request: ProjectPlanRequest,
        current_plan: ProjectPlan,
        proposal: ReplanProposal,
    ) -> tuple[PlannedTaskSpec, ...]:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(current_plan, ProjectPlan):
            raise ValueError("current_plan must be a ProjectPlan")
        if not isinstance(proposal, ReplanProposal):
            raise ValueError("proposal must be a ReplanProposal")

        if (
            current_plan.mission.id != request.mission.id
            or current_plan.project.id != request.project.id
        ):
            raise ValueError("current_plan scope does not match request")

        policy = request.replan_policy
        if proposal.attempt < 1 or proposal.attempt > policy.max_attempts:
            raise ValueError("replan attempt exceeds replan_policy.max_attempts")

        if len(proposal.tasks) > request.max_tasks:
            raise ValueError("replan proposal exceeds plan_request.max_tasks")

        current_ids = set(current_plan.task_graph.task_ids)
        proposed_ids = {task.id for task in proposal.tasks}
        additions = proposed_ids - current_ids
        if len(additions) > policy.max_task_additions:
            raise ValueError(
                "replan proposal exceeds replan_policy.max_task_additions"
            )

        return tuple(proposal.tasks)
