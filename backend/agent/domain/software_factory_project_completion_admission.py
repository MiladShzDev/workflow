from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Mission, MissionStatus, Project, ProjectStatus
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_mission_e2e_composition import (
    SoftwareFactoryMissionE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryProjectCompletionAdmissionResult:
    """Immutable evidence that Mission E2E completion is admissible for a Project."""

    composition: SoftwareFactoryMissionE2ECompositionResult
    mission: Mission
    project: Project
    project_plan: ProjectPlan

    def __post_init__(self) -> None:
        if not isinstance(
            self.composition,
            SoftwareFactoryMissionE2ECompositionResult,
        ):
            raise ValueError(
                "composition must be a SoftwareFactoryMissionE2ECompositionResult"
            )
        if not isinstance(self.mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(self.project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")

        task_graph_result = self.composition.task_graph_result
        mission_admission = self.composition.admission
        mission_finalization = self.composition.finalization
        bootstrap_run = task_graph_result.bootstrap.run

        if mission_admission.task_graph_result is not task_graph_result:
            raise ValueError("composition admission must consume the exact TaskGraph result")
        if mission_admission.mission is not self.mission:
            raise ValueError("composition admission must use the exact Mission")
        if mission_admission.project is not self.project:
            raise ValueError("composition admission must use the exact Project")
        if mission_admission.project_plan is not self.project_plan:
            raise ValueError("composition admission must use the exact ProjectPlan")
        if mission_finalization.admission is not mission_admission:
            raise ValueError("composition finalization must consume the exact admission")
        if bootstrap_run.mission is not self.mission:
            raise ValueError("mission must be the bootstrapped Mission")
        if bootstrap_run.project is not self.project:
            raise ValueError("project must be the bootstrapped Project")
        if bootstrap_run.project_plan is not self.project_plan:
            raise ValueError("project_plan must be the bootstrapped ProjectPlan")

        if self.mission.project_id != self.project.id:
            raise ValueError("mission project identity does not match project")
        if self.project_plan.mission is not self.mission:
            raise ValueError("project_plan must use the exact Mission")
        if self.project_plan.project is not self.project:
            raise ValueError("project_plan must use the exact Project")
        if self.project_plan.task_graph != bootstrap_run.task_graph:
            raise ValueError("project_plan TaskGraph does not match bootstrap TaskGraph")
        if bootstrap_run.task_graph.mission_id != self.mission.id:
            raise ValueError("task graph mission identity does not match mission")
        if bootstrap_run.task_graph.project_id != self.project.id:
            raise ValueError("task graph project identity does not match project")

        if mission_finalization.mission.status is not MissionStatus.COMPLETED:
            raise ValueError("Project completion admission requires a completed Mission")
        if mission_finalization.mission.id != self.mission.id:
            raise ValueError("finalized mission identity does not match mission")
        if mission_finalization.mission.project_id != self.project.id:
            raise ValueError("finalized mission project identity does not match project")

        if self.composition.task_ids != mission_admission.task_ids:
            raise ValueError("Mission E2E task evidence must match mission admission")

        if self.project.status is ProjectStatus.ARCHIVED:
            raise ValueError("archived projects cannot be admitted for completion")

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.composition.task_ids


class SoftwareFactoryProjectCompletionAdmissionBoundary:
    """Admit complete Mission E2E evidence without mutating Project state."""

    def admit(
        self,
        *,
        composition: SoftwareFactoryMissionE2ECompositionResult,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
    ) -> SoftwareFactoryProjectCompletionAdmissionResult:
        return SoftwareFactoryProjectCompletionAdmissionResult(
            composition=composition,
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
