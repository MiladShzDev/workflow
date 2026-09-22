from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionBoundary,
    SoftwareFactoryMissionCompletionAdmissionResult,
)
from agent.domain.software_factory_mission_completion_finalization import (
    SoftwareFactoryMissionCompletionFinalizationBoundary,
    SoftwareFactoryMissionCompletionResult,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionBoundary,
    SoftwareFactoryTaskGraphE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryMissionE2ECompositionResult:
    """Immutable evidence envelope for one bounded mission-level E2E composition."""

    task_graph_result: SoftwareFactoryTaskGraphE2ECompositionResult
    admission: SoftwareFactoryMissionCompletionAdmissionResult | None
    finalization: SoftwareFactoryMissionCompletionResult | None

    def __post_init__(self) -> None:
        if not isinstance(
            self.task_graph_result,
            SoftwareFactoryTaskGraphE2ECompositionResult,
        ):
            raise ValueError(
                "task_graph_result must be a SoftwareFactoryTaskGraphE2ECompositionResult"
            )
        if (self.admission is None) != (self.finalization is None):
            raise ValueError(
                "admission and finalization must either both be present or both be absent"
            )
        if self.admission is None:
            return
        if not isinstance(
            self.admission,
            SoftwareFactoryMissionCompletionAdmissionResult,
        ):
            raise ValueError(
                "admission must be a SoftwareFactoryMissionCompletionAdmissionResult"
            )
        if not isinstance(
            self.finalization,
            SoftwareFactoryMissionCompletionResult,
        ):
            raise ValueError(
                "finalization must be a SoftwareFactoryMissionCompletionResult"
            )
        if self.admission.task_graph_result is not self.task_graph_result:
            raise ValueError("admission must consume the composed TaskGraph result")
        if self.finalization.admission is not self.admission:
            raise ValueError("finalization must consume the admitted completion evidence")
        if self.admission.mission is not self.task_graph_result.bootstrap.run.mission:
            raise ValueError("mission identity must remain bound to bootstrap evidence")
        if self.admission.project is not self.task_graph_result.bootstrap.run.project:
            raise ValueError("project identity must remain bound to bootstrap evidence")
        if self.admission.project_plan is not self.task_graph_result.bootstrap.run.project_plan:
            raise ValueError("project plan identity must remain bound to bootstrap evidence")

    @property
    def mission(self) -> Mission:
        if self.finalization is not None:
            return self.finalization.mission
        return self.task_graph_result.bootstrap.run.mission

    @property
    def project(self) -> Project:
        if self.admission is not None:
            return self.admission.project
        return self.task_graph_result.bootstrap.run.project

    @property
    def project_plan(self) -> ProjectPlan:
        if self.admission is not None:
            return self.admission.project_plan
        return self.task_graph_result.bootstrap.run.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.task_graph_result.task_ids


class SoftwareFactoryMissionE2ECompositionBoundary:
    """Compose TaskGraph execution and complete Mission admission/finalization when eligible."""

    def __init__(
        self,
        *,
        task_graph_execution: SoftwareFactoryTaskGraphE2ECompositionBoundary,
        completion_admission: SoftwareFactoryMissionCompletionAdmissionBoundary | None = None,
        completion_finalization: SoftwareFactoryMissionCompletionFinalizationBoundary | None = None,
    ) -> None:
        self._task_graph_execution = task_graph_execution
        self._completion_admission = (
            completion_admission or SoftwareFactoryMissionCompletionAdmissionBoundary()
        )
        self._completion_finalization = (
            completion_finalization or SoftwareFactoryMissionCompletionFinalizationBoundary()
        )

    async def run_mission(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> SoftwareFactoryMissionE2ECompositionResult:
        task_graph_result = await self._task_graph_execution.run_tasks(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_input_factory=task_input_factory,
        )
        if task_graph_result.stopped_task_id is not None:
            return SoftwareFactoryMissionE2ECompositionResult(
                task_graph_result=task_graph_result,
                admission=None,
                finalization=None,
            )
        admission = self._completion_admission.admit(
            task_graph_result=task_graph_result,
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
        finalization = self._completion_finalization.finalize(
            admission=admission,
        )
        return SoftwareFactoryMissionE2ECompositionResult(
            task_graph_result=task_graph_result,
            admission=admission,
            finalization=finalization,
        )
