from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Callable, Protocol, runtime_checkable

from agent.domain.diagnosis import DiagnosisEngine, DiagnosisExecutionStatus
from agent.domain.models import Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_plan_revision import ProjectPlanRevision
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
from agent.domain.recovery import RecoveryBudgetConsumption, RecoveryManager, RecoveryPolicy
from agent.domain.recovery_integration import RecoveryIntegrationBoundary
from agent.domain.verification import VerificationEngine, VerificationResult, VerificationStatus
from agent.domain.verification_diagnosis_recovery_loop import (
    VerificationDiagnosisRecoveryLoop,
    VerificationRecoveryLoopResult,
    VerificationRecoveryLoopStatus,
)
from agent.domain.recovery_integration import TaskReplanRequest
from agent.domain.project_revised_execution_context_activation import ProjectRevisedExecutionContext
from agent.domain.project_task_routing import (
    ProjectTaskCapabilityRoutingBoundary,
    ProjectTaskRoutingRequirements,
    ProjectTaskRoutingResult,
)
from agent.domain.task_scheduler import (
    DeterministicTaskScheduler,
    TaskDispatcher,
    TaskExecutionOutcome,
    TaskScheduleStatus,
    TaskSchedulingResult,
)
from agent.providers.health import ProviderHealthTracker
from agent.providers.intelligence import CapabilityProfile
from agent.providers.orchestration import ProviderOrchestrationPolicy
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import RoutingPolicy
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.domain.project_revision_execution_orchestration import ProjectRevisionExecutionActivation
from agent.project.project_revision_execution_activation import (
    ProjectRevisionExecutionActivationPersistenceBoundary,
)
from agent.domain.side_effect_reconciliation import EffectClassification


MAX_EXECUTION_REASON_LENGTH = 2048


@dataclass(frozen=True, slots=True)
class ProjectTaskExecutionResult:
    """Terminal execution result before verification."""

    status: TaskStatus
    reason: str = ""

    def __post_init__(self) -> None:
        if self.status not in {
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.BLOCKED,
            TaskStatus.CANCELLED,
        }:
            raise ValueError("execution result must be terminal")
        if not isinstance(self.reason, str):
            raise ValueError("execution result reason must be a string")
        if len(self.reason) > MAX_EXECUTION_REASON_LENGTH:
            raise ValueError("execution result reason exceeds maximum length")
        if self.status is TaskStatus.COMPLETED and self.reason:
            raise ValueError("completed execution result must not carry a reason")


@dataclass(frozen=True, slots=True)
class ProjectTaskVerificationResult:
    """Bounded verification result for one successfully executed task."""

    status: ProjectExecutionVerificationStatus
    reason: str = ""
    verification: VerificationResult | None = None

    def __post_init__(self) -> None:
        if self.status not in {
            ProjectExecutionVerificationStatus.VERIFIED,
            ProjectExecutionVerificationStatus.FAILED,
            ProjectExecutionVerificationStatus.BLOCKED,
        }:
            raise ValueError("verification result must be terminal")
        if not isinstance(self.reason, str):
            raise ValueError("verification result reason must be a string")
        if len(self.reason) > MAX_EXECUTION_REASON_LENGTH:
            raise ValueError("verification result reason exceeds maximum length")
        if self.status is ProjectExecutionVerificationStatus.VERIFIED and self.reason:
            raise ValueError("verified result must not carry a reason")
        if self.verification is not None:
            if not isinstance(self.verification, VerificationResult):
                raise ValueError("verification must be a VerificationResult")
            expected = {
                ProjectExecutionVerificationStatus.VERIFIED: VerificationStatus.VERIFIED,
                ProjectExecutionVerificationStatus.FAILED: VerificationStatus.FAILED,
                ProjectExecutionVerificationStatus.BLOCKED: VerificationStatus.BLOCKED,
            }[self.status]
            if self.verification.status is not expected:
                raise ValueError("verification status does not match task verification status")


@runtime_checkable
class ProjectExecutionReplanHandler(Protocol):
    async def replan(
        self,
        *,
        request: TaskReplanRequest,
        model: ProjectExecutionModel,
        state: ProjectExecutionState,
    ) -> ProjectRevisedExecutionContext:
        ...


@runtime_checkable
class ProjectTaskExecutor(Protocol):
    async def execute(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        routing: ProjectTaskRoutingResult,
    ) -> ProjectTaskExecutionResult:
        ...


@runtime_checkable
class ProjectTaskVerifier(Protocol):
    async def verify(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        execution: ProjectTaskExecutionResult,
    ) -> ProjectTaskVerificationResult:
        ...


@dataclass(frozen=True, slots=True)
class ProjectExecutionLoopResult:
    scheduling: TaskSchedulingResult
    state: ProjectExecutionState
    recovery_events: tuple[VerificationRecoveryLoopResult, ...] = ()


