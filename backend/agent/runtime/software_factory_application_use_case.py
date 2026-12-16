from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application import (
    SoftwareFactoryApplicationRequest,
    SoftwareFactoryApplicationResult,
)
from agent.runtime.software_factory_application_caller import SoftwareFactoryApplicationCaller


@dataclass(frozen=True, slots=True)
class SoftwareFactoryApplicationUseCaseInput:
    """Application-level inputs used to construct the canonical execution request."""

    run_id_prefix: str
    mission: Mission
    project: Project
    project_plan: ProjectPlan
    task_inputs: Mapping[str, Mapping[str, object]]

    def __post_init__(self) -> None:
        if not isinstance(self.run_id_prefix, str) or not self.run_id_prefix.strip():
            raise ValueError("run_id_prefix must be a non-empty string")
        if not isinstance(self.mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(self.project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")
        if self.mission.project_id != self.project.id:
            raise ValueError("mission.project_id must match project.id")
        if self.project_plan.mission is not self.mission:
            raise ValueError("project_plan must reference the exact Mission object")
        if self.project_plan.project is not self.project:
            raise ValueError("project_plan must reference the exact Project object")
        if not isinstance(self.task_inputs, Mapping):
            raise ValueError("task_inputs must be a mapping")
        expected_ids = set(self.project_plan.task_graph.task_ids)
        if set(self.task_inputs) != expected_ids:
            raise ValueError("task_inputs must contain exactly the admitted TaskGraph task ids")
        for task_id, inputs in self.task_inputs.items():
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("task_inputs keys must be non-empty strings")
            if not isinstance(inputs, Mapping):
                raise ValueError("each task_inputs value must be a mapping")

    def to_request(self) -> SoftwareFactoryApplicationRequest:
        return SoftwareFactoryApplicationRequest(
            run_id_prefix=self.run_id_prefix,
            mission=self.mission,
            project=self.project,
            project_plan=self.project_plan,
            task_inputs=self.task_inputs,
        )


class SoftwareFactoryApplicationUseCase:
    """Constructs the canonical application request and delegates execution once."""

    def __init__(self, *, caller: SoftwareFactoryApplicationCaller) -> None:
        if not isinstance(caller, SoftwareFactoryApplicationCaller):
            raise ValueError("caller must be a SoftwareFactoryApplicationCaller")
        self._caller = caller

    async def run(self, inputs: SoftwareFactoryApplicationUseCaseInput) -> SoftwareFactoryApplicationResult:
        if not isinstance(inputs, SoftwareFactoryApplicationUseCaseInput):
            raise ValueError("inputs must be a SoftwareFactoryApplicationUseCaseInput")
        request = inputs.to_request()
        return await self._caller.run(request)
