"""Provider-independent semantic planner orchestration boundary.

This module defines the typed boundary between a validated ProjectPlanRequest
and the untrusted SemanticPlannerProposal produced by a concrete planner.
No provider, transport, execution, persistence, or Workspace access is allowed.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_proposal import (
    SemanticPlannerProposal,
    SemanticPlannerProposalValidator,
)
from agent.domain.planner_specification import MissionPlanSpecification


@runtime_checkable
class SemanticPlanner(Protocol):
    """Provider-independent planner interface.

    Implementations may use an external reasoning/provider adapter, but must
    expose only this structured request/proposal boundary.
    """

    def plan(self, *, request: ProjectPlanRequest) -> SemanticPlannerProposal:
        """Return one bounded, untrusted proposal for the validated request."""
        ...


class SemanticPlannerBoundary:
    """Fail-closed orchestration boundary for semantic planner output."""

    @staticmethod
    def plan(
        *,
        planner: SemanticPlanner,
        request: ProjectPlanRequest,
    ) -> MissionPlanSpecification:
        if not isinstance(request, ProjectPlanRequest):
            raise ValueError("request must be a ProjectPlanRequest")
        if not isinstance(planner, SemanticPlanner):
            raise ValueError("planner must implement SemanticPlanner")

        proposal = planner.plan(request=request)
        if not isinstance(proposal, SemanticPlannerProposal):
            raise ValueError(
                "semantic planner must return a SemanticPlannerProposal"
            )

        return SemanticPlannerProposalValidator.validate(
            request=request,
            proposal=proposal,
        )
