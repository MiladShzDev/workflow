"""Bounded trust boundary for future semantic planner output."""

from __future__ import annotations

from dataclasses import dataclass, field

from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_specification import MissionPlanSpecification


@dataclass(frozen=True, slots=True)
class SemanticPlannerProposal:
    """Immutable, untrusted structured output from a future semantic planner."""

    mission_id: str
    project_id: str
    tasks: tuple[PlannedTaskSpec, ...] = field(default_factory=tuple)
    architecture_rules: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.mission_id, str) or not self.mission_id.strip():
            raise ValueError("semantic_planner_proposal.mission_id must not be empty")
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("semantic_planner_proposal.project_id must not be empty")

        tasks = tuple(self.tasks)
        if not tasks:
            raise ValueError("semantic_planner_proposal.tasks must not be empty")
        if any(not isinstance(task, PlannedTaskSpec) for task in tasks):
            raise ValueError(
                "semantic_planner_proposal.tasks must contain PlannedTaskSpec instances"
            )
        ids = tuple(task.id for task in tasks)
        if len(set(ids)) != len(ids):
            raise ValueError("semantic_planner_proposal task ids must be unique")
        object.__setattr__(self, "tasks", tasks)

        rules = tuple(self.architecture_rules)
        if any(not isinstance(rule, str) or not rule.strip() for rule in rules):
            raise ValueError(
                "semantic_planner_proposal.architecture_rules must contain non-empty strings"
            )
        if len(set(rules)) != len(rules):
            raise ValueError(
                "semantic_planner_proposal.architecture_rules must not contain duplicates"
            )
        object.__setattr__(self, "architecture_rules", rules)


class SemanticPlannerProposalValidator:
    """Pure trust-boundary validation for semantic planner output."""

    @staticmethod
    def validate(
        *,
        request: ProjectPlanRequest,
        proposal: SemanticPlannerProposal,
    ) -> MissionPlanSpecification:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(proposal, SemanticPlannerProposal):
            raise ValueError("proposal must be a SemanticPlannerProposal")

        if proposal.mission_id != request.mission.id:
            raise ValueError("semantic planner proposal mission does not match request")
        if proposal.project_id != request.project.id:
            raise ValueError("semantic planner proposal project does not match request")

        if len(proposal.tasks) > request.max_tasks:
            raise ValueError("semantic planner proposal exceeds plan_request.max_tasks")

        if proposal.architecture_rules and proposal.architecture_rules != request.architecture_rules:
            raise ValueError(
                "semantic planner proposal architecture_rules do not match request"
            )

        return MissionPlanSpecification(tasks=tuple(proposal.tasks))
