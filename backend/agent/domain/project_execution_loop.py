from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from agent.domain.models import Task, TaskStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationBinding,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)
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


class ProjectExecutionLoop:
    """Bounded composition of scheduling, routing, execution, verification and state."""

    def __init__(
        self,
        *,
        scheduler: DeterministicTaskScheduler | None = None,
        router: ProjectTaskCapabilityRoutingBoundary | None = None,
    ) -> None:
        self._scheduler = scheduler or DeterministicTaskScheduler()
        self._router = router or ProjectTaskCapabilityRoutingBoundary()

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
        if state is None:
            state = ProjectExecutionState.initial(model, workspace_id=workspace_id)
            state_store.save(state)
        elif not state.matches_model(model, workspace_id=workspace_id):
            raise ValueError("persisted execution state does not match project model")

        if state.status is not ProjectExecutionStatus.INITIALIZED:
            raise ValueError("execution loop requires an initialized project state")

        dispatcher = _ProjectTaskDispatcher(
            model=model,
            workspace_id=workspace_id,
            operation_binding=operation_binding,
            routing_requirements=routing_requirements,
            state_store=state_store,
            state=state,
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
        )
        scheduling = await self._scheduler.run(
            graph=model.task_graph,
            dispatcher=dispatcher,
        )
        state = dispatcher.state
        if scheduling.status is TaskScheduleStatus.COMPLETED:
            state = self._completed_state(state)
        state_store.save(state)
        return ProjectExecutionLoopResult(scheduling=scheduling, state=state)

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
        )


class _ProjectTaskDispatcher:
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

    async def dispatch(self, task: Task) -> TaskExecutionOutcome:
        current = self.state.task_state(task.id)
        attempt_count = current.attempt_count + 1
        self.state = self._replace_task(
            task.id,
            status=TaskStatus.RUNNING,
            attempt_count=attempt_count,
            last_error=None,
            verification_status=ProjectExecutionVerificationStatus.NOT_STARTED,
            verification_reason=None,
            status_override=ProjectExecutionStatus.RUNNING,
        )
        self.state_store.save(self.state)

        try:
            operation = self.operation_binding.resolve(task)
            routing = self.router.route_task(
                model=self.model,
                operation_binding=self.operation_binding,
                routing_requirements=self.routing_requirements,
                task=task,
                registry=self.registry,
                profiles=self.profiles,
                health=self.health,
                quota=self.quota,
                request_id=f"{self.request_id_prefix}:{task.id}:{attempt_count}",
                orchestration_policy=self.orchestration_policy,
                routing_policy=self.routing_policy,
            )
        except Exception as exc:
            reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_routing_failed"
            self.state = self._replace_task(
                task.id,
                status=TaskStatus.FAILED,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=ProjectExecutionVerificationStatus.FAILED,
                verification_reason=reason,
                status_override=ProjectExecutionStatus.FAILED,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, TaskStatus.FAILED, reason)

        if not routing.routable:
            reason = routing.outcome.routing_decision.blocked_reason or "task_not_routable"
            self.state = self._replace_task(
                task.id,
                status=TaskStatus.BLOCKED,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=ProjectExecutionVerificationStatus.BLOCKED,
                verification_reason=reason,
                status_override=ProjectExecutionStatus.BLOCKED,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, TaskStatus.BLOCKED, reason)

        try:
            execution = await self.executor.execute(
                task=task,
                operation=operation,
                routing=routing,
            )
        except Exception as exc:
            reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_execution_failed"
            self.state = self._replace_task(
                task.id,
                status=TaskStatus.FAILED,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=ProjectExecutionVerificationStatus.FAILED,
                verification_reason=reason,
                status_override=ProjectExecutionStatus.FAILED,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, TaskStatus.FAILED, reason)

        if execution.status is not TaskStatus.COMPLETED:
            reason = execution.reason or f"task_{execution.status.value}"
            verification_status = (
                ProjectExecutionVerificationStatus.BLOCKED
                if execution.status is TaskStatus.BLOCKED
                else ProjectExecutionVerificationStatus.FAILED
            )
            project_status = (
                ProjectExecutionStatus.BLOCKED
                if execution.status is TaskStatus.BLOCKED
                else ProjectExecutionStatus.FAILED
            )
            self.state = self._replace_task(
                task.id,
                status=execution.status,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=verification_status,
                verification_reason=reason,
                status_override=project_status,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, execution.status, reason)

        try:
            verification = await self.verifier.verify(
                task=task,
                operation=operation,
                execution=execution,
            )
        except Exception as exc:
            reason = str(exc).strip()[:MAX_EXECUTION_REASON_LENGTH] or "task_verification_failed"
            self.state = self._replace_task(
                task.id,
                status=TaskStatus.FAILED,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=ProjectExecutionVerificationStatus.FAILED,
                verification_reason=reason,
                status_override=ProjectExecutionStatus.FAILED,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(task.id, TaskStatus.FAILED, reason)

        if verification.status is not ProjectExecutionVerificationStatus.VERIFIED:
            reason = verification.reason or f"verification_{verification.status.value}"
            project_status = (
                ProjectExecutionStatus.BLOCKED
                if verification.status is ProjectExecutionVerificationStatus.BLOCKED
                else ProjectExecutionStatus.FAILED
            )
            self.state = self._replace_task(
                task.id,
                status=TaskStatus.BLOCKED if project_status is ProjectExecutionStatus.BLOCKED else TaskStatus.FAILED,
                attempt_count=attempt_count,
                last_error=reason,
                verification_status=verification.status,
                verification_reason=reason,
                status_override=project_status,
                active_task_id=None,
            )
            self.state_store.save(self.state)
            return TaskExecutionOutcome(
                task.id,
                TaskStatus.BLOCKED if project_status is ProjectExecutionStatus.BLOCKED else TaskStatus.FAILED,
                reason,
            )

        self.state = self._replace_task(
            task.id,
            status=TaskStatus.COMPLETED,
            attempt_count=attempt_count,
            last_error=None,
            verification_status=ProjectExecutionVerificationStatus.VERIFIED,
            verification_reason=None,
            status_override=ProjectExecutionStatus.PAUSED,
            active_task_id=None,
        )
        self.state_store.save(self.state)
        return TaskExecutionOutcome(task.id, TaskStatus.COMPLETED)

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
            recovery_attempts=self.state.recovery_attempts,
            replan_attempts=self.state.replan_attempts,
        )

    def _task_location(self, task_id: str) -> tuple[str, str]:
        for batch in self.model.batches:
            if task_id in batch.task_ids:
                return batch.phase_id, batch.id
        raise ValueError(f"task is not assigned to a project batch: {task_id}")
