"""Deterministic local Intelligence runtime for Phase 19 Batch 9.

This implementation is intentionally model/provider-free. It converts explicit,
bounded mission intent into the existing immutable IntelligenceDecision /
IntelligenceProposal contracts and asks for clarification when the existing
intent-understanding boundary cannot establish a sufficiently explicit mission.

No Workspace, provider, credential, routing, scheduling, execution, or
persistence authority is exposed.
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
    """Bounded local baseline for the Phase 19 Intelligence runtime seam."""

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

        suffix = hashlib.sha256(request.request_id.encode("utf-8")).hexdigest()[:16]
        mission_id = f"mission-local-{suffix}"
        project_id = f"project-local-{suffix}"
        plan_id = f"plan-local-{suffix}"
        task_id = f"task-local-{suffix}"
        workspace_id = f"workspace-local-{suffix}"

        mission = Mission(
            id=mission_id,
            project_id=project_id,
            title=classification.title,
            objective=classification.normalized_objective,
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=project_id,
            name=classification.title,
            workspace_id=workspace_id,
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
                    id=task_id,
                    title=classification.title,
                    description=classification.normalized_objective,
                    acceptance_criteria=criteria,
                ),
            ),
        )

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
