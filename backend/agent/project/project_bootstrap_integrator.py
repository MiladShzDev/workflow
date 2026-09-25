from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from agent.domain.intake import ProjectBootstrapPlan
from agent.domain.project_lifecycle import ProjectLifecycleStage, ProjectLifecycleState
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_manager import ProjectManager
from agent.workspace import WorkspaceManager


@dataclass(frozen=True, slots=True)
class ProjectBootstrapIntegrationResult:
    project_id: str
    workspace_id: str
    workspace_path: str | None
    workspace_creation_requested: bool
    workspace_created: bool
    project_initialized: bool
    succeeded: bool
    failure_reason: str | None
    lifecycle_state: ProjectLifecycleState


class ProjectBootstrapIntegrator:
    """Bounded adapter between bootstrap intent and project/workspace authorities."""

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        project_manager: ProjectManager,
        lifecycle_composer: ProjectLifecycleComposer,
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be a WorkspaceManager")
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be a ProjectManager")
        if not isinstance(lifecycle_composer, ProjectLifecycleComposer):
            raise TypeError("lifecycle_composer must be a ProjectLifecycleComposer")
        self._workspace_manager = workspace_manager
        self._project_manager = project_manager
        self._lifecycle_composer = lifecycle_composer

    def initialize_project(
        self,
        plan: ProjectBootstrapPlan,
        state: ProjectLifecycleState,
    ) -> ProjectBootstrapIntegrationResult:
        """Initialize durable project metadata without selecting a workspace.

        Project bootstrap owns dedicated project workspace creation.
        """
        if not isinstance(plan, ProjectBootstrapPlan):
            raise TypeError("plan must be a ProjectBootstrapPlan")
        if not isinstance(state, ProjectLifecycleState):
            raise TypeError("state must be a ProjectLifecycleState")

        expected_identity = (plan.project.project_id, plan.project.workspace_id)
        actual_identity = (state.identity.project_id, state.identity.workspace_id)
        if actual_identity != expected_identity:
            raise ValueError("bootstrap plan and lifecycle state identity must match")

        bootstrapping = self._lifecycle_composer.bootstrap(plan, state).lifecycle_state
        try:
            project_workspace = None
            workspace_existed = False
            if plan.create_workspace:
                if self._workspace_manager.has_selected_workspace():
                    selected_root = self._workspace_manager.get_workspace()
                    project_workspace = self._workspace_manager.create_project_workspace_at(
                        selected_root,
                        plan.project.project_id,
                        plan.project.workspace_id,
                    )
                    workspace_existed = True
                else:
                    workspace_path = self._workspace_manager.project_workspace_path(
                        plan.project.project_id,
                    )
                    workspace_existed = workspace_path.exists()
                    project_workspace = self._workspace_manager.create_project_workspace(
                        plan.project.project_id,
                        plan.project.workspace_id,
                    )

            self._project_manager.initialize_bootstrap_metadata(
                plan.project.project_id,
                name=plan.project.name,
                workspace_id=plan.project.workspace_id,
                mission_id=plan.project.mission_id,
                objective=plan.project.objective,
                workspace_path=(
                    str(project_workspace.root_path)
                    if project_workspace is not None
                    else None
                ),
            )
            lifecycle_state = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=True,
            )
            return ProjectBootstrapIntegrationResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=(
                    str(project_workspace.root_path)
                    if project_workspace is not None
                    else None
                ),
                workspace_creation_requested=plan.create_workspace,
                workspace_created=(
                    not workspace_existed
                    if project_workspace is not None
                    else False
                ),
                project_initialized=True,
                succeeded=True,
                failure_reason=None,
                lifecycle_state=lifecycle_state,
            )
        except (OSError, ValueError, TypeError) as exc:
            lifecycle_state = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=False,
            )
            return ProjectBootstrapIntegrationResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=None,
                workspace_creation_requested=False,
                workspace_created=False,
                project_initialized=False,
                succeeded=False,
                failure_reason=str(exc)[:256],
                lifecycle_state=lifecycle_state,
            )

    def bootstrap(
        self,
        plan: ProjectBootstrapPlan,
        state: ProjectLifecycleState,
        *,
        workspace_path: str,
    ) -> ProjectBootstrapIntegrationResult:
        if not isinstance(plan, ProjectBootstrapPlan):
            raise TypeError("plan must be a ProjectBootstrapPlan")
        if not isinstance(state, ProjectLifecycleState):
            raise TypeError("state must be a ProjectLifecycleState")
        if not isinstance(workspace_path, str) or not workspace_path.strip():
            raise ValueError("workspace_path must not be empty")

        expected_identity = (plan.project.project_id, plan.project.workspace_id)
        actual_identity = (state.identity.project_id, state.identity.workspace_id)
        if actual_identity != expected_identity:
            raise ValueError("bootstrap plan and lifecycle state identity must match")

        bootstrapping = self._lifecycle_composer.bootstrap(plan, state).lifecycle_state
        workspace_created = False
        project_initialized = False
        resolved_workspace: Path | None = None

        try:
            if plan.create_workspace:
                resolved_workspace = self._workspace_manager.create_workspace(workspace_path)
                workspace_created = True
            else:
                resolved_workspace = self._workspace_manager.set_workspace(workspace_path)

            self._project_manager.initialize_bootstrap_metadata(
                plan.project.project_id,
                name=plan.project.name,
                workspace_id=plan.project.workspace_id,
                mission_id=plan.project.mission_id,
                objective=plan.project.objective,
            )
            project_initialized = True
            lifecycle_state = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=True,
            )
            return ProjectBootstrapIntegrationResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=str(resolved_workspace),
                workspace_creation_requested=plan.create_workspace,
                workspace_created=workspace_created,
                project_initialized=project_initialized,
                succeeded=True,
                failure_reason=None,
                lifecycle_state=lifecycle_state,
            )
        except (OSError, ValueError, TypeError) as exc:
            lifecycle_state = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=False,
            )
            return ProjectBootstrapIntegrationResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=str(resolved_workspace) if resolved_workspace is not None else None,
                workspace_creation_requested=plan.create_workspace,
                workspace_created=workspace_created,
                project_initialized=project_initialized,
                succeeded=False,
                failure_reason=str(exc)[:256],
                lifecycle_state=lifecycle_state,
            )

    @staticmethod
    def require_ready(result: ProjectBootstrapIntegrationResult) -> ProjectLifecycleState:
        if not isinstance(result, ProjectBootstrapIntegrationResult):
            raise TypeError("result must be a ProjectBootstrapIntegrationResult")
        if not result.succeeded:
            raise ValueError("bootstrap integration did not succeed")
        if result.lifecycle_state.stage is not ProjectLifecycleStage.READY:
            raise ValueError("successful bootstrap must end in READY")
        return result.lifecycle_state
