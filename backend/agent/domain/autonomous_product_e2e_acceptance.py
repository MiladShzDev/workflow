"""Phase 19 Batch 10 bounded autonomous product E2E acceptance composition."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan

from agent.domain.intelligence import (
    IntelligenceDecisionKind,
    IntelligenceRequest,
    IntelligenceBoundary,
)
from agent.domain.intelligence_local_runtime import DeterministicLocalIntelligenceRuntime
from agent.domain.intake import MissionIntakeRequest
from agent.domain.materialization import MissionProjectPlanMaterializationBoundary
from agent.domain.models import Task
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionBoundary,
    SoftwareFactoryMissionE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class AutonomousProductE2EAcceptanceResult:
    request: MissionIntakeRequest
    decision_kind: IntelligenceDecisionKind
    execution: SoftwareFactoryMissionE2ECompositionResult

    def __post_init__(self) -> None:
        if not isinstance(self.request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        if not isinstance(self.decision_kind, IntelligenceDecisionKind):
            raise ValueError("decision_kind must be an IntelligenceDecisionKind")
        if not isinstance(
            self.execution, SoftwareFactoryMissionE2ECompositionResult
        ):
            raise ValueError("execution must be a SoftwareFactoryMissionE2ECompositionResult")
        if self.decision_kind is not IntelligenceDecisionKind.PROPOSE:
            raise ValueError("accepted E2E result requires a PROPOSE decision")


class AutonomousProductE2EAcceptanceBoundary:
    """Compose Phase 19 upstream intelligence with the existing canonical E2E path.

    This boundary admits only a completed mission. It owns no provider selection,
    action execution, Workspace mutation, retry/replan execution, or persistence.
    """

    def __init__(
        self,
        *,
        intelligence: DeterministicLocalIntelligenceRuntime | None = None,
        materialization: MissionProjectPlanMaterializationBoundary | None = None,
        mission_execution_factory: Callable[[Mission, Project, ProjectPlan], SoftwareFactoryMissionE2ECompositionBoundary],
    ) -> None:
        if not callable(mission_execution_factory):
            raise ValueError("mission_execution_factory must be callable")
        self._intelligence = intelligence or DeterministicLocalIntelligenceRuntime()
        self._materialization = materialization or MissionProjectPlanMaterializationBoundary()
        self._mission_execution_factory = mission_execution_factory

    async def accept(
        self,
        *,
        request: MissionIntakeRequest,
        task_input_factory: Callable[[Task], Mapping[str, object]],
        run_id_prefix: str,
    ) -> AutonomousProductE2EAcceptanceResult:
        if not isinstance(request, MissionIntakeRequest):
            raise ValueError("request must be a MissionIntakeRequest")
        if not callable(task_input_factory):
            raise ValueError("task_input_factory must be callable")

        intelligence_request = IntelligenceRequest(
            request_id=request.request_id,
            intent=request,
        )
        decision = IntelligenceBoundary.decide(
            intelligence=self._intelligence,
            request=intelligence_request,
        )
        if decision.kind is not IntelligenceDecisionKind.PROPOSE:
            raise ValueError(f"intelligence did not propose: {decision.reason}")

        plan = self._materialization.materialize(proposal=decision.proposal)
        mission_execution = self._mission_execution_factory(plan.mission, plan.project, plan)
        if not isinstance(mission_execution, SoftwareFactoryMissionE2ECompositionBoundary):
            raise ValueError("mission_execution_factory must return a SoftwareFactoryMissionE2ECompositionBoundary")
        execution = await mission_execution.run_mission(
            run_id_prefix=run_id_prefix,
            mission=plan.mission,
            project=plan.project,
            project_plan=plan,
            task_input_factory=task_input_factory,
        )
        if execution.finalization is None:
            raise ValueError("autonomous product E2E did not reach terminal acceptance")
        return AutonomousProductE2EAcceptanceResult(
            request=request,
            decision_kind=decision.kind,
            execution=execution,
        )