class ProjectExecutionLoop:
    _logger = logging.getLogger(__name__)

    """Bounded composition of scheduling, routing, execution, verification and state."""

    def __init__(
        self,
        *,
        scheduler: DeterministicTaskScheduler | None = None,
        router: ProjectTaskCapabilityRoutingBoundary | None = None,
        recovery_loop: VerificationDiagnosisRecoveryLoop | None = None,
        recovery_policy: RecoveryPolicy | None = None,
    ) -> None:
        self._scheduler = scheduler or DeterministicTaskScheduler()
        self._router = router or ProjectTaskCapabilityRoutingBoundary()
        self._recovery_loop = recovery_loop or VerificationDiagnosisRecoveryLoop(
            verification_engine=VerificationEngine(),
            diagnosis_engine=DiagnosisEngine(),
            recovery_manager=RecoveryManager(),
            recovery_integration=RecoveryIntegrationBoundary(),
        )
        self._recovery_policy = recovery_policy or RecoveryPolicy()

    async def run(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        operation_binding: ProjectExecutableOperationBinding,
        routing_requirements: ProjectTaskRoutingRequirements,
        state_store: ProjectExecutionStateStore,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        executor: ProjectTaskExecutor,
        verifier: ProjectTaskVerifier,
        request_id_prefix: str,
        orchestration_policy: ProviderOrchestrationPolicy | None = None,
        routing_policy: RoutingPolicy | None = None,
        recovery_policy: RecoveryPolicy | None = None,
        resume_task_id: str | None = None,
        plan_revision_id: str | None = None,
        replan_handler: ProjectExecutionReplanHandler | None = None,
        revision_activation: ProjectRevisionExecutionActivation | None = None,
        progress_callback: Callable[[str, str, bool], None] | None = None,
        stop_at_batch_checkpoint: bool = False,
    ) -> ProjectExecutionLoopResult:
        self._validate_inputs(
            model=model,
            workspace_id=workspace_id,
            operation_binding=operation_binding,
            routing_requirements=routing_requirements,
            state_store=state_store,
            executor=executor,
            verifier=verifier,
            request_id_prefix=request_id_prefix,
        )
        if plan_revision_id is not None and (not isinstance(plan_revision_id, str) or not plan_revision_id.strip()):
            raise ValueError("plan_revision_id must be a non-empty string when provided")
        if replan_handler is not None and not isinstance(replan_handler, ProjectExecutionReplanHandler):
            raise ValueError("replan_handler must implement ProjectExecutionReplanHandler")
        if progress_callback is not None and not callable(progress_callback):
            raise ValueError("progress_callback must be callable")
        if not isinstance(stop_at_batch_checkpoint, bool):
            raise ValueError("stop_at_batch_checkpoint must be a boolean")
        if model.task_graph.max_parallelism != 1:
            raise ValueError(
                "project execution loop requires max_parallelism=1 until "
                "ProjectExecutionState supports multiple active tasks"
            )

        if not operation_binding.matches_model(model, workspace_id):
            raise ValueError("operation binding does not match project model")
        if not routing_requirements.matches_model(model, workspace_id):
            raise ValueError("routing requirements do not match project model")

        state = state_store.load()
        if revision_activation is not None:
            if not isinstance(revision_activation, ProjectRevisionExecutionActivation):
                raise ValueError("revision_activation must be ProjectRevisionExecutionActivation")
            if (
                revision_activation.project_id != model.project_id
                or revision_activation.workspace_id != workspace_id
                or revision_activation.plan_id != model.plan_id
            ):
                raise ValueError("revision activation identity does not match execution invocation")
            if revision_activation.execution_model != model:
                raise ValueError("revision activation model does not match execution invocation")
            if state is None:
                raise ValueError("revision activation requires an existing paused execution checkpoint")
            activation_boundary = ProjectRevisionExecutionActivationPersistenceBoundary()
            activated = activation_boundary.activate(
                activation=revision_activation,
                state_store=state_store,
                operation_binding=operation_binding,
            )
            state = activated.state
            model = activated.model
            operation_binding = activated.operation_binding
            if not state.matches_model(model, workspace_id=workspace_id, plan_revision_id=plan_revision_id):
                raise ValueError("durably activated execution state does not match project model")
        elif state is None:
            state = ProjectExecutionState.initial(model, workspace_id=workspace_id)
            if plan_revision_id is not None and state.plan_revision_id != plan_revision_id:
                raise ValueError("initial execution state revision does not match requested revision")
            state_store.save(state, model=model, operation_binding=operation_binding)
        elif not state.matches_model(model, workspace_id=workspace_id, plan_revision_id=plan_revision_id):
            raise ValueError("persisted execution state does not match project model")

        if replan_handler is not None:
            recover_pending = getattr(replan_handler, "recover_pending_revision", None)
            if callable(recover_pending):
                recovered = await recover_pending(state=state)
                if recovered is not None:
                    if recovered.state.project_id != state.project_id:
                        raise ValueError("recovered revision project identity mismatch")
                    if recovered.state.workspace_id != workspace_id:
                        raise ValueError("recovered revision workspace identity mismatch")
                    if recovered.state.execution_lineage_id != state.execution_lineage_id:
                        raise ValueError("recovered revision execution lineage must be preserved")
                    if recovered.state.project_version == state.project_version:
                        raise ValueError("recovered revision must activate a new project version")
                    if recovered.state.plan_revision_id == state.plan_revision_id:
                        raise ValueError("recovered revision must activate a new plan revision")
                    if recovered.state.plan_id == state.plan_id:
                        raise ValueError("recovered revision must activate a new plan")
                    if not recovered.operation_binding.matches_model(recovered.model, workspace_id):
                        raise ValueError("recovered operation binding does not match recovered model")
                    if not recovered.routing_requirements.matches_model(recovered.model, workspace_id):
                        raise ValueError("recovered routing requirements do not match recovered model")
                    current_model = recovered.model
                    current_binding = recovered.operation_binding
                    current_routing = recovered.routing_requirements
                    state = recovered.state
                    state_store.save(
                        state,
                        model=current_model,
                        operation_binding=current_binding,
                    )
                    current_resume_task_id = None

        if state.replan_attempts == 0 and state.active_revision is None:
            migrated_revision = ProjectPlanRevision.initial(
                project_id=model.project_id,
                mission_id=model.task_graph.mission_id,
                workspace_id=workspace_id,
                execution_lineage_id=state.execution_lineage_id,
                plan_id=model.plan_id,
            )
            state = ProjectExecutionState(
                project_id=state.project_id,
                workspace_id=state.workspace_id,
                plan_id=state.plan_id,
                status=state.status,
                current_phase_id=state.current_phase_id,
                current_batch_id=state.current_batch_id,
                active_task_id=state.active_task_id,
                tasks=state.tasks,
                verification_status=state.verification_status,
                verification_reason=state.verification_reason,
                recovery_attempts=state.recovery_attempts,
                replan_attempts=state.replan_attempts,
                plan_revision_id=migrated_revision.revision_id,
                execution_lineage_id=state.execution_lineage_id,
                active_revision=migrated_revision,
                project_version=state.project_version,
                project_revision_id=state.project_revision_id,
            )
            state_store.save(state, model=model, operation_binding=operation_binding)

        self._validate_restart_revision_identity(
            state=state,
            plan_revision_id=plan_revision_id,
        )

        if state.status is ProjectExecutionStatus.INITIALIZED:
            if resume_task_id is not None:
                raise ValueError("resume_task_id is only valid for a paused execution")
        elif state.status is ProjectExecutionStatus.READY:
            if resume_task_id is not None:
                raise ValueError("resume_task_id is only valid for a paused execution")
        elif state.status is ProjectExecutionStatus.PAUSED:
            self._validate_resume_state(
                model=model,
                state=state,
                resume_task_id=resume_task_id,
            )
        elif state.status is ProjectExecutionStatus.PAUSED_AT_BATCH_CHECKPOINT:
            if resume_task_id is not None:
                raise ValueError("resume_task_id is not valid for a batch checkpoint")
            if not stop_at_batch_checkpoint:
                raise ValueError("batch checkpoint state requires batch checkpoint execution mode")
            if state.current_batch_id is None:
                raise ValueError("batch checkpoint state must identify the completed batch")
        elif state.status is ProjectExecutionStatus.RUNNING:
            self._validate_crash_recovery_state(
                model=model,
                state=state,
                resume_task_id=resume_task_id,
            )
        else:
            raise ValueError(
                "execution loop requires an initialized, running crash-recovery, "
                "or resumable paused project state"
            )

        current_model = model
        current_binding = operation_binding
        current_routing = routing_requirements
        current_state = state
        current_resume_task_id = (
            state.active_task_id
            if state.status is ProjectExecutionStatus.RUNNING
            else resume_task_id
        )
        all_recovery_events: list[VerificationRecoveryLoopResult] = []
        batch_stop_ids: frozenset[str] = frozenset()
        initial_completed_ids: frozenset[str] = frozenset(
            task.task_id
            for task in current_state.tasks
            if task.status is TaskStatus.COMPLETED
            and task.verification_status is ProjectExecutionVerificationStatus.VERIFIED
        )
        if stop_at_batch_checkpoint:
            next_batch_id = (
                self._next_batch_id(model=current_model, state=current_state)
                if current_state.status is ProjectExecutionStatus.PAUSED_AT_BATCH_CHECKPOINT
                else current_state.current_batch_id
            )
            if next_batch_id is None:
                raise ValueError("batch execution state does not identify a batch")
            batch_stop_ids = frozenset(self._batch_task_ids(current_model, next_batch_id))

        while True:
            dispatcher = _ProjectTaskDispatcher(
                model=current_model,
                workspace_id=workspace_id,
                operation_binding=current_binding,
                routing_requirements=current_routing,
                state_store=state_store,
                state=current_state,
                registry=registry,
                profiles=profiles,
                health=health,
                quota=quota,
                executor=executor,
                verifier=verifier,
                router=self._router,
                request_id_prefix=request_id_prefix,
                orchestration_policy=orchestration_policy,
                routing_policy=routing_policy,
                recovery_loop=self._recovery_loop,
                recovery_policy=recovery_policy or self._recovery_policy,
                resume_task_id=current_resume_task_id,
                progress_callback=progress_callback,
            )
            scheduling = await self._scheduler.run(
                graph=current_model.task_graph,
                dispatcher=dispatcher,
                initial_completed_task_ids=initial_completed_ids,
                stop_after_task_ids=batch_stop_ids,
            )
            current_state = dispatcher.state
            all_recovery_events.extend(dispatcher.recovery_events)

            if (
                scheduling.status is TaskScheduleStatus.FAILED
                and dispatcher.pending_replan_request is not None
            ):
                if replan_handler is None:
                    state_store.save(current_state)
                    return ProjectExecutionLoopResult(
                        scheduling=scheduling,
                        state=current_state,
                        recovery_events=tuple(all_recovery_events),
                    )
                revised = await replan_handler.replan(
                    request=dispatcher.pending_replan_request,
                    model=current_model,
                    state=current_state,
                )
                if not isinstance(revised, ProjectRevisedExecutionContext):
                    raise ValueError("replan handler must return ProjectRevisedExecutionContext")
                if revised.state.project_id != current_state.project_id:
                    raise ValueError("revised context project identity mismatch")
                if revised.state.workspace_id != workspace_id:
                    raise ValueError("revised context workspace identity mismatch")
                if revised.state.execution_lineage_id != current_state.execution_lineage_id:
                    raise ValueError("revised context execution lineage must be preserved")
                if revised.state.plan_revision_id == current_state.plan_revision_id:
                    raise ValueError("replan must activate a new plan revision")
                if revised.state.plan_id == current_state.plan_id:
                    raise ValueError("replan must activate a new plan")
                if revised.state.plan_id != revised.model.plan_id:
                    raise ValueError("revised state/model plan identity mismatch")
                if not revised.operation_binding.matches_model(revised.model, workspace_id):
                    raise ValueError("revised operation binding does not match revised model")
                if not revised.routing_requirements.matches_model(revised.model, workspace_id):
                    raise ValueError("revised routing requirements do not match revised model")
                current_model = revised.model
                current_binding = revised.operation_binding
                current_routing = revised.routing_requirements
                current_state = revised.state
                current_resume_task_id = None
                continue

            if scheduling.status is TaskScheduleStatus.COMPLETED:
                current_state = self._completed_state(current_state)
            elif scheduling.status is TaskScheduleStatus.CHECKPOINTED:
                if not stop_at_batch_checkpoint:
                    raise ValueError("scheduler returned a batch checkpoint outside checkpoint mode")
                if all(
                    task.status is TaskStatus.COMPLETED
                    and task.verification_status is ProjectExecutionVerificationStatus.VERIFIED
                    for task in current_state.tasks
                ):
                    current_state = self._completed_state(current_state)
                else:
                    current_state = self._batch_checkpoint_state(current_state)
            state_store.save(current_state)
            return ProjectExecutionLoopResult(
                scheduling=scheduling,
                state=current_state,
                recovery_events=tuple(all_recovery_events),
            )

    @staticmethod
    def _validate_restart_revision_identity(
        *,
        state: ProjectExecutionState,
        plan_revision_id: str | None,
    ) -> None:
        if state.replan_attempts <= 0:
            return
        if plan_revision_id is None:
            raise ValueError(
                "plan_revision_id is required when resuming revised execution state"
            )
        if state.plan_revision_id != plan_revision_id:
            raise ValueError("persisted revised execution state revision does not match requested revision")

    @staticmethod
    def _validate_crash_recovery_state(
        *,
        model: ProjectExecutionModel,
        state: ProjectExecutionState,
        resume_task_id: str | None,
    ) -> None:
        if state.status is not ProjectExecutionStatus.RUNNING:
            raise ValueError("crash recovery requires a running project execution state")
        active_task_id = state.active_task_id
        if not isinstance(active_task_id, str) or not active_task_id.strip():
            raise ValueError("running execution state must identify an active task")
        active = state.task_state(active_task_id)
        if active.status is not TaskStatus.RUNNING:
            raise ValueError("running execution state active task must be RUNNING")
        if resume_task_id is not None and resume_task_id != active_task_id:
            raise ValueError("crash recovery resume task does not match active task")
        if model.task_graph.get_task(active_task_id) is None:
            raise ValueError("running execution state active task is not in the execution model")

    @staticmethod
    def _validate_resume_state(
        *,
        model: ProjectExecutionModel,
        state: ProjectExecutionState,
        resume_task_id: str | None,
    ) -> None:
        if state.status is not ProjectExecutionStatus.PAUSED:
            raise ValueError("resume requires a paused project execution state")
        if not isinstance(resume_task_id, str) or not resume_task_id.strip():
            raise ValueError("resume_task_id must be provided for paused execution")
        selected = state.task_state(resume_task_id)
        if selected.status is not TaskStatus.READY:
            raise ValueError("resume task must be explicitly ready")
        if selected.verification_status is ProjectExecutionVerificationStatus.VERIFIED:
            raise ValueError("resume task cannot already be verified")
        completed = {
            task.task_id
            for task in state.tasks
            if task.status is TaskStatus.COMPLETED
            and task.verification_status is ProjectExecutionVerificationStatus.VERIFIED
        }
        ready = model.task_graph.ready_task_ids(completed)
        if not ready:
            raise ValueError("paused execution has no canonical runnable task")
        if ready[0] != resume_task_id:
            raise ValueError("resume task is not the next canonical runnable task")

    @staticmethod
    def _validate_inputs(
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        operation_binding: ProjectExecutableOperationBinding,
        routing_requirements: ProjectTaskRoutingRequirements,
        state_store: ProjectExecutionStateStore,
        executor: ProjectTaskExecutor,
        verifier: ProjectTaskVerifier,
        request_id_prefix: str,
    ) -> None:
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if not isinstance(operation_binding, ProjectExecutableOperationBinding):
            raise ValueError("operation_binding must be ProjectExecutableOperationBinding")
        if not isinstance(routing_requirements, ProjectTaskRoutingRequirements):
            raise ValueError("routing_requirements must be ProjectTaskRoutingRequirements")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be ProjectExecutionStateStore")
        if not isinstance(executor, ProjectTaskExecutor):
            raise ValueError("executor must implement ProjectTaskExecutor")
        if not isinstance(verifier, ProjectTaskVerifier):
            raise ValueError("verifier must implement ProjectTaskVerifier")
        if not isinstance(request_id_prefix, str) or not request_id_prefix.strip():
            raise ValueError("request_id_prefix must not be empty")

    @staticmethod
    def _batch_task_ids(model: ProjectExecutionModel, batch_id: str) -> tuple[str, ...]:
        for batch in model.batches:
            if batch.id == batch_id:
                return batch.task_ids
        raise ValueError(f"unknown project batch: {batch_id}")

    @staticmethod
    def _next_batch_id(*, model: ProjectExecutionModel, state: ProjectExecutionState) -> str:
        if state.current_batch_id is None:
            raise ValueError("execution state does not identify a current batch")
        ids = [batch.id for batch in model.batches]
        try:
            index = ids.index(state.current_batch_id)
        except ValueError as exc:
            raise ValueError("execution state current batch is not in the execution model") from exc
        if index + 1 >= len(ids):
            raise ValueError("no next batch exists after the persisted checkpoint")
        return ids[index + 1]

    @staticmethod
    def _batch_checkpoint_state(state: ProjectExecutionState) -> ProjectExecutionState:
        return ProjectExecutionState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            plan_id=state.plan_id,
            status=ProjectExecutionStatus.PAUSED_AT_BATCH_CHECKPOINT,
            current_phase_id=state.current_phase_id,
            current_batch_id=state.current_batch_id,
            active_task_id=None,
            tasks=state.tasks,
            verification_status=state.verification_status,
            verification_reason=None,
            recovery_attempts=state.recovery_attempts,
            replan_attempts=state.replan_attempts,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            active_revision=state.active_revision,
            project_version=state.project_version,
            project_revision_id=state.project_revision_id,
        )

    @staticmethod
    def _completed_state(state: ProjectExecutionState) -> ProjectExecutionState:
        tasks = tuple(
            ProjectTaskExecutionState(
                task_id=task.task_id,
                status=task.status,
                attempt_count=task.attempt_count,
                last_error=task.last_error,
                verification_status=task.verification_status,
                verification_reason=task.verification_reason,
            )
            for task in state.tasks
        )
        return ProjectExecutionState(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            plan_id=state.plan_id,
            status=ProjectExecutionStatus.COMPLETED,
            current_phase_id=state.current_phase_id,
            current_batch_id=state.current_batch_id,
            active_task_id=None,
            tasks=tasks,
            verification_status=ProjectExecutionVerificationStatus.VERIFIED,
            recovery_attempts=state.recovery_attempts,
            replan_attempts=state.replan_attempts,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            active_revision=state.active_revision,
            project_version=state.project_version,
            project_revision_id=state.project_revision_id,
        )


