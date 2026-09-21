from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Project, ProjectStatus
from agent.domain.software_factory_project_completion_admission import (
    SoftwareFactoryProjectCompletionAdmissionResult,
)

@dataclass(frozen=True, slots=True)
class SoftwareFactoryProjectCompletionResult:
    """Immutable project-level terminal result from admitted completion evidence."""
    admission: SoftwareFactoryProjectCompletionAdmissionResult
    project: Project

    def __post_init__(self) -> None:
        if not isinstance(self.admission, SoftwareFactoryProjectCompletionAdmissionResult):
            raise ValueError("admission must be a SoftwareFactoryProjectCompletionAdmissionResult")
        if not isinstance(self.project, Project):
            raise ValueError("project must be a Project")
        admitted_project = self.admission.project
        if self.project.id != admitted_project.id:
            raise ValueError("project identity does not match admission")
        if self.project.name != admitted_project.name:
            raise ValueError("project name does not match admission")
        if self.project.workspace_id != admitted_project.workspace_id:
            raise ValueError("project workspace identity does not match admission")
        if self.project.status is not ProjectStatus.COMPLETED:
            raise ValueError("project completion result requires COMPLETED status")

    @property
    def mission(self):
        return self.admission.mission

    @property
    def project_plan(self):
        return self.admission.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.admission.task_ids

class SoftwareFactoryProjectCompletionFinalizationBoundary:
    """Materialize project completion without mutating the admitted Project value."""
    def finalize(self, *, admission: SoftwareFactoryProjectCompletionAdmissionResult) -> SoftwareFactoryProjectCompletionResult:
        if not isinstance(admission, SoftwareFactoryProjectCompletionAdmissionResult):
            raise ValueError("admission must be a SoftwareFactoryProjectCompletionAdmissionResult")
        project = admission.project
        if project.status is ProjectStatus.COMPLETED:
            return SoftwareFactoryProjectCompletionResult(admission=admission, project=project)
        if project.status is ProjectStatus.ARCHIVED:
            raise ValueError("archived projects cannot be finalized as completed")
        if project.status not in (ProjectStatus.PLANNED, ProjectStatus.ACTIVE):
            raise ValueError("project completion finalization requires a PLANNED or ACTIVE project")
        completed_project = Project(
            id=project.id,
            name=project.name,
            workspace_id=project.workspace_id,
            status=ProjectStatus.COMPLETED,
        )
        return SoftwareFactoryProjectCompletionResult(
            admission=admission,
            project=completed_project,
        )
