from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Mission, MissionStatus
from agent.domain.software_factory_mission_completion import (
    SoftwareFactoryMissionCompletionAdmissionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryMissionCompletionResult:
    """Immutable mission-level terminal result produced from admitted completion evidence."""

    admission: SoftwareFactoryMissionCompletionAdmissionResult
    mission: Mission

    def __post_init__(self) -> None:
        if not isinstance(
            self.admission,
            SoftwareFactoryMissionCompletionAdmissionResult,
        ):
            raise ValueError(
                "admission must be a SoftwareFactoryMissionCompletionAdmissionResult"
            )
        if not isinstance(self.mission, Mission):
            raise ValueError("mission must be a Mission")
        if self.mission is not self.admission.mission and (
            self.mission.id != self.admission.mission.id
            or self.mission.project_id != self.admission.mission.project_id
        ):
            raise ValueError("mission identity does not match admission")

    @property
    def project(self):
        return self.admission.project

    @property
    def project_plan(self):
        return self.admission.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.admission.task_ids


class SoftwareFactoryMissionCompletionFinalizationBoundary:
    """Materialize mission completion without mutating project/lifecycle state."""

    def finalize(
        self,
        *,
        admission: SoftwareFactoryMissionCompletionAdmissionResult,
    ) -> SoftwareFactoryMissionCompletionResult:
        if not isinstance(
            admission,
            SoftwareFactoryMissionCompletionAdmissionResult,
        ):
            raise ValueError(
                "admission must be a SoftwareFactoryMissionCompletionAdmissionResult"
            )

        mission = admission.mission
        if mission.status is MissionStatus.COMPLETED:
            return SoftwareFactoryMissionCompletionResult(
                admission=admission,
                mission=mission,
            )
        if mission.status is not MissionStatus.ACTIVE:
            raise ValueError(
                "mission completion finalization requires an ACTIVE mission"
            )

        completed_mission = Mission(
            id=mission.id,
            project_id=mission.project_id,
            title=mission.title,
            objective=mission.objective,
            acceptance_criteria=mission.acceptance_criteria,
            status=MissionStatus.COMPLETED,
        )
        return SoftwareFactoryMissionCompletionResult(
            admission=admission,
            mission=completed_mission,
        )