class _ProjectTaskDispatcher:
    _logger = logging.getLogger(__name__)

    def __init__(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        operation_binding: ProjectExecutableOperationBinding,
        routing_requirements: ProjectTaskRoutingRequirements,
        state_store: ProjectExecutionStateStore,
        state: ProjectExecutionState,
        registry: ProviderRegistry,
        profiles: dict[str, CapabilityProfile],
        health: ProviderHealthTracker,
        quota: ProviderQuotaTracker,
        executor: ProjectTaskExecutor,
        verifier: ProjectTaskVerifier,
        router: ProjectTaskCapabilityRoutingBoundary,
        request_id_prefix: str,
        orchestration_policy: ProviderOrchestrationPolicy | None,
        routing_policy: RoutingPolicy | None,
        recovery_loop: VerificationDiagnosisRecoveryLoop,
        recovery_policy: RecoveryPolicy,
        resume_task_id: str | None,
        progress_callback: Callable[[str, str, bool], None] | None,
    ) -> None:
        self.model = model
        self.workspace_id = workspace_id
        self.operation_binding = operation_binding
        self.routing_requirements = routing_requirements
        self.state_store = state_store
        self.state = state
        self.registry = registry
        self.profiles = profiles
        self.health = health
        self.quota = quota
        self.executor = executor
        self.verifier = verifier
        self.router = router
        self.request_id_prefix = request_id_prefix.strip()
        self.orchestration_policy = orchestration_policy
        self.routing_policy = routing_policy
        self.recovery_loop = recovery_loop
        self.recovery_policy = recovery_policy
        self.resume_task_id = resume_task_id
        self.progress_callback = progress_callback
        self.recovery_events: list[VerificationRecoveryLoopResult] = []
        self.pending_replan_request: TaskReplanRequest | None = None

    async def dispatch(self, task: Task) -> TaskExecutionOutcome:
        while True:
            current = self.state.task_state(task.id)
            if (
                current.status is TaskStatus.COMPLETED
                and current.verification_status is ProjectExecutionVerificationStatus.VERIFIED
            ):
                return TaskExecutionOutcome(task.id, TaskStatus.COMPLETED)

            is_explicit_resume_task = self.resume_task_id == task.id
            is_crash_recovery_task = (
                is_explicit_resume_task
                and self.state.status is ProjectExecutionStatus.RUNNING
            )
            if (
                self.resume_task_id is not None
                and self.state.status is ProjectExecutionStatus.PAUSED
                and not is_explicit_resume_task
            ):
                raise ValueError("paused execution attempted to dispatch a task other than the explicit resume task")

            operation = None
            pre_reconciliation = None
            if current.status is TaskStatus.RUNNING:
                operation = self.operation_binding.resolve(task)
                discoverer = getattr(self.executor, "reconcile_unresolved", None)
                if callable(discoverer):
                    pre_reconciliation = await discoverer(
                        task=task,
                        operation=operation,
                    )
                    if pre_reconciliation is not None:
                        if pre_reconciliation.identity.task_id != task.id:
                            raise ValueError("reconciliation result task identity mismatch")
                        if pre_reconciliation.identity.plan_revision_id != self.state.plan_revision_id:
                            raise ValueError("reconciliation result revision identity mismatch")
                        if pre_reconciliation.identity.execution_lineage_id != self.state.execution_lineage_id:
                            raise ValueError("reconciliation result lineage identity mismatch")
                        is_crash_recovery_task = True

            attempt_count = (
                current.attempt_count
                if pre_reconciliation is not None
                else current.attempt_count + 1
            )
            consumption = RecoveryBudgetConsumption(
                recovery_attempts=self.state.recovery_attempts,
                retry_attempts=min(current.attempt_count, self.state.recovery_attempts),
                replan_attempts=self.state.replan_attempts,
            )
            if not is_crash_recovery_task:
                self.state = self._replace_task(
                    task.id, status=TaskStatus.RUNNING, attempt_count=attempt_count,
                    last_error=None, verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                    verification_reason=None, status_override=ProjectExecutionStatus.RUNNING,
                    active_task_id=task.id, recovery_attempts=consumption.recovery_attempts,
                    replan_attempts=consumption.replan_attempts,
                )
                self.state_store.save(self.state)

            if pre_reconciliation is not None:
                if pre_reconciliation.effect is EffectClassification.EFFECT_PRESENT:
                    execution = ProjectTaskExecutionResult(TaskStatus.COMPLETED)
                elif pre_reconciliation.effect is EffectClassification.EFFECT_ABSENT:
                    recovered = await self._recover_or_stop(
                        task=task,
                        attempt_count=attempt_count,
                        execution_status=DiagnosisExecutionStatus.FAILED,
                        execution_reason="reconciled_effect_absent",
                        verification=None,
                        consumption=consumption,
                    )
                    if recovered is not None:
                        return recovered
                    continue
                else:
                    execution = ProjectTaskExecutionResult(
                        TaskStatus.BLOCKED,
                        "operation_outcome_unknown_requires_reconciliation",
                    )
                    self.state = self._replace_task(
                        task.id,
                        status=TaskStatus.BLOCKED,
                        attempt_count=attempt_count,
                        last_error=execution.reason,
                        verification_status=ProjectExecutionVerificationStatus.BLOCKED,
                        verification_reason=execution.reason,
                        status_override=ProjectExecutionStatus.BLOCKED,
                        active_task_id=None,
                        recovery_attempts=consumption.recovery_attempts,
                        replan_attempts=consumption.replan_attempts,
                    )
                    self.state_store.save(self.state)
                    return TaskExecutionOutcome(
                        task.id,
                        TaskStatus.BLOCKED,
                        execution.reason,
                    )
            else:
                try:
                    if operation is None:
                        operation = self.operation_binding.resolve(task)
                    routing = self.router.route_task(
                        model=self.model, operation_binding=self.operation_binding,
                        routing_requirements=self.routing_requirements, task=task,
                        registry=self.registry, profiles=self.profiles, health=self.health,
                        quota=self.quota, request_id=f"{self.request_id_prefix}:{task.id}:{attempt_count}",
                        orchestration_policy=self.orchestration_policy, routing_policy=self.routing_policy,
                    )
                except Exception as exc:
                    reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_routing_failed"
                    recovered = await self._recover_or_stop(
                        task=task, attempt_count=attempt_count, execution_status=DiagnosisExecutionStatus.FAILED,
                        execution_reason=reason, verification=None, consumption=consumption,
                    )
                    if recovered is not None:
                        return recovered
                    continue

                routing_outcome = getattr(routing, "outcome", None)
                routing_session = getattr(routing_outcome, "session", None)
                routing_decision = getattr(routing_outcome, "routing_decision", None)
                self._logger.info(
                    "E2E ROUTING request=%s task=%s operation=%s routable=%s provider=%s reason=%s",
                    self.request_id_prefix,
                    task.id,
                    operation.kind.value if operation is not None else None,
                    routing.routable,
                    getattr(routing_session, "provider_id", None),
                    getattr(routing_decision, "blocked_reason", None) if not routing.routable else "selected",
                )

                if not routing.routable:
                    reason = routing.outcome.routing_decision.blocked_reason or "task_not_routable"
                    recovered = await self._recover_or_stop(
                        task=task, attempt_count=attempt_count, execution_status=DiagnosisExecutionStatus.BLOCKED,
                        execution_reason=reason, verification=None, consumption=consumption,
                    )
                    if recovered is not None:
                        return recovered
                    continue

                self._notify_progress(task, operation, active=True)
                try:
                    self._logger.info("E2E PROVIDER_OR_ACTION_EXECUTION START request=%s task=%s operation=%s", self.request_id_prefix, task.id, operation.kind.value)
                    execution = await self.executor.execute(task=task, operation=operation, routing=routing)
                    self._logger.info("E2E PROVIDER_OR_ACTION_EXECUTION RESULT request=%s task=%s status=%s reason=%s", self.request_id_prefix, task.id, execution.status.value, execution.reason)
                except Exception as exc:
                    self._notify_progress(task, operation, active=False)
                    if is_crash_recovery_task:
                        raise
                    reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_execution_failed"
                    recovered = await self._recover_or_stop(
                        task=task, attempt_count=attempt_count, execution_status=DiagnosisExecutionStatus.FAILED,
                        execution_reason=reason, verification=None, consumption=consumption,
                    )
                    if recovered is not None:
                        return recovered
                    continue

            if is_crash_recovery_task:
                refreshed = self.state_store.load()
                if refreshed is None:
                    raise ValueError("resumed execution state disappeared after lifecycle resume")
                self.state = refreshed
                if execution.status is TaskStatus.CANCELLED:
                    return TaskExecutionOutcome(
                        task.id,
                        TaskStatus.CANCELLED,
                        execution.reason or "task_cancelled",
                    )

            if execution.status is TaskStatus.CANCELLED:
                self._notify_progress(task, operation, active=False)
                if self.state.status is not ProjectExecutionStatus.PAUSED:
                    self.state = self._replace_task(
                        task.id,
                        status=TaskStatus.READY,
                        attempt_count=attempt_count,
                        last_error=None,
                        verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
                        verification_reason=None,
                        status_override=ProjectExecutionStatus.PAUSED,
                        active_task_id=None,
                        recovery_attempts=consumption.recovery_attempts,
                        replan_attempts=consumption.replan_attempts,
                    )
                    self.state_store.save(self.state)
                return TaskExecutionOutcome(
                    task.id,
                    TaskStatus.CANCELLED,
                    execution.reason or "task_cancelled",
                )

            if (
                execution.status is TaskStatus.BLOCKED
                and execution.reason == "operation_outcome_unknown_requires_reconciliation"
            ):
                reconciler = getattr(self.executor, "reconcile_unknown", None)
                if callable(reconciler):
                    reconciliation = await reconciler(task=task, operation=operation)
                else:
                    reconciliation = None

                if reconciliation is not None:
                    if reconciliation.identity.task_id != task.id:
                        raise ValueError("reconciliation result task identity mismatch")
                    if reconciliation.identity.plan_revision_id != self.state.plan_revision_id:
                        raise ValueError("reconciliation result revision identity mismatch")
                    if reconciliation.identity.execution_lineage_id != self.state.execution_lineage_id:
                        raise ValueError("reconciliation result lineage identity mismatch")

                    if reconciliation.effect is EffectClassification.EFFECT_PRESENT:
                        execution = ProjectTaskExecutionResult(TaskStatus.COMPLETED)
                    elif reconciliation.effect is EffectClassification.EFFECT_ABSENT:
                        recovered = await self._recover_or_stop(
                            task=task,
                            attempt_count=attempt_count,
                            execution_status=DiagnosisExecutionStatus.FAILED,
                            execution_reason="reconciled_effect_absent",
                            verification=None,
                            consumption=consumption,
                        )
                        if recovered is not None:
                            return recovered
                        continue
                    else:
                        reconciliation = None

                if reconciliation is None:
                    self.state = self._replace_task(
                        task.id,
                        status=TaskStatus.BLOCKED,
                        attempt_count=attempt_count,
                        last_error=execution.reason,
                        verification_status=ProjectExecutionVerificationStatus.BLOCKED,
                        verification_reason=execution.reason,
                        status_override=ProjectExecutionStatus.BLOCKED,
                        active_task_id=None,
                        recovery_attempts=consumption.recovery_attempts,
                        replan_attempts=consumption.replan_attempts,
                    )
                    self.state_store.save(self.state)
                    return TaskExecutionOutcome(
                        task.id,
                        TaskStatus.BLOCKED,
                        execution.reason,
                    )

            if execution.status is not TaskStatus.COMPLETED:
                self._notify_progress(task, operation, active=False)
                reason = execution.reason or f"task_{execution.status.value}"
                status = (
                    DiagnosisExecutionStatus.BLOCKED if execution.status is TaskStatus.BLOCKED
                    else DiagnosisExecutionStatus.CANCELLED if execution.status is TaskStatus.CANCELLED
                    else DiagnosisExecutionStatus.FAILED
                )
                recovered = await self._recover_or_stop(
                    task=task, attempt_count=attempt_count, execution_status=status,
                    execution_reason=reason, verification=None, consumption=consumption,
                )
                if recovered is not None:
                    return recovered
                continue

            self._notify_progress(task, operation, active=True, verification=True)
            try:
                verification = await self.verifier.verify(task=task, operation=operation, execution=execution)
            except Exception as exc:
                reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_verification_failed"
                verification = ProjectTaskVerificationResult(ProjectExecutionVerificationStatus.FAILED, reason)

            self._logger.info("E2E VERIFICATION request=%s task=%s status=%s reason=%s", self.request_id_prefix, task.id, verification.status.value, verification.reason)

            if verification.status is not ProjectExecutionVerificationStatus.VERIFIED:
                self._notify_progress(task, operation, active=False)
                reason = verification.reason or f"verification_{verification.status.value}"
                verification_result = verification.verification or self._synthetic_verification(task, verification.status, reason)
                recovered = await self._recover_or_stop(
                    task=task, attempt_count=attempt_count, execution_status=DiagnosisExecutionStatus.COMPLETED,
                    execution_reason="task_execution_completed", verification=verification_result,
                    consumption=consumption,
                )
                if recovered is not None:
                    return recovered
                continue

            success_verification = verification.verification or self._synthetic_verification(
                task, ProjectExecutionVerificationStatus.VERIFIED, "all_acceptance_criteria_satisfied"
            )
            success = self.recovery_loop.evaluate(
                request_id=f"{self.request_id_prefix}:{task.id}:{attempt_count}",
                task=task, execution_status=DiagnosisExecutionStatus.COMPLETED,
                execution_reason="task_execution_completed", verification_result=success_verification,
                budget_consumption=consumption, policy=self.recovery_policy,
            )
            self.recovery_events.append(success)
            self._notify_progress(task, operation, active=False)
            self.state = self._replace_task(
                task.id, status=TaskStatus.COMPLETED, attempt_count=attempt_count,
                last_error=None, verification_status=ProjectExecutionVerificationStatus.VERIFIED,
                verification_reason=None, status_override=ProjectExecutionStatus.PAUSED,
                active_task_id=None, recovery_attempts=consumption.recovery_attempts,
                replan_attempts=consumption.replan_attempts,
            )
            self.state_store.save(self.state)
            if is_explicit_resume_task or is_crash_recovery_task:
                self.resume_task_id = None
            return TaskExecutionOutcome(task.id, TaskStatus.COMPLETED)

    def _notify_progress(
        self,
        task: Task,
        operation: ProjectExecutableOperation,
        *,
        active: bool,
        verification: bool = False,
    ) -> None:
        if self.progress_callback is None:
            return
        label = self._progress_label(task, operation, verification=verification)
        try:
            self.progress_callback(task.id, label, active)
        except Exception:
            return

    @staticmethod
    def _progress_label(task: Task, operation: ProjectExecutableOperation, *, verification: bool) -> str:
        title = task.title.strip() if isinstance(task.title, str) else ""
        prefix = f"در حال انجام: {title}" if title else "در حال انجام کار..."
        if verification:
            return f"{prefix} — در حال بررسی نتیجه..."
        kind = operation.kind.value
        if kind == "provider_execution":
            return f"{prefix} — در حال کار با هوش مصنوعی..."
        if kind == "project_bootstrap":
            return f"{prefix} — در حال ساخت پروژه..."
        if kind == "project_verification":
            return f"{prefix} — در حال بررسی پروژه..."
        if kind == "test_verification":
            return f"{prefix} — در حال اجرای تست‌ها..."
        if kind == "application_run":
            return f"{prefix} — در حال اجرای برنامه..."
        if kind == "ide_open":
            return f"{prefix} — در حال باز کردن پروژه..."
        if kind == "action_execution":
            request = operation.action_request
            action_name = request.name if request is not None else "action"
            return f"{prefix} — در حال اجرای {action_name}..."
        return f"{prefix} — در حال انجام عملیات..."

    async def _recover_or_stop(
        self, *, task: Task, attempt_count: int, execution_status: DiagnosisExecutionStatus,
        execution_reason: str, verification: VerificationResult | None,
        consumption: RecoveryBudgetConsumption,
    ) -> TaskExecutionOutcome | None:
        decision = self.recovery_loop.evaluate(
            request_id=f"{self.request_id_prefix}:{task.id}:{attempt_count}",
            task=task, execution_status=execution_status, execution_reason=execution_reason,
            verification_result=verification, budget_consumption=consumption, policy=self.recovery_policy,
        )
        self.recovery_events.append(decision)
        if decision.status is VerificationRecoveryLoopStatus.REPLAN:
            integration = decision.integration.replan
            if integration is None:
                raise ValueError("REPLAN recovery result must carry a TaskReplanRequest")
            self.pending_replan_request = integration

        if decision.status is VerificationRecoveryLoopStatus.REPLAN:
            consumption = decision.recovery.budget_consumption
            self.state = self._replace_task(
                task.id, status=TaskStatus.FAILED, attempt_count=attempt_count,
                last_error=execution_reason, verification_status=(
                    ProjectExecutionVerificationStatus.FAILED
                    if verification is None else {
                        VerificationStatus.VERIFIED: ProjectExecutionVerificationStatus.VERIFIED,
                        VerificationStatus.FAILED: ProjectExecutionVerificationStatus.FAILED,
                        VerificationStatus.BLOCKED: ProjectExecutionVerificationStatus.BLOCKED,
                    }[verification.status]
                ), verification_reason=execution_reason,
                status_override=ProjectExecutionStatus.PAUSED,
                active_task_id=None,
                recovery_attempts=consumption.recovery_attempts,
                # Replan attempt is consumed only when the revised state is
                # durably activated; the parent revision remains active during
                # the handoff and admission window.
                replan_attempts=self.state.replan_attempts,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, TaskStatus.FAILED, execution_reason)

        if decision.status is VerificationRecoveryLoopStatus.RETRY:
            self.resume_task_id = None
            next_consumption = decision.recovery.budget_consumption
            # Preserve the recovery budget across a successful retry so the
            # persisted project state records that recovery was consumed.
            self.state = self._replace_task(
                task.id, status=TaskStatus.PENDING, attempt_count=attempt_count,
                last_error=execution_reason, verification_status=(
                    ProjectExecutionVerificationStatus.FAILED
                    if verification is None else {
                        VerificationStatus.VERIFIED: ProjectExecutionVerificationStatus.VERIFIED,
                        VerificationStatus.FAILED: ProjectExecutionVerificationStatus.FAILED,
                        VerificationStatus.BLOCKED: ProjectExecutionVerificationStatus.BLOCKED,
                    }[verification.status]
                ), verification_reason=execution_reason, status_override=ProjectExecutionStatus.PAUSED,
                active_task_id=None, recovery_attempts=next_consumption.recovery_attempts,
                replan_attempts=next_consumption.replan_attempts,
            )
            self.state_store.save(self.state)
            return None

        project_status = (
            ProjectExecutionStatus.BLOCKED
            if decision.status is VerificationRecoveryLoopStatus.BLOCKED
            else ProjectExecutionStatus.FAILED
        )
        task_status = TaskStatus.BLOCKED if project_status is ProjectExecutionStatus.BLOCKED else TaskStatus.FAILED
        verification_status = (
            ProjectExecutionVerificationStatus.BLOCKED
            if verification is not None and verification.status is VerificationStatus.BLOCKED
            else ProjectExecutionVerificationStatus.FAILED
        )
        self.state = self._replace_task(
            task.id, status=task_status, attempt_count=attempt_count,
            last_error=decision.diagnosis.reason, verification_status=verification_status,
            verification_reason=decision.diagnosis.reason, status_override=project_status,
            active_task_id=None, recovery_attempts=decision.recovery.budget_consumption.recovery_attempts,
            replan_attempts=decision.recovery.budget_consumption.replan_attempts,
        )
        self.state_store.save(self.state)
        return TaskExecutionOutcome(task.id, task_status, decision.diagnosis.reason)

    @staticmethod
    def _synthetic_verification(
        task: Task, status: ProjectExecutionVerificationStatus, reason: str
    ) -> VerificationResult:
        return VerificationResult(
            status={
                ProjectExecutionVerificationStatus.VERIFIED: VerificationStatus.VERIFIED,
                ProjectExecutionVerificationStatus.FAILED: VerificationStatus.FAILED,
                ProjectExecutionVerificationStatus.BLOCKED: VerificationStatus.BLOCKED,
            }[status],
            mission_id=task.mission_id, project_id=task.project_id, task_id=task.id,
            acceptance_criteria=task.acceptance_criteria, evidence=(), terminal_reason=reason,
        )

    def _replace_task(
        self,
        task_id: str,
        *,
        status: TaskStatus,
        attempt_count: int,
        last_error: str | None,
        verification_status: ProjectExecutionVerificationStatus,
        verification_reason: str | None,
        status_override: ProjectExecutionStatus,
        active_task_id: str | None = None,
        recovery_attempts: int | None = None,
        replan_attempts: int | None = None,
    ) -> ProjectExecutionState:
        tasks = tuple(
            ProjectTaskExecutionState(
                task_id=item.task_id,
                status=status if item.task_id == task_id else item.status,
                attempt_count=attempt_count if item.task_id == task_id else item.attempt_count,
                last_error=last_error if item.task_id == task_id else item.last_error,
                verification_status=(
                    verification_status if item.task_id == task_id else item.verification_status
                ),
                verification_reason=(
                    verification_reason if item.task_id == task_id else item.verification_reason
                ),
            )
            for item in self.state.tasks
        )
        phase_id, batch_id = self._task_location(task_id)
        return ProjectExecutionState(
            project_id=self.state.project_id,
            workspace_id=self.state.workspace_id,
            plan_id=self.state.plan_id,
            status=status_override,
            current_phase_id=phase_id,
            current_batch_id=batch_id,
            active_task_id=(
                task_id if status is TaskStatus.RUNNING else active_task_id
            ),
            tasks=tasks,
            verification_status=(
                ProjectExecutionVerificationStatus.NOT_STARTED
                if status_override is ProjectExecutionStatus.RUNNING
                else (
                    verification_status
                    if status_override in {
                        ProjectExecutionStatus.FAILED,
                        ProjectExecutionStatus.BLOCKED,
                    }
                    else self.state.verification_status
                )
            ),
            verification_reason=(
                verification_reason
                if status_override in {
                    ProjectExecutionStatus.FAILED,
                    ProjectExecutionStatus.BLOCKED,
                }
                else None
            ),
            recovery_attempts=self.state.recovery_attempts if recovery_attempts is None else recovery_attempts,
            replan_attempts=self.state.replan_attempts if replan_attempts is None else replan_attempts,
            plan_revision_id=self.state.plan_revision_id,
            execution_lineage_id=self.state.execution_lineage_id,
            active_revision=self.state.active_revision,
            project_version=self.state.project_version,
            project_revision_id=self.state.project_revision_id,
        )

    def _task_location(self, task_id: str) -> tuple[str, str]:
        for batch in self.model.batches:
            if task_id in batch.task_ids:
                return batch.phase_id, batch.id
        raise ValueError(f"task is not assigned to a project batch: {task_id}")