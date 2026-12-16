"""Deterministic materialization boundary for semantic planner output.

This module composes the existing trust validator, specification compiler, and
ProjectPlanBuilder. It does not perform planning, provider calls, execution,
persistence, or Workspace mutation.
"""

from __future__ import annotations

from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.planner_builder import ProjectPlanBuilder
from agent.domain.planner_proposal import (
    SemanticPlannerProposal,
    SemanticPlannerProposalValidator,
)
from agent.domain.planner_specification import MissionPlanSpecificationCompiler


class SemanticPlannerMaterializer:
    """Pure, fail-closed composition of the Phase 13 planning boundaries."""

    @staticmethod
    def materialize(
        *,
        request: ProjectPlanRequest,
        proposal: SemanticPlannerProposal,
        plan_id: str,
    ) -> ProjectPlan:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(proposal, SemanticPlannerProposal):
            raise ValueError("proposal must be a SemanticPlannerProposal")
        if not isinstance(plan_id, str) or not plan_id.strip():
            raise ValueError("plan_id must not be empty")

        specification = SemanticPlannerProposalValidator.validate(
            request=request,
            proposal=proposal,
        )
        task_specs = MissionPlanSpecificationCompiler.compile(
            request=request,
            specification=specification,
        )
        return ProjectPlanBuilder.build(
            plan_id=plan_id,
            request=request,
            tasks=task_specs,
        )
