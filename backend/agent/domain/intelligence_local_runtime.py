"""Deterministic local Intelligence runtime for Phase 19/20.

The runtime remains provider-independent and fail-closed. Phase 20 Slice 2.2
adds one bounded natural-language project workflow recognizer for the supported
Flutter + Android Studio counter workflow. It only materializes structured
Mission/Project/ProjectPlan evidence; execution remains owned by the existing
Software Factory and Action boundaries.
"""

from __future__ import annotations

import hashlib

from agent.domain.intake import IntakeKind
from agent.domain.intelligence import (
    IntelligenceDecision,
    IntelligenceDecisionKind,
    IntelligenceProposal,
    IntelligenceRequest,
)
from agent.domain.intent_understanding import (
    DeterministicIntentUnderstanding,
    IntentUnderstandingBoundary,
)
from agent.domain.models import Mission, MissionStatus, Project
from agent.domain.planner import ProjectPlanRequest
from agent.domain.planner_builder import PlannedTaskSpec
from agent.domain.planner_proposal import SemanticPlannerProposal


class DeterministicLocalIntelligenceRuntime:
    """Bounded local baseline for the Intelligence runtime seam."""

    def __init__(self) -> None:
        self._understanding = DeterministicIntentUnderstanding()

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        if not isinstance(request, IntelligenceRequest):
            raise ValueError("request must be an IntelligenceRequest")

        classification = IntentUnderstandingBoundary.understand(
            understanding=self._understanding,
            request=request.intent,
        )

        if classification.kind is not IntakeKind.MISSION:
            return IntelligenceDecision(
                kind=IntelligenceDecisionKind.CLARIFY,
                reason=(
                    "A fully explicit mission intent with acceptance criteria "
                    "is required by the deterministic local runtime."
                ),
            )

        criteria = classification.acceptance_criteria
        if not criteria:
            return IntelligenceDecision(
                kind=IntelligenceDecisionKind.CLARIFY,
                reason="Mission acceptance criteria are required.",
            )

        suffix = self._suffix(request.request_id)
        mission = Mission(
            id=f"mission-local-{suffix}",
            project_id=f"project-local-{suffix}",
            title=classification.title,
            objective=classification.normalized_objective,
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=mission.project_id,
            name=classification.title,
            workspace_id=f"workspace-local-{suffix}",
        )
        plan_request = ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=1,
        )
        planner_proposal = SemanticPlannerProposal(
            mission_id=mission.id,
            project_id=project.id,
            tasks=(
                PlannedTaskSpec(
                    id=f"task-local-{suffix}",
                    title=classification.title,
                    description=classification.normalized_objective,
                    acceptance_criteria=criteria,
                ),
            ),
        )

        return self._proposal(
            request=request,
            mission=mission,
            project=project,
            plan_request=plan_request,
            planner_proposal=planner_proposal,
            plan_id=f"plan-local-{suffix}",
        )

    @staticmethod
    def _proposal(
        *,
        request: IntelligenceRequest,
        mission: Mission,
        project: Project,
        plan_request: ProjectPlanRequest,
        planner_proposal: SemanticPlannerProposal,
        plan_id: str,
    ) -> IntelligenceDecision:
        return IntelligenceDecision(
            kind=IntelligenceDecisionKind.PROPOSE,
            proposal=IntelligenceProposal(
                request_id=request.request_id,
                mission=mission,
                project=project,
                plan_request=plan_request,
                planner_proposal=planner_proposal,
                plan_id=plan_id,
            ),
        )

    @staticmethod
    def _suffix(request_id: str) -> str:
        return hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:16]
