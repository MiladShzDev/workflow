from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

from agent.domain.intake import ProjectBootstrapPlan
from agent.domain.project_lifecycle import (
    ProjectLifecycleStage,
    ProjectLifecycleState,
)
from agent.project.project_lifecycle_composer import ProjectLifecycleComposer
from agent.project.project_manager import ProjectManager
from agent.workspace import ProjectWorkspace, WorkspaceManager


class ProjectPreparationTransactionError(RuntimeError):
    """Preparation failed and its rollback could not be completed safely."""


@dataclass(frozen=True, slots=True)
class ProjectPreparationTransactionResult:
    project_id: str
    workspace_id: str
    workspace_path: str | None
    workspace_creation_requested: bool
    workspace_created: bool
    project_initialized: bool
    succeeded: bool
    failure_reason: str | None
    lifecycle_state: ProjectLifecycleState


class ProjectPreparationTransaction:
    """Atomically prepare project metadata, workspace and lifecycle readiness.

    The transaction owns orchestration only. Workspace and project mutation remain
    delegated to their canonical authorities.
    """

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        project_manager: ProjectManager,
        lifecycle_composer: ProjectLifecycleComposer,
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be WorkspaceManager")
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be ProjectManager")
        if not isinstance(lifecycle_composer, ProjectLifecycleComposer):
            raise TypeError("lifecycle_composer must be ProjectLifecycleComposer")
        self._workspace_manager = workspace_manager
        self._project_manager = project_manager
        self._lifecycle_composer = lifecycle_composer

    def prepare(
        self,
        *,
        plan: ProjectBootstrapPlan,
        state: ProjectLifecycleState,
    ) -> ProjectPreparationTransactionResult:
        if not isinstance(plan, ProjectBootstrapPlan):
            raise TypeError("plan must be a ProjectBootstrapPlan")
        if not isinstance(state, ProjectLifecycleState):
            raise TypeError("state must be a ProjectLifecycleState")

        expected_identity = (plan.project.project_id, plan.project.workspace_id)
        actual_identity = (state.identity.project_id, state.identity.workspace_id)
        if actual_identity != expected_identity:
            raise ValueError(
                "bootstrap plan and lifecycle state identity must match"
            )

        bootstrapping = self._lifecycle_composer.bootstrap(
            plan,
            state,
        ).lifecycle_state

        workspace_path = self._workspace_manager.project_workspace_path(
            plan.project.project_id,
        )
        workspace_existed = workspace_path.exists()
        metadata_snapshot = self._project_manager.snapshot_project(
            plan.project.project_id,
        )
        workspace: ProjectWorkspace | None = None

        try:
            if plan.create_workspace:
                workspace = self._workspace_manager.create_project_workspace(
                    plan.project.project_id,
                    plan.project.workspace_id,
                )
            elif workspace_existed:
                workspace = self._workspace_manager.get_project_workspace(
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
                    str(workspace.root_path) if workspace is not None else None
                ),
            )

            ready = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=True,
            )
            return ProjectPreparationTransactionResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=(
                    str(workspace.root_path) if workspace is not None else None
                ),
                workspace_creation_requested=plan.create_workspace,
                workspace_created=workspace is not None and not workspace_existed,
                project_initialized=True,
                succeeded=True,
                failure_reason=None,
                lifecycle_state=ready,
            )
        except (OSError, TypeError, ValueError) as exc:
            rollback_error = self._rollback(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=workspace_path,
                workspace_existed=workspace_existed,
                metadata_snapshot=metadata_snapshot,
            )
            failed = self._lifecycle_composer.complete_bootstrap(
                bootstrapping,
                succeeded=False,
            )
            if rollback_error is not None:
                raise ProjectPreparationTransactionError(
                    f"preparation failed: {exc}; rollback failed: {rollback_error}"
                ) from exc
            return ProjectPreparationTransactionResult(
                project_id=plan.project.project_id,
                workspace_id=plan.project.workspace_id,
                workspace_path=None,
                workspace_creation_requested=plan.create_workspace,
                workspace_created=False,
                project_initialized=False,
                succeeded=False,
                failure_reason=str(exc)[:256],
                lifecycle_state=failed,
            )

    def _rollback(
        self,
        *,
        project_id: str,
        workspace_id: str,
        workspace_path: Path,
        workspace_existed: bool,
        metadata_snapshot: dict | None,
    ) -> Exception | None:
        errors: list[Exception] = []

        try:
            self._project_manager.restore_project(
                project_id,
                metadata_snapshot,
            )
        except (OSError, TypeError, ValueError) as exc:
            errors.append(exc)

        if not workspace_existed:
            try:
                self._workspace_manager.delete_project_workspace(
                    project_id,
                    workspace_id,
                )
            except (OSError, TypeError, ValueError) as exc:
                if workspace_path.exists():
                    errors.append(exc)

        return errors[0] if errors else None
