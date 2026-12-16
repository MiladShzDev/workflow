from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionBoundary,
    SoftwareFactoryMissionE2ECompositionResult,
)
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionBoundary,
    SoftwareFactoryProjectCompletionAdmissionResult,
)
from agent.domain.software_factory_project_completion_finalization import (
    SoftwareFactoryProjectCompletionFinalizationBoundary,
    SoftwareFactoryProjectCompletionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryProjectE2ECompositionResult:
    """Immutable evidence envelope for one bounded project-level E2E composition."""

    mission_e2e: SoftwareFactoryMissionE2ECompositionResult
    admission: SoftwareFactoryProjectCompletionAdmissionResult | None
    finalization: SoftwareFactoryProjectCompletionResult | None

    def __post_init__(self) -> None:
        if not isinstance(self.mission_e2e, SoftwareFactoryMissionE2ECompositionResult):
            raise ValueError("mission_e2e must be a SoftwareFactoryMissionE2ECompositionResult")
        if (self.admission is None) != (self.finalization is None):
            raise ValueError(
                "admission and finalization must either both be present or both be absent"
            )
        if self.admission is None:
            return
        if not isinstance(self.admission, SoftwareFactoryProjectCompletionAdmissionResult):
            raise ValueError(
                "admission must be a SoftwareFactoryProjectCompletionAdmissionResult"
            )
        if not isinstance(self.finalization, SoftwareFactoryProjectCompletionResult):
            raise ValueError(
                "finalization must be a SoftwareFactoryProjectCompletionResult"
            )

        if self.admission.composition is not self.mission_e2e:
            raise ValueError("project admission must consume the exact Mission E2E result")
        if self.finalization.admission is not self.admission:
            raise ValueError("project finalization must consume the exact Project admission")

        if self.mission_e2e.mission is not self.mission_e2e.finalization.mission:
            raise ValueError("Mission E2E mission identity must remain internally consistent")
        if self.admission.mission is not self.mission_e2e.task_graph_result.bootstrap.run.mission:
            raise ValueError("project admission mission must remain bound to bootstrap evidence")
        if self.admission.project is not self.mission_e2e.task_graph_result.bootstrap.run.project:
            raise ValueError("project admission project must remain bound to bootstrap evidence")
        if self.admission.project_plan is not self.mission_e2e.task_graph_result.bootstrap.run.project_plan:
            raise ValueError(
                "project admission plan must remain bound to bootstrap evidence"
            )
        if self.finalization.project.id != self.admission.project.id:
            raise ValueError("finalized project identity must match admission")
        if self.finalization.project.name != self.admission.project.name:
            raise ValueError("finalized project name must match admission")
        if self.finalization.project.workspace_id != self.admission.project.workspace_id:
            raise ValueError("finalized project workspace identity must match admission")

    @property
    def mission(self) -> Mission:
        if self.admission is not None:
            return self.admission.mission
        return self.mission_e2e.mission

    @property
    def project(self) -> Project:
        if self.finalization is not None:
            return self.finalization.project
        return self.mission_e2e.project

    @property
    def admitted_project(self) -> Project:
        if self.admission is not None:
            return self.admission.project
        return self.mission_e2e.project

    @property
    def project_plan(self) -> ProjectPlan:
        return self.mission_e2e.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.mission_e2e.task_ids


class SoftwareFactoryProjectE2ECompositionBoundary:
    """Compose Mission E2E evidence and complete the Project only when eligible."""

    def __init__(
        self,
        *,
        mission_e2e: SoftwareFactoryMissionE2ECompositionBoundary,
        completion_admission: SoftwareFactoryProjectCompletionAdmissionBoundary | None = None,
        completion_finalization: SoftwareFactoryProjectCompletionFinalizationBoundary | None = None,
    ) -> None:
        self._mission_e2e = mission_e2e
        self._completion_admission = (
            completion_admission or SoftwareFactoryProjectCompletionAdmissionBoundary()
        )
        self._completion_finalization = (
            completion_finalization or SoftwareFactoryProjectCompletionFinalizationBoundary()
        )

    async def run_project(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> SoftwareFactoryProjectE2ECompositionResult:
        mission_e2e = await self._mission_e2e.run_mission(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_input_factory=task_input_factory,
        )
        if mission_e2e.admission is None:
            return SoftwareFactoryProjectE2ECompositionResult(
                mission_e2e=mission_e2e,
                admission=None,
                finalization=None,
            )
        admission = self._completion_admission.admit(
            composition=mission_e2e,
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
        finalization = self._completion_finalization.finalize(
            admission=admission,
        )
        return SoftwareFactoryProjectE2ECompositionResult(
            mission_e2e=mission_e2e,
            admission=admission,
            finalization=finalization,
        )
