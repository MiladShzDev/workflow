"""Fail-closed materialization boundary for Phase 19 mission/project plans.

This boundary accepts only the already validated, structured IntelligenceProposal
and delegates TaskGraph construction to the canonical deterministic planner
materializer. It owns no planning, provider, execution, persistence, or
Workspace authority.
"""

from __future__ import annotations

from agent.domain.intelligence import IntelligenceProposal
from agent.domain.planner import ProjectPlan
from agent.domain.semantic_planner_materializer import SemanticPlannerMaterializer


class MissionProjectPlanMaterializationBoundary:
    """Materialize Mission/Project/ProjectPlan/TaskGraph evidence deterministically."""

    @staticmethod
    def materialize(*, proposal: IntelligenceProposal) -> ProjectPlan:
        if not isinstance(proposal, IntelligenceProposal):
            raise ValueError("proposal must be an IntelligenceProposal")

        plan = SemanticPlannerMaterializer.materialize(
            request=proposal.plan_request,
            proposal=proposal.planner_proposal,
            plan_id=proposal.plan_id,
        )

        if plan.mission is not proposal.mission:
            raise ValueError("materialized plan mission does not match proposal")
        if plan.project is not proposal.project:
            raise ValueError("materialized plan project does not match proposal")
        return plan
