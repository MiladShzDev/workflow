from __future__ import annotations

from typing import Callable, Mapping

from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan


class SoftwareFactoryApplicationTaskInputBindingBoundary:
    """Bind each admitted TaskGraph task to canonical application runtime inputs."""

    def bind(
        self,
        *,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
        task_input_factory: Callable[[Task], Mapping[str, object]],
    ) -> Mapping[str, Mapping[str, object]]:
        if not isinstance(mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")
        if project_plan.mission is not mission:
            raise ValueError("project_plan must reference the exact Mission object")
        if project_plan.project is not project:
            raise ValueError("project_plan must reference the exact Project object")
        if not callable(task_input_factory):
            raise ValueError("task_input_factory must be callable")

        bound: dict[str, Mapping[str, object]] = {}
        for task_id in project_plan.task_graph.topological_order():
            task = project_plan.task_graph.get_task(task_id)
            if task is None:
                raise ValueError("TaskGraph order referenced an unknown task")

            inputs = task_input_factory(task)
            if not isinstance(inputs, Mapping):
                raise ValueError("task_input_factory must return a mapping")
            if "task" in inputs and inputs["task"] is not task:
                raise ValueError("task input must reference the admitted Task")
            if "mission" in inputs and inputs["mission"] is not mission:
                raise ValueError("mission input must reference the admitted Mission")
            if "project" in inputs and inputs["project"] is not project:
                raise ValueError("project input must reference the admitted Project")
            if "project_plan" in inputs and inputs["project_plan"] is not project_plan:
                raise ValueError(
                    "project_plan input must reference the admitted ProjectPlan"
                )
            bound[task.id] = inputs

        if set(bound) != set(project_plan.task_graph.task_ids):
            raise ValueError("bound inputs must cover exactly the admitted TaskGraph")
        return bound
