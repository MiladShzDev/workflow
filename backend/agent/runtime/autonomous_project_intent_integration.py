from __future__ import annotations

from dataclasses import dataclass

from agent.project.provider_project_planner import (
    AutonomousProjectProposal,
    ProviderBackedProjectPlanner,
)
from agent.project.project_control_plane_persistence import ProjectControlPlanePersistence
from agent.project.project_mission_initialization import ProjectMissionInitializationBoundary
from agent.workspace import WorkspaceManager


@dataclass(frozen=True, slots=True)
class AutonomousProjectIntentResult:
    handled: bool
    proposal: AutonomousProjectProposal | None = None
    bootstrap: object | None = None
    error: str | None = None


class AutonomousProjectIntentIntegrationBoundary:
    """Connect provider semantic planning to project bootstrap and execution."""

    _EXPLICIT_PREFIXES = ("mission:", "project:")

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        planner: ProviderBackedProjectPlanner,
        mission_initialization: ProjectMissionInitializationBoundary,
    ) -> None:
        self._workspace_manager = workspace_manager
        self._planner = planner
        self._mission_initialization = mission_initialization

    async def evaluate(
        self,
        *,
        request_id: str,
        task: str,
    ) -> AutonomousProjectIntentResult:
        normalized = task.strip()
        if not normalized.casefold().startswith(self._EXPLICIT_PREFIXES):
            return AutonomousProjectIntentResult(handled=False)

        workspace_path = (
            str(self._workspace_manager.get_workspace())
            if self._workspace_manager.has_selected_workspace()
            else None
        )
        workspace_id = f"workspace-{request_id[:12]}"
        try:
            proposal = await self._planner.plan(
                text=normalized,
                request_id=request_id,
                project_id=None,
                workspace_id=workspace_id,
                workspace_path=workspace_path,
            )
            bootstrap = self._mission_initialization.initialize(plan=proposal.project_plan)
            if not bootstrap.succeeded:
                return AutonomousProjectIntentResult(
                    handled=True,
                    proposal=proposal,
                    bootstrap=bootstrap,
                    error=bootstrap.failure_reason or "project bootstrap failed",
                )

            project_workspace = (
                self._workspace_manager.get_project_workspace_at(
                    bootstrap.workspace_path,
                    proposal.project.id,
                    proposal.project.workspace_id,
                )
                if bootstrap.workspace_path
                else self._workspace_manager.get_project_workspace(
                    proposal.project.id,
                    proposal.project.workspace_id,
                )
            )
            ProjectControlPlanePersistence.save(
                project_workspace,
                plan=proposal.project_plan,
                execution_model=proposal.execution_model,
            )
            return AutonomousProjectIntentResult(
                handled=True,
                proposal=proposal,
                bootstrap=bootstrap,
            )
        except Exception as exc:
            return AutonomousProjectIntentResult(
                handled=True,
                error=str(exc),
            )
