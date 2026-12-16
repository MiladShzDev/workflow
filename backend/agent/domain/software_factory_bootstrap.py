from __future__ import annotations

from dataclasses import dataclass

from agent.domain.models import Mission, Project
from agent.domain.planner import ProjectPlan
from agent.domain.software_factory import (
    SoftwareFactoryRun, SoftwareFactoryStage, SoftwareFactoryStageResult,
)

@dataclass(frozen=True, slots=True)
class SoftwareFactoryBootstrapResult:
    """Immutable result of admitting Mission/Project/TaskGraph identity to a factory run."""
    run: SoftwareFactoryRun

    def __post_init__(self) -> None:
        if not isinstance(self.run, SoftwareFactoryRun):
            raise ValueError("run must be a SoftwareFactoryRun")
        expected = (SoftwareFactoryStage.MISSION, SoftwareFactoryStage.PROJECT, SoftwareFactoryStage.TASK_GRAPH)
        if tuple(stage.stage for stage in self.run.stages) != expected:
            raise ValueError("bootstrap run must contain exactly the initial factory stages")


class SoftwareFactoryBootstrapBoundary:
    """Create the initial factory evidence envelope without planning or execution."""
    def bootstrap(self, *, run_id: str, mission: Mission, project: Project, project_plan: ProjectPlan) -> SoftwareFactoryBootstrapResult:
        if not isinstance(mission, Mission): raise ValueError("mission must be a Mission")
        if not isinstance(project, Project): raise ValueError("project must be a Project")
        if not isinstance(project_plan, ProjectPlan): raise ValueError("project_plan must be a ProjectPlan")
        if mission.project_id != project.id: raise ValueError("mission.project_id must match project.id")
        if project_plan.mission.id != mission.id: raise ValueError("project_plan mission must match mission")
        if project_plan.project.id != project.id: raise ValueError("project_plan project must match project")
        run = SoftwareFactoryRun(run_id=run_id, mission=mission, project=project, project_plan=project_plan)
        for stage, reason in (
            (SoftwareFactoryStage.MISSION, "mission_admitted"),
            (SoftwareFactoryStage.PROJECT, "project_admitted"),
            (SoftwareFactoryStage.TASK_GRAPH, f"task_graph_admitted_count={len(project_plan.task_graph.task_ids)}"),
        ):
            run = run.append_stage(SoftwareFactoryStageResult(
                stage=stage, mission_id=mission.id, project_id=project.id, task_id=None, success=True, reason=reason
            ))
        return SoftwareFactoryBootstrapResult(run=run)
