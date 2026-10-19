from __future__ import annotations

from dataclasses import dataclass

from agent.domain.provider_project_planning import ValidatedProviderProjectPlan
from agent.project.project_control_plane_materializer import (
    ProjectControlPlaneMaterializer,
    ProjectMaterializationResult,
)
from agent.project.project_manager import ProjectManager
from agent.project.project_mission_initialization import ProjectMissionInitializationBoundary
from agent.workspace import WorkspaceManager


@dataclass(frozen=True, slots=True)
class ProjectCreationAdmissionResult:
    project_id: str
    workspace_id: str
    workspace_path: str
    plan_id: str
    created: bool
    lifecycle_status: str


class ProjectCreationAdmissionBoundary:
    """Bootstrap and persist an admitted plan, without starting Task execution.

    Provider output reaches this boundary only after semantic and planning
    validation. Workspace creation remains delegated to the bootstrap boundary;
    durable plan/control-plane state remains delegated to the materializer.
    """

    def __init__(
        self,
        *,
        project_manager: ProjectManager,
        workspace_manager: WorkspaceManager,
        mission_initialization: ProjectMissionInitializationBoundary,
        materializer: ProjectControlPlaneMaterializer,
    ) -> None:
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be a ProjectManager")
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be a WorkspaceManager")
        if not isinstance(mission_initialization, ProjectMissionInitializationBoundary):
            raise TypeError("mission_initialization must be a ProjectMissionInitializationBoundary")
        if not isinstance(materializer, ProjectControlPlaneMaterializer):
            raise TypeError("materializer must be a ProjectControlPlaneMaterializer")
        self._project_manager = project_manager
        self._workspace_manager = workspace_manager
        self._mission_initialization = mission_initialization
        self._materializer = materializer

    def admit(
        self,
        validated_plan: ValidatedProviderProjectPlan,
    ) -> ProjectCreationAdmissionResult:
        if not isinstance(validated_plan, ValidatedProviderProjectPlan):
            raise TypeError("validated_plan must be a ValidatedProviderProjectPlan")

        project = validated_plan.plan.project
        project_id = project.id
        workspace_id = project.workspace_id
        snapshot = self._project_manager.snapshot_project(project_id)
        workspace_path = self._workspace_manager.project_workspace_path(project_id)
        workspace_existed = workspace_path.exists()
        existing_control_plane = self._project_manager.load_control_plane(project_id)

        # Bootstrap and materialization form one admission transaction. Bootstrap
        # failures must enter the same compensation path as persistence failures.
        bootstrap = None
        try:
            bootstrap = self._mission_initialization.initialize(plan=validated_plan.plan)
            if not bootstrap.succeeded:
                raise RuntimeError("project bootstrap failed")

            # An existing control-plane plan is allowed only through the
            # materializer's strict idempotency/conflict check.
            materialized: ProjectMaterializationResult = self._materializer.materialize(
                validated_plan=validated_plan,
            )
            status = self._materializer.lifecycle_status(project_id)
            if status != "planning_review_required":
                raise RuntimeError("project plan did not reach the review-required state")
            resolved_workspace = materialized.materialized.plan.project.workspace_id
            workspace = self._workspace_manager.get_project_workspace(project_id, resolved_workspace)
            return ProjectCreationAdmissionResult(
                project_id=project_id,
                workspace_id=workspace_id,
                workspace_path=str(workspace.root_path),
                plan_id=materialized.materialized.plan.plan_id,
                created=materialized.created,
                lifecycle_status=status,
            )
        except Exception:
            # Roll back only newly admitted state. Existing plans/workspaces may
            # belong to an earlier successful attempt and must not be deleted.
            if existing_control_plane is None:
                self._project_manager.restore_project(project_id, snapshot)
                if not workspace_existed and workspace_path.exists():
                    self._workspace_manager.delete_project_workspace(project_id, workspace_id)
            raise
