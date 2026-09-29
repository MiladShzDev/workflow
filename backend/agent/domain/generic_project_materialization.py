"""Generic Project materialization and durable control-plane admission for Phase 25.3.

This boundary converts a validated provider-backed generic plan into the existing
Mission/Project/TaskGraph model and then delegates persistence/bootstrap to the
canonical ProjectManager, WorkspaceManager, ProjectPreparationTransaction and
ProjectExecutionStateStore authorities.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from agent.domain.generic_project_plan import ValidatedGenericProjectPlan
from agent.domain.models import Mission, Project, Task
from agent.domain.planner import ProjectPlan
from agent.domain.project_execution_model import ProjectBatch, ProjectExecutionModel, ProjectPhase
from agent.domain.project_execution_state import ProjectExecutionState
from agent.domain.project_lifecycle import ProjectLifecycleStage
from agent.project.project_bootstrap_integrator import ProjectBootstrapIntegrator
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.project.project_manager import ProjectManager
from agent.workspace import ProjectWorkspace, WorkspaceManager


MAX_ID_CHARS = 128


def _stable_id(prefix: str, request_id: str) -> str:
    digest = sha256(request_id.encode("utf-8")).hexdigest()[:32]
    return f"{prefix}-{digest}"


@dataclass(frozen=True, slots=True)
class GenericProjectMaterialization:
    project: Project
    mission: Mission
    plan: ProjectPlan
    execution_model: ProjectExecutionModel

    def __post_init__(self) -> None:
        if not isinstance(self.project, Project):
            raise TypeError("materialization.project must be Project")
        if not isinstance(self.mission, Mission):
            raise TypeError("materialization.mission must be Mission")
        if not isinstance(self.plan, ProjectPlan):
            raise TypeError("materialization.plan must be ProjectPlan")
        if not isinstance(self.execution_model, ProjectExecutionModel):
            raise TypeError("materialization.execution_model must be ProjectExecutionModel")
        if self.plan.project != self.project or self.plan.mission != self.mission:
            raise ValueError("materialization plan identity does not match project/mission")
        if self.execution_model.project_id != self.project.id:
            raise ValueError("materialization execution model project identity mismatch")


class GenericProjectMaterializer:
    """Pure deterministic conversion from validated generic plan to canonical domain objects."""

    @staticmethod
    def materialize(
        *,
        validated_plan: ValidatedGenericProjectPlan,
        workspace_id: str | None = None,
    ) -> GenericProjectMaterialization:
        if not isinstance(validated_plan, ValidatedGenericProjectPlan):
            raise TypeError("validated_plan must be ValidatedGenericProjectPlan")

        proposal = validated_plan.proposal
        request_id = validated_plan.request_id
        project_id = _stable_id("generic-project", request_id)
        resolved_workspace_id = workspace_id or _stable_id("generic-workspace", request_id)
        mission_id = _stable_id("generic-mission", request_id)
        plan_id = _stable_id("generic-plan", request_id)

        project = Project(
            id=project_id,
            name=proposal.project_name,
            workspace_id=resolved_workspace_id,
        )
        mission = Mission(
            id=mission_id,
            project_id=project.id,
            title=proposal.mission_title,
            objective=proposal.mission_objective,
            acceptance_criteria=proposal.mission_acceptance_criteria,
        )
        tasks = tuple(
            Task(
                id=item.id,
                mission_id=mission.id,
                project_id=project.id,
                title=item.title,
                description=item.description,
                acceptance_criteria=item.acceptance_criteria,
                depends_on=item.depends_on,
            )
            for item in proposal.tasks
        )
        plan = ProjectPlan.from_tasks(
            plan_id=plan_id,
            mission=mission,
            project=project,
            tasks=tasks,
            architecture_rules=proposal.architecture_intent,
        )

        phase_by_id = {phase_id: index for index, phase_id in enumerate(proposal.phases)}
        task_by_batch: dict[str, list[str]] = {batch_id: [] for batch_id in proposal.batches}
        batch_phase: dict[str, str] = {}
        for task in proposal.tasks:
            if task.batch_id not in task_by_batch:
                raise ValueError(f"task {task.id} references unknown batch")
            existing_phase = batch_phase.setdefault(task.batch_id, task.phase_id)
            if existing_phase != task.phase_id:
                raise ValueError(f"batch {task.batch_id} is assigned to multiple phases")
            task_by_batch[task.batch_id].append(task.id)

        if any(not task_ids for task_ids in task_by_batch.values()):
            raise ValueError("every planned batch must contain at least one task")
        phase_batches: dict[str, list[str]] = {phase_id: [] for phase_id in proposal.phases}
        for batch_id in proposal.batches:
            phase_id = batch_phase.get(batch_id)
            if phase_id is None:
                raise ValueError(f"batch {batch_id} is not assigned to a phase")
            if phase_id not in phase_batches:
                raise ValueError(f"batch {batch_id} references unknown phase")
            phase_batches[phase_id].append(batch_id)
        if any(not batch_ids for batch_ids in phase_batches.values()):
            raise ValueError("every planned phase must contain at least one batch")

        phases = tuple(
            ProjectPhase(
                id=phase_id,
                order=index + 1,
                batch_ids=tuple(phase_batches[phase_id]),
            )
            for index, phase_id in enumerate(proposal.phases)
        )
        batches = tuple(
            ProjectBatch(
                id=batch_id,
                phase_id=batch_phase[batch_id],
                order=phase_by_id[batch_phase[batch_id]] * len(proposal.batches) + proposal.batches.index(batch_id) + 1,
                task_ids=tuple(task_by_batch[batch_id]),
            )
            for batch_id in proposal.batches
        )
        execution_model = ProjectExecutionModel.from_project_plan(
            plan=plan,
            phases=phases,
            batches=batches,
        )
        return GenericProjectMaterialization(
            project=project,
            mission=mission,
            plan=plan,
            execution_model=execution_model,
        )


@dataclass(frozen=True, slots=True)
class GenericProjectMaterializationResult:
    materialization: GenericProjectMaterialization
    execution_state: ProjectExecutionState
    idempotent: bool
    lifecycle_stage: ProjectLifecycleStage


class GenericProjectControlPlane:
    """Materialize a generic Project through existing durable lifecycle authorities."""

    def __init__(
        self,
        *,
        workspace_manager: WorkspaceManager,
        project_manager: ProjectManager,
        bootstrap_integrator: ProjectBootstrapIntegrator,
    ) -> None:
        if not isinstance(workspace_manager, WorkspaceManager):
            raise TypeError("workspace_manager must be WorkspaceManager")
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be ProjectManager")
        if not isinstance(bootstrap_integrator, ProjectBootstrapIntegrator):
            raise TypeError("bootstrap_integrator must be ProjectBootstrapIntegrator")
        self._workspace_manager = workspace_manager
        self._project_manager = project_manager
        self._bootstrap_integrator = bootstrap_integrator

    def materialize(
        self,
        *,
        validated_plan: ValidatedGenericProjectPlan,
    ) -> GenericProjectMaterializationResult:
        materialization = GenericProjectMaterializer.materialize(
            validated_plan=validated_plan,
        )
        project = materialization.project
        existing = self._project_manager.snapshot_project(project.id)
        workspace_path = self._workspace_manager.project_workspace_path(project.id)

        if existing is not None:
            self._assert_existing_identity(existing, materialization)
            if not workspace_path.exists():
                raise ValueError("existing project metadata has no project workspace")
            workspace = self._workspace_manager.get_project_workspace(
                project.id,
                project.workspace_id,
            )
            store = ProjectExecutionStateStore(workspace)
            existing_state = store.load()
            existing_model = store.load_active_plan_model()
            if existing_state is None or existing_model is None:
                raise ValueError("existing project control-plane state is incomplete")
            if existing_state.plan_id != materialization.execution_model.plan_id:
                raise ValueError("existing project plan identity conflicts with request")
            if existing_model != materialization.execution_model:
                raise ValueError("existing project execution model conflicts with request")
            return GenericProjectMaterializationResult(
                materialization=materialization,
                execution_state=existing_state,
                idempotent=True,
                lifecycle_stage=ProjectLifecycleStage.READY,
            )

        from agent.domain.intake import ProjectBootstrapPlan, ProjectBootstrapRequest
        from agent.domain.project_lifecycle import ProjectLifecycleIdentity, ProjectLifecycleState

        bootstrap_plan = ProjectBootstrapPlan(
            project=ProjectBootstrapRequest(
                project_id=project.id,
                workspace_id=project.workspace_id,
                name=project.name,
                mission_id=materialization.mission.id,
                objective=materialization.mission.objective,
            ),
            create_workspace=True,
        )
        lifecycle_state = ProjectLifecycleState(
            identity=ProjectLifecycleIdentity(project.id, project.workspace_id),
            stage=ProjectLifecycleStage.PLANNED,
        )
        result = self._bootstrap_integrator.initialize_project(bootstrap_plan, lifecycle_state)
        if not result.succeeded:
            raise ValueError(result.failure_reason or "project bootstrap failed")
        workspace = self._workspace_manager.get_project_workspace(
            project.id,
            project.workspace_id,
        )
        execution_state = ProjectExecutionState.initial(
            materialization.execution_model,
            workspace_id=project.workspace_id,
        )
        ProjectExecutionStateStore(workspace).save(
            execution_state,
            model=materialization.execution_model,
        )
        return GenericProjectMaterializationResult(
            materialization=materialization,
            execution_state=execution_state,
            idempotent=False,
            lifecycle_stage=result.lifecycle_state.stage,
        )

    @staticmethod
    def _assert_existing_identity(
        existing: dict,
        materialization: GenericProjectMaterialization,
    ) -> None:
        project = existing.get("project")
        if not isinstance(project, dict):
            raise ValueError("existing project metadata is malformed")
        expected = materialization.project
        if (
            project.get("name") != expected.name
            or project.get("workspace_id") != expected.workspace_id
            or project.get("mission_id") != materialization.mission.id
            or project.get("objective") != materialization.mission.objective
        ):
            raise ValueError("existing project identity conflicts with request")
