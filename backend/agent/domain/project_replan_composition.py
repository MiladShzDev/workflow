"""Production composition of canonical replan intent into the existing execution loop."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from hashlib import sha256

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.models import Task
from agent.domain.planner import ProjectPlan, ProjectPlanRequest
from agent.domain.project_execution_loop import ProjectExecutionReplanHandler
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import ProjectExecutionState
from agent.domain.project_executable_operation import (
    ProjectExecutableOperationBinding,
    ProjectExecutableOperationKind,
)
from agent.domain.project_replan_admission import ProjectReplanAdmissionBoundary
from agent.domain.project_revised_execution_context_activation import (
    ProjectRevisedExecutionContext,
    ProjectRevisedExecutionContextActivationBoundary,
    RevisedOperationBindingComposer,
    RevisedRoutingRequirementsComposer,
)
from agent.domain.project_revision_execution import (
    ProjectRevisionExecutionBoundary,
    ProjectRevisionExecutionStage,
)
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)
from agent.project.project_lifecycle_persistence import ProjectLifecycleCheckpointStore
from agent.domain.project_task_routing import ProjectTaskRoutingRequirements
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.semantic_planner import SemanticPlanner
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_revision import ProjectRevisionTargetKind, ProjectTarget\nfrom agent.domain.project_revision_control import (
    ConflictOutcome,
    ProjectVersionedState,
    RevisionHistoryEntry,
    RevisionVersionCandidate,
)
from agent.domain.project_revision_transaction import ProjectRevisionTransactionBoundary
from agent.storage.project_revision_store import ProjectRevisionStore
from agent.providers.routing import TaskRoutingRequirements
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore


class ProjectProductionReplanComposition(ProjectExecutionReplanHandler):
    """Compose existing replan authorities for the canonical ProjectExecutionLoop."""

    def __init__(
        self,
        *,
        planner: SemanticPlanner,
        state_store: ProjectExecutionStateStore,
        operation_binding_composer: RevisedOperationBindingComposer,
        routing_requirements_composer: RevisedRoutingRequirementsComposer,
        current_plan: ProjectPlan,
        revision_store: ProjectRevisionStore,
        checkpoint_store: ProjectLifecycleCheckpointStore,
    ) -> None:
        if not isinstance(planner, SemanticPlanner):
            raise ValueError("planner must implement SemanticPlanner")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be ProjectExecutionStateStore")
        if not isinstance(operation_binding_composer, RevisedOperationBindingComposer):
            raise ValueError(
                "operation_binding_composer must implement RevisedOperationBindingComposer"
            )
        if not isinstance(
            routing_requirements_composer,
            RevisedRoutingRequirementsComposer,
        ):
            raise ValueError(
                "routing_requirements_composer must implement "
                "RevisedRoutingRequirementsComposer"
            )
        if not isinstance(current_plan, ProjectPlan):
            raise ValueError("current_plan must be ProjectPlan")
        if not isinstance(revision_store, ProjectRevisionStore):
            raise ValueError("revision_store must be ProjectRevisionStore")
        if not isinstance(checkpoint_store, ProjectLifecycleCheckpointStore):
            raise ValueError("checkpoint_store must be ProjectLifecycleCheckpointStore")
        self._planner = planner
        self._state_store = state_store
        self._operation_binding_composer = operation_binding_composer
        self._routing_requirements_composer = routing_requirements_composer
        self._current_plan = current_plan
        self._revision_store = revision_store
        self._checkpoint_store = checkpoint_store
        self._revision_execution_boundary = ProjectRevisionExecutionBoundary(
            checkpoint_store=checkpoint_store,
            revision_store=revision_store,
            execution_state_store=state_store,
        )
        self._transaction_boundary = ProjectRevisionTransactionBoundary()

    async def replan(
        self,
        *,
        request: TaskReplanRequest,
        model: ProjectExecutionModel,
        state: ProjectExecutionState,
    ) -> ProjectRevisedExecutionContext:
        if not isinstance(request, TaskReplanRequest):
            raise ValueError("request must be a TaskReplanRequest")
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(state, ProjectExecutionState):
            raise ValueError("state must be a ProjectExecutionState")

        current_plan = self._current_plan
        if current_plan.plan_id != model.plan_id:
            raise ValueError("production replan composition plan does not match execution model")
        if current_plan.project.id != model.project_id:
            raise ValueError("production replan composition project does not match execution model")
        if state.plan_id != current_plan.plan_id:
            raise ValueError("production replan composition state does not match current plan")
        if state.active_revision is None:
            raise ValueError("production replan composition requires durable active revision lineage")

        lifecycle_identity = ProjectLifecycleIdentity(state.project_id, state.workspace_id)
        checkpoint = self._checkpoint_store.load(lifecycle_identity)
        if checkpoint is None:
            raise ValueError("revision during execution requires a pre-existing durable PAUSED lifecycle checkpoint")
        if checkpoint.stage is not ProjectLifecycleStage.PAUSED:
            raise ValueError("revision requires a durable PAUSED lifecycle checkpoint")

        plan_request = ProjectPlanRequest(
            mission=current_plan.mission,
            project=current_plan.project,
            architecture_rules=current_plan.architecture_rules,
            max_parallelism=current_plan.task_graph.max_parallelism,
            max_tasks=current_plan.task_graph.max_tasks,
            max_dependencies_per_task=current_plan.task_graph.max_dependencies_per_task,
            replan_policy=current_plan.replan_policy,
            architecture_plan=current_plan.architecture_plan,
        )
        admission = ProjectReplanAdmissionBoundary.admit(
            request=request,
            plan_request=plan_request,
            current_plan=current_plan,
            execution_state=state,
            parent_revision=state.active_revision,
            planner=self._planner,
        )
        if state.project_version is None or state.project_revision_id is None:
            raise ValueError(
                "production replan requires a project-version-bound execution state"
            )
        if self._revision_store.active_version(state.project_id) != state.project_version:
            raise ValueError("production replan active project version is stale")

        revision_digest = sha256(
            f"{request.request_id}|{state.project_version}|{admission.revision.revision_id}".encode(
                "utf-8"
            )
        ).hexdigest()
        project_revision_id = "project-revision-" + revision_digest
        version_digest = sha256(
            f"{project_revision_id}|{admission.candidate_plan.plan_id}".encode("utf-8")
        ).hexdigest()
        project_version = "project-version-" + version_digest
        candidate = RevisionVersionCandidate(
            revision_id=project_revision_id,
            parent_project_version=state.project_version,
            resulting_project_version=project_version,
            change_request_id=request.request_id,
            idempotency_key=request.request_id,
        )
        versioned_state = ProjectVersionedState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            project_version=project_version,
            parent_project_version=state.project_version,
            revision_id=project_revision_id,
            change_request_id=request.request_id,
            created_at=datetime.now(timezone.utc),
            state_snapshot=(
                ("execution_lineage_id", state.execution_lineage_id),
                ("plan_id", admission.candidate_plan.plan_id),
                ("plan_revision_id", admission.revision.revision_id),
                ("idempotency_key", request.request_id),
            ),
            active_execution_lineage_id=state.execution_lineage_id,
        )

        prepared = ProjectRevisedExecutionContextActivationBoundary._compose_validated_context(
            current_model=model,
            current_state=state,
            admission=admission,
            operation_binding_composer=self._operation_binding_composer,
            routing_requirements_composer=self._routing_requirements_composer,
        )
        prepared_state = ProjectExecutionState(
            project_id=prepared.state.project_id,
            workspace_id=prepared.state.workspace_id,
            plan_id=prepared.state.plan_id,
            status=prepared.state.status,
            current_phase_id=prepared.state.current_phase_id,
            current_batch_id=prepared.state.current_batch_id,
            active_task_id=prepared.state.active_task_id,
            tasks=prepared.state.tasks,
            verification_status=prepared.state.verification_status,
            verification_reason=prepared.state.verification_reason,
            recovery_attempts=prepared.state.recovery_attempts,
            replan_attempts=prepared.state.replan_attempts,
            plan_revision_id=prepared.state.plan_revision_id,
            execution_lineage_id=prepared.state.execution_lineage_id,
            active_revision=prepared.state.active_revision,
            project_version=project_version,
            project_revision_id=project_revision_id,
        )
        self._state_store.save_pending_revision_activation(
            prepared_state,
            model=prepared.model,
            operation_binding=prepared.operation_binding,
        )

        transaction = self._transaction_boundary.stage(candidate, versioned_state)
        self._revision_store.stage(transaction)
        revision_execution = self._revision_execution_boundary.bind_staged_revision(
            execution_state=state,
            checkpoint=checkpoint,
            transaction=transaction,
        )
        revision_execution = self._revision_execution_boundary.mark_stage(
            revision_execution,
            ProjectRevisionExecutionStage.REVISING,
        )
        revision_execution = self._revision_execution_boundary.mark_stage(
            revision_execution,
            ProjectRevisionExecutionStage.IMPACT_ANALYSIS,
        )
        revision_execution = self._revision_execution_boundary.mark_stage(
            revision_execution,
            ProjectRevisionExecutionStage.REPLAN_REGENERATE,
        )
        transaction = self._transaction_boundary.apply(transaction)
        self._revision_store.apply(transaction)
        revision_execution = self._revision_execution_boundary.persist_transaction_stage(
            revision_execution,
            transaction.stage,
        )
        transaction = self._transaction_boundary.verify(transaction)
        self._revision_store.verify(transaction)
        revision_execution = self._revision_execution_boundary.persist_transaction_stage(
            revision_execution,
            transaction.stage,
        )
        history_entry = RevisionHistoryEntry(
            revision_id=transaction.state.revision_id,
            change_request_id=transaction.state.change_request_id,
            actor_id=None,
            target=ProjectTarget(
                project_id=transaction.state.project_id,
                workspace_id=transaction.state.workspace_id,
                kind=ProjectRevisionTargetKind.PROJECT,
                reference=transaction.state.project_id,
                project_version=transaction.state.project_version,
            ),
            base_project_version=transaction.state.parent_project_version or "",
            resulting_project_version=transaction.state.project_version,
            outcome=ConflictOutcome.ACCEPT_AGENT,
            created_at=transaction.state.created_at,
        )
        transaction = self._revision_store.commit(
            transaction,
            current_project_version=state.project_version,
            history_entry=history_entry,
        )

        self._revision_execution_boundary.rebind_after_commit(
            execution_state=state,
            committed=transaction,
        )
        revision_execution = self._revision_execution_boundary.mark_stage(
            revision_execution,
            ProjectRevisionExecutionStage.PREPARED,
        )
        context = ProjectRevisedExecutionContextActivationBoundary.activate_pending_committed_revision(
            current_state=state,
            committed=transaction,
            project_revision_id=project_revision_id,
            state_store=self._state_store,
            routing_requirements_composer=self._routing_requirements_composer,
        )
        self._checkpoint_store.delete(lifecycle_identity)
        self._current_plan = admission.candidate_plan
        return context

    async def recover_pending_revision(
        self,
        *,
        state: ProjectExecutionState,
    ) -> ProjectRevisedExecutionContext | None:
        pending = self._state_store.load_pending_revision_activation()
        if pending is None:
            return None
        if pending.state.project_id != state.project_id or pending.state.workspace_id != state.workspace_id:
            raise ValueError("pending revision identity does not match durable execution state")
        if pending.state.execution_lineage_id != state.execution_lineage_id:
            raise ValueError("pending revision execution lineage does not match durable state")
        if pending.state.project_version is None or pending.state.project_revision_id is None:
            raise ValueError("pending revision must be version-bound")
        if pending.state.active_revision is None:
            raise ValueError("pending revision is missing plan revision lineage")
        active_version = self._revision_store.active_version(state.project_id)
        if active_version == pending.state.project_version:
            committed = self._revision_store.load_committed(
                state.project_id,
                pending.state.project_version,
            )
            if committed is None:
                raise ValueError("active project version has no committed revision record")
            context = ProjectRevisedExecutionContextActivationBoundary.activate_pending_committed_revision(
                current_state=state,
                committed=committed,
                project_revision_id=pending.state.project_revision_id,
                state_store=self._state_store,
                routing_requirements_composer=self._routing_requirements_composer,
            )
            self._checkpoint_store.delete(
                ProjectLifecycleIdentity(state.project_id, state.workspace_id)
            )
            self._current_plan = ProjectPlan.from_tasks(
                plan_id=context.model.plan_id,
                mission=self._current_plan.mission,
                project=self._current_plan.project,
                tasks=context.model.task_graph.tasks,
                architecture_rules=self._current_plan.architecture_rules,
                architecture_plan=self._current_plan.architecture_plan,
                max_parallelism=context.model.task_graph.max_parallelism,
                max_tasks=context.model.task_graph.max_tasks,
                max_dependencies_per_task=context.model.task_graph.max_dependencies_per_task,
                replan_policy=self._current_plan.replan_policy,
            )
            return context
        if active_version == state.project_version:
            self._state_store.clear_pending_revision_activation()
            return None
        raise ValueError("pending revision is inconsistent with the active project version")


class ExistingOperationBindingComposer:
    """Reuse current operation kinds and use ACTION_EXECUTION for genuinely added tasks."""

    def __init__(
        self,
        binding: ProjectExecutableOperationBinding,
        *,
        action_request_resolver: Callable[[Task], ActionRequest | None] | None = None,
    ) -> None:
        if not isinstance(binding, ProjectExecutableOperationBinding):
            raise ValueError("binding must be ProjectExecutableOperationBinding")
        self._binding = binding
        self._action_request_resolver = action_request_resolver

    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectExecutableOperationBinding:
        kinds: dict[str, ProjectExecutableOperationKind] = {}
        action_requests: dict[str, ActionRequest] = {}
        for task in model.task_graph.tasks:
            try:
                operation = self._binding.resolve(task)
                kinds[task.id] = operation.kind
            except ValueError:
                kinds[task.id] = ProjectExecutableOperationKind.ACTION_EXECUTION
            if (
                kinds[task.id] is ProjectExecutableOperationKind.ACTION_EXECUTION
                and self._action_request_resolver is not None
            ):
                request = self._action_request_resolver(task)
                normalized = ActionProtocol.normalize(request)
                if normalized is None:
                    raise ValueError(f"no valid Action binding for revised task: {task.id}")
                action_requests[task.id] = normalized
        return ProjectExecutableOperationBinding.from_model(
            model=model,
            workspace_id=workspace_id,
            operation_kinds=kinds,
            action_requests=action_requests,
        )


class ExistingRoutingRequirementsComposer:
    """Reuse current task capabilities and give added tasks the existing coding/text contract."""

    def __init__(self, requirements: ProjectTaskRoutingRequirements) -> None:
        if not isinstance(requirements, ProjectTaskRoutingRequirements):
            raise ValueError("requirements must be ProjectTaskRoutingRequirements")
        self._requirements = requirements

    def compose(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
    ) -> ProjectTaskRoutingRequirements:
        requirements: dict[str, TaskRoutingRequirements] = {}
        for task in model.task_graph.tasks:
            try:
                requirements[task.id] = self._requirements.for_task(task)
            except ValueError:
                requirements[task.id] = TaskRoutingRequirements(
                    task_id=task.id,
                    required_capabilities=("coding",),
                    modality="text",
                )
        return ProjectTaskRoutingRequirements.from_model(
            model=model,
            workspace_id=workspace_id,
            requirements=requirements,
        )