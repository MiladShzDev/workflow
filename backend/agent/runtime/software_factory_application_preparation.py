from __future__ import annotations

from typing import Mapping

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.runtime.software_factory_application_use_case import (
    SoftwareFactoryApplicationUseCaseInput,
)


class SoftwareFactoryApplicationPreparationBoundary:
    """Composes already-admitted domain evidence into canonical application input."""

    def prepare(
        self,
        *,
        run_id_prefix: str,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_inputs: Mapping[str, Mapping[str, object]],
    ) -> SoftwareFactoryApplicationUseCaseInput:
        if not isinstance(run_id_prefix, str) or not run_id_prefix.strip():
            raise ValueError("run_id_prefix must be a non-empty string")
        if not isinstance(mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")
        if mission.project_id != project.id:
            raise ValueError("mission.project_id must match project.id")
        if project_plan.mission is not mission:
            raise ValueError("project_plan must reference the exact Mission object")
        if project_plan.project is not project:
            raise ValueError("project_plan must reference the exact Project object")
        if not isinstance(task_inputs, Mapping):
            raise ValueError("task_inputs must be a mapping")

        expected_ids = set(project_plan.task_graph.task_ids)
        if set(task_inputs) != expected_ids:
            raise ValueError(
                "task_inputs must contain exactly the admitted TaskGraph task ids"
            )
        for task_id, inputs in task_inputs.items():
            if not isinstance(task_id, str) or not task_id.strip():
                raise ValueError("task_inputs keys must be non-empty strings")
            if not isinstance(inputs, Mapping):
                raise ValueError("each task_inputs value must be a mapping")

        return SoftwareFactoryApplicationUseCaseInput(
            run_id_prefix=run_id_prefix,
            mission=mission,
            project=project,
            project_plan=project_plan,
            task_inputs=task_inputs,
        )
