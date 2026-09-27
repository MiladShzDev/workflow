"""Deterministic local Intelligence runtime for Phase 19/20.

The runtime remains provider-independent and fail-closed. Phase 20 Slice 2.2
adds one bounded natural-language project workflow recognizer for the supported
Flutter + Android Studio counter workflow. It only materializes structured
Mission/Project/ProjectPlan evidence; execution remains owned by the existing
Software Factory and Action boundaries.
"""

from __future__ import annotations

import hashlib

from agent.domain.canonical_application_intent import CanonicalApplicationIntent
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
from agent.domain.project_workflow_intent import (
    DeterministicProjectWorkflowIntent,
    ProjectWorkflowIntent,
)


class DeterministicLocalIntelligenceRuntime:
    """Bounded local baseline for the Intelligence runtime seam."""

    def __init__(self) -> None:
        self._understanding = DeterministicIntentUnderstanding()
        self._project_workflow = DeterministicProjectWorkflowIntent()

    def decide(self, *, request: IntelligenceRequest) -> IntelligenceDecision:
        if not isinstance(request, IntelligenceRequest):
            raise ValueError("request must be an IntelligenceRequest")

        if request.application_intent is not None:
            return self._propose_canonical_application_intent(
                request=request,
                intent=request.application_intent,
            )

        project_intent = self._project_workflow.recognize(request.intent.text)
        if project_intent is not None:
            return self._propose_project_workflow(
                request=request,
                intent=project_intent,
            )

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

    def _propose_canonical_application_intent(
        self,
        *,
        request: IntelligenceRequest,
        intent: CanonicalApplicationIntent,
    ) -> IntelligenceDecision:
        suffix = self._suffix(request.request_id)
        mission_id = f"mission-nlu-{suffix}"
        project_id = f"project-nlu-{suffix}"
        workspace_id = f"workspace-nlu-{suffix}"

        criteria = intent.requirements
        if not criteria:
            return IntelligenceDecision(
                kind=IntelligenceDecisionKind.CLARIFY,
                reason="Canonical project intent requires at least one requirement.",
            )

        mission = Mission(
            id=mission_id,
            project_id=project_id,
            title=intent.project_name,
            objective=intent.goal,
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=project_id,
            name=intent.project_name,
            workspace_id=workspace_id,
        )
        operation_summary = "; ".join(
            operation["kind"]
            for operation in intent.operations
            if isinstance(operation, dict) and isinstance(operation.get("kind"), str)
        )
        description = intent.goal
        if operation_summary:
            description = f"{description} [operations: {operation_summary}]"
        if intent.constraints:
            description = f"{description} [constraints: {intent.constraints!r}]"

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
                    id=f"task-nlu-{suffix}",
                    title=intent.project_name,
                    description=description,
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
            plan_id=f"plan-nlu-{suffix}",
        )

    def _propose_project_workflow(
        self,
        *,
        request: IntelligenceRequest,
        intent: ProjectWorkflowIntent,
    ) -> IntelligenceDecision:
        suffix = self._suffix(request.request_id)
        mission_id = f"mission-project-{suffix}"
        project_id = f"project-project-{suffix}"
        workspace_id = f"workspace-project-{suffix}"

        criteria = (
            "Flutter project named counter is created in the admitted workspace.",
            "The Flutter project structure is verified before IDE launch.",
            "Android Studio opens the created Flutter project.",
            "The Flutter application is launched from the requested IDE workflow.",
            "The application reaches the requested running state.",
        )
        mission = Mission(
            id=mission_id,
            project_id=project_id,
            title="Flutter counter project",
            objective=(
                "Create a Flutter counter project, open it in Android Studio, "
                "and run the Flutter application."
            ),
            acceptance_criteria=criteria,
            status=MissionStatus.ACTIVE,
        )
        project = Project(
            id=project_id,
            name=intent.project_name,
            workspace_id=workspace_id,
        )

        tasks = (
            PlannedTaskSpec(
                id=f"task-create-{suffix}",
                title="Create Flutter project",
                description=(
                    "Create the Flutter project named counter using the "
                    "validated Flutter project bootstrap boundary."
                ),
                acceptance_criteria=(
                    "A Flutter project named counter exists in the admitted workspace.",
                ),
            ),
            PlannedTaskSpec(
                id=f"task-verify-{suffix}",
                title="Verify Flutter project",
                description=(
                    "Verify the created Flutter project structure and Flutter "
                    "toolchain readiness before opening the IDE."
                ),
                acceptance_criteria=(
                    "The Flutter project structure is present and valid.",
                ),
                depends_on=(f"task-create-{suffix}",),
            ),
            PlannedTaskSpec(
                id=f"task-open-ide-{suffix}",
                title="Open Android Studio",
                description=(
                    "Open the created Flutter project in Android Studio using "
                    "the validated IDE action boundary."
                ),
                acceptance_criteria=(
                    "Android Studio opens the created Flutter project.",
                ),
                depends_on=(f"task-verify-{suffix}",),
            ),
            PlannedTaskSpec(
                id=f"task-run-{suffix}",
                title="Run Flutter application",
                description=(
                    "Launch the Flutter application from the requested Android "
                    "Studio workflow."
                ),
                acceptance_criteria=(
                    "The Flutter application is launched successfully.",
                ),
                depends_on=(f"task-open-ide-{suffix}",),
            ),
            PlannedTaskSpec(
                id=f"task-verify-run-{suffix}",
                title="Verify application run",
                description=(
                    "Verify that the Flutter application reaches the requested "
                    "running state after launch."
                ),
                acceptance_criteria=(
                    "The Flutter application reaches the running state.",
                ),
                depends_on=(f"task-run-{suffix}",),
            ),
        )

        plan_request = ProjectPlanRequest(
            mission=mission,
            project=project,
            max_parallelism=1,
            max_tasks=len(tasks),
        )
        planner_proposal = SemanticPlannerProposal(
            mission_id=mission.id,
            project_id=project.id,
            tasks=tasks,
        )
        return self._proposal(
            request=request,
            mission=mission,
            project=project,
            plan_request=plan_request,
            planner_proposal=planner_proposal,
            plan_id=f"plan-project-{suffix}",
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
