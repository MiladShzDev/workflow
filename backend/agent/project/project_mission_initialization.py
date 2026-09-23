from __future__ import annotations

from agent.domain.intake import ProjectBootstrapRequest, ProjectBootstrapPlan
from agent.domain.planner import ProjectPlan
from agent.domain.project_lifecycle import ProjectLifecycleIdentity, ProjectLifecycleStage, ProjectLifecycleState
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrationResult, ProjectBootstrapIntegrator


class ProjectMissionInitializationBoundary:
    """Initialize an admitted project mission through canonical project authorities."""

    def __init__(self, bootstrap_integrator: ProjectBootstrapIntegrator) -> None:
        if not isinstance(bootstrap_integrator, ProjectBootstrapIntegrator):
            raise TypeError("bootstrap_integrator must be a ProjectBootstrapIntegrator")
        self._bootstrap_integrator = bootstrap_integrator

    def initialize(self, *, plan: ProjectPlan) -> ProjectBootstrapIntegrationResult:
        if not isinstance(plan, ProjectPlan):
            raise ValueError("plan must be a ProjectPlan")
        if plan.mission.project_id != plan.project.id:
            raise ValueError("mission/project identity relationship is invalid")
        if plan.task_graph.mission_id != plan.mission.id:
            raise ValueError("task graph mission identity is invalid")
        if plan.task_graph.project_id != plan.project.id:
            raise ValueError("task graph project identity is invalid")

        bootstrap_plan = ProjectBootstrapPlan(
            project=ProjectBootstrapRequest(
                project_id=plan.project.id,
                workspace_id=plan.project.workspace_id,
                name=plan.project.name,
                mission_id=plan.mission.id,
                objective=plan.mission.objective,
            ),
            create_workspace=False,
        )
        state = ProjectLifecycleState(
            identity=ProjectLifecycleIdentity(plan.project.id, plan.project.workspace_id),
            stage=ProjectLifecycleStage.PLANNED,
        )
        return self._bootstrap_integrator.initialize_project(bootstrap_plan, state)
