from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_runtime import (
    SoftwareFactoryRuntimeBoundary,
    SoftwareFactoryRuntimeResult,
)

@dataclass(frozen=True, slots=True)
class SoftwareFactoryApplicationRequest:
    run_id_prefix: str
    mission: Mission
    project: Project
    project_plan: ProjectPlan
    task_inputs: Mapping[str, Mapping[str, object]]

    def __post_init__(self) -> None:
        if not isinstance(self.run_id_prefix, str) or not self.run_id_prefix.strip():
            raise ValueError('run_id_prefix must be a non-empty string')
        if not isinstance(self.mission, Mission):
            raise ValueError('mission must be a Mission')
        if not isinstance(self.project, Project):
            raise ValueError('project must be a Project')
        if not isinstance(self.project_plan, ProjectPlan):
            raise ValueError('project_plan must be a ProjectPlan')
        if self.mission.project_id != self.project.id:
            raise ValueError('mission.project_id must match project.id')
        if self.project_plan.mission is not self.mission:
            raise ValueError('project_plan must reference the exact Mission object')
        if self.project_plan.project is not self.project:
            raise ValueError('project_plan must reference the exact Project object')
        if not isinstance(self.task_inputs, Mapping):
            raise ValueError('task_inputs must be a mapping')
        expected_ids = set(self.project_plan.task_graph.task_ids)
        if set(self.task_inputs) != expected_ids:
            raise ValueError('task_inputs must contain exactly the admitted TaskGraph task ids')
        for task_id, inputs in self.task_inputs.items():
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError('task_inputs keys must be non-empty strings')
            if not isinstance(inputs, Mapping):
                raise ValueError('each task_inputs value must be a mapping')

    def inputs_for(self, task: Task) -> Mapping[str, object]:
        if not isinstance(task, Task):
            raise ValueError('task must be a Task')
        if task.mission_id != self.mission.id or task.project_id != self.project.id:
            raise ValueError('task identity must match the admitted Mission and Project')
        if self.project_plan.task_graph.get_task(task.id) is not task:
            raise ValueError('task must be the exact admitted TaskGraph object')
        return self.task_inputs[task.id]

@dataclass(frozen=True, slots=True)
class SoftwareFactoryApplicationResult:
    runtime: SoftwareFactoryRuntimeResult

    def __post_init__(self) -> None:
        if not isinstance(self.runtime, SoftwareFactoryRuntimeResult):
            raise ValueError('runtime must be a SoftwareFactoryRuntimeResult')

    @property
    def composition(self):
        return self.runtime.composition

    @property
    def mission(self) -> Mission:
        return self.runtime.mission

    @property
    def project(self) -> Project:
        return self.runtime.project

    @property
    def admitted_project(self) -> Project:
        return self.runtime.admitted_project

    @property
    def project_plan(self) -> ProjectPlan:
        return self.runtime.project_plan

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.runtime.task_ids

class SoftwareFactoryApplicationIntegrationBoundary:
    def __init__(self, *, runtime: SoftwareFactoryRuntimeBoundary) -> None:
        if not isinstance(runtime, SoftwareFactoryRuntimeBoundary):
            raise ValueError('runtime must be a SoftwareFactoryRuntimeBoundary')
        self._runtime = runtime

    async def run(self, request: SoftwareFactoryApplicationRequest) -> SoftwareFactoryApplicationResult:
        if not isinstance(request, SoftwareFactoryApplicationRequest):
            raise ValueError('request must be a SoftwareFactoryApplicationRequest')
        runtime_result = await self._runtime.run_project(
            run_id_prefix=request.run_id_prefix,
            mission=request.mission,
            project=request.project,
            project_plan=request.project_plan,
            task_input_factory=request.inputs_for,
        )
        return SoftwareFactoryApplicationResult(runtime=runtime_result)


class SoftwareFactoryApplicationEntryPoint:
    """Small application-facing entry point over the canonical application boundary."""

    def __init__(
        self,
        *,
        application: SoftwareFactoryApplicationIntegrationBoundary,
    ) -> None:
        if not isinstance(
            application,
            SoftwareFactoryApplicationIntegrationBoundary,
        ):
            raise ValueError(
                "application must be a SoftwareFactoryApplicationIntegrationBoundary"
            )
        self._application = application

    async def run(
        self,
        request: SoftwareFactoryApplicationRequest,
    ) -> SoftwareFactoryApplicationResult:
        if not isinstance(request, SoftwareFactoryApplicationRequest):
            raise ValueError(
                "request must be a SoftwareFactoryApplicationRequest"
            )
        return await self._application.run(request)
