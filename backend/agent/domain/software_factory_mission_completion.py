from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryStage,
    SoftwareFactoryTerminalStatus,
)
from agent.domain.software_factory_taskgraph_e2e_composition import (
    SoftwareFactoryTaskGraphE2ECompositionResult,
)


@dataclass(frozen=True, slots=True)
class SoftwareFactoryMissionCompletionAdmissionResult:
    """Immutable evidence that a complete TaskGraph is admissible for mission completion."""

    task_graph_result: SoftwareFactoryTaskGraphE2ECompositionResult
    mission: Mission
    project: Project
    project_plan: ProjectPlan

    def __post_init__(self) -> None:
        if not isinstance(
            self.task_graph_result,
            SoftwareFactoryTaskGraphE2ECompositionResult,
        ):
            raise ValueError(
                "task_graph_result must be a SoftwareFactoryTaskGraphE2ECompositionResult"
            )
        if not isinstance(self.mission, Mission):
            raise ValueError("mission must be a Mission")
        if not isinstance(self.project, Project):
            raise ValueError("project must be a Project")
        if not isinstance(self.project_plan, ProjectPlan):
            raise ValueError("project_plan must be a ProjectPlan")

        bootstrap_run = self.task_graph_result.bootstrap.run
        if bootstrap_run.mission is not self.mission:
            raise ValueError("mission must be the bootstrapped Mission")
        if bootstrap_run.project is not self.project:
            raise ValueError("project must be the bootstrapped Project")
        if bootstrap_run.project_plan is not self.project_plan:
            raise ValueError("project_plan must be the bootstrapped ProjectPlan")

        graph = self.project_plan.task_graph
        if bootstrap_run.task_graph != graph:
            raise ValueError("bootstrap TaskGraph does not match project_plan")
        if graph.mission_id != self.mission.id:
            raise ValueError("task graph mission identity does not match mission")
        if graph.project_id != self.project.id:
            raise ValueError("task graph project identity does not match project")

        expected_ids = set(graph.task_ids)
        result_ids = tuple(result.task.id for result in self.task_graph_result.task_results)
        if len(result_ids) != len(set(result_ids)):
            raise ValueError("task graph result must not repeat tasks")
        if set(result_ids) != expected_ids:
            raise ValueError("mission completion requires a result for every graph task")
        if self.task_graph_result.completed_task_ids != frozenset(expected_ids):
            raise ValueError("mission completion requires every graph task to be completed")
        if self.task_graph_result.stopped_task_id is not None:
            raise ValueError("mission completion cannot follow a stopped task")
        if self.task_graph_result.stop_reason is not None:
            raise ValueError("mission completion cannot carry a stop reason")

        for task_result in self.task_graph_result.task_results:
            if task_result.task.mission_id != self.mission.id:
                raise ValueError("task result mission identity does not match mission")
            if task_result.task.project_id != self.project.id:
                raise ValueError("task result project identity does not match project")
            if task_result.run.mission is not self.mission:
                raise ValueError("task run must use the bootstrapped Mission")
            if task_result.run.project is not self.project:
                raise ValueError("task run must use the bootstrapped Project")
            if task_result.run.project_plan is not self.project_plan:
                raise ValueError("task run must use the bootstrapped ProjectPlan")
            if task_result.run.terminal_status is not SoftwareFactoryTerminalStatus.COMPLETED:
                raise ValueError("every task run must be terminal COMPLETED")
            if not task_result.run.stages:
                raise ValueError("completed task run must contain stages")
            final_stage = task_result.run.stages[-1]
            if final_stage.stage is not SoftwareFactoryStage.COMPLETION:
                raise ValueError("every completed task run must end with COMPLETION")
            if not final_stage.success:
                raise ValueError("every COMPLETION stage must be successful")
            if final_stage.task_id != task_result.task.id:
                raise ValueError("completion stage task identity does not match task")

    @property
    def task_ids(self) -> tuple[str, ...]:
        return self.task_graph_result.task_ids


class SoftwareFactoryMissionCompletionAdmissionBoundary:
    """Admit a fully completed TaskGraph without mutating mission/project state."""

    def admit(
        self,
        *,
        task_graph_result: SoftwareFactoryTaskGraphE2ECompositionResult,
        mission: Mission,
        project: Project,
        project_plan: ProjectPlan,
    ) -> SoftwareFactoryMissionCompletionAdmissionResult:
        return SoftwareFactoryMissionCompletionAdmissionResult(
            task_graph_result=task_graph_result,
            mission=mission,
            project=project,
            project_plan=project_plan,
        )
