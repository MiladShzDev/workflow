from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import SoftwareFactoryApplicationResult
from agent.runtime.software_factory_application_submission import (
    SoftwareFactoryApplicationSubmissionBoundary,
)


@dataclass(frozen=True, slots=True)
class ProjectIntentExecutionResult:
    """Bounded application execution evidence for an admitted ProjectPlan."""

    application: SoftwareFactoryApplicationResult

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.application.task_ids


class SoftwareFactoryProjectIntentExecutionBoundary:
    """Admit an Intelligence-produced ProjectPlan into the canonical application runtime.

    This boundary owns no planning, routing, provider selection, Action execution,
    Workspace mutation, or TaskGraph mutation. It only binds the already-admitted
    Mission/Project/ProjectPlan to the existing Software Factory submission seam.
    """

    def __init__(
        self,
        *,
        submission: SoftwareFactoryApplicationSubmissionBoundary,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> None:
        if not isinstance(
            submission,
            SoftwareFactoryApplicationSubmissionBoundary,
        ):
            raise ValueError(
                "submission must be a SoftwareFactoryApplicationSubmissionBoundary"
            )
        if not callable(task_input_factory):
            raise ValueError("task_input_factory must be callable")
        self._submission = submission
        self._task_input_factory = task_input_factory

    async def execute(
        self,
        *,
        request_id: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
    ) -> ProjectIntentExecutionResult:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        if not isinstance(mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")
        if project_plan.mission is not mission:
            raise ValueError("project_plan must reference the admitted Mission")
        if project_plan.project is not project:
            raise ValueError("project_plan must reference the admitted Project")

        application = await self._submission.submit_project(
            run_id_prefix=f"intent:{request_id}",
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_input_factory=self._task_input_factory,
        )
        return ProjectIntentExecutionResult(application=application)
