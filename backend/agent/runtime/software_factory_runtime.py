from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory_project_e2e_composition import (
    SoftwareFactoryProjectE2ECompositionBoundary,
    SoftwareFactoryProjectE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryRuntimeResult:
    """Immutable runtime evidence for one admitted project E2E execution."""

    composition: SoftwareFactoryProjectE2ECompositionResult

    def __post_init__(self) -> None:
        if not isinstance(
            self.composition,
            SoftwareFactoryProjectE2ECompositionResult,
        ):
            raise ValueError(
                "composition must be a SoftwareFactoryProjectE2ECompositionResult"
            )

    @property
    def mission(self) -> Mission:
        return self.composition.mission

    @property
    def project(self) -> Project:
        return self.composition.project

    @property
    def admitted_project(self) -> Project:
        return self.composition.admitted_project

    @property
    def project_plan(self) -> ProjectPlan:
        return self.composition.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.composition.task_ids


class SoftwareFactoryRuntimeBoundary:
    """Expose the existing project E2E composition to an application runtime.

    This adapter owns no planning, routing, execution, verification, recovery,
    artifact, completion, scheduling, persistence, or Workspace authority.
    """

    def __init__(
        self,
        *,
        project_e2e: SoftwareFactoryProjectE2ECompositionBoundary | None = None,
        project_e2e_factory: Callable[..., SoftwareFactoryProjectE2ECompositionBoundary] | None = None,
    ) -> None:
        if (project_e2e is None) == (project_e2e_factory is None):
            raise ValueError(
                "exactly one of project_e2e or project_e2e_factory must be supplied"
            )
        if project_e2e is not None and not isinstance(
            project_e2e,
            SoftwareFactoryProjectE2ECompositionBoundary,
        ):
            raise ValueError(
                "project_e2e must be a SoftwareFactoryProjectE2ECompositionBoundary"
            )
        if project_e2e_factory is not None and not callable(project_e2e_factory):
            raise ValueError("project_e2e_factory must be callable")
        self._project_e2e = project_e2e
        self._project_e2e_factory = project_e2e_factory

    async def run_project(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> SoftwareFactoryRuntimeResult:
        if not isinstance(run_id_prefix, str) or not run_id_prefix.strip():
            raise ValueError("run_id_prefix must be a non-empty string")
        if not isinstance(mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")
        if not callable(task_input_factory):
            raise ValueError("task_input_factory must be callable")

        project_e2e = (
            self._project_e2e
            if self._project_e2e is not None
            else self._project_e2e_factory(
                mission=mission,
                project=project,
                project_plan=project_plan,
            )
        )
        if not isinstance(
            project_e2e,
            SoftwareFactoryProjectE2ECompositionBoundary,
        ):
            raise ValueError(
                "project_e2e_factory must return a SoftwareFactoryProjectE2ECompositionBoundary"
            )
        composition = await project_e2e.run_project(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_input_factory=task_input_factory,
        )
        return SoftwareFactoryRuntimeResult(composition=composition)
