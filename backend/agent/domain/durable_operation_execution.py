from __future__ import annotations

import json
from hashlib import sha256
from collections.abc import Callable
from dataclasses import replace

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.domain.models import Task, TaskStatus
from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_outcome import OperationOutcomeStatus
from agent.domain.project_executable_operation import (
    ProjectExecutableOperation,
    ProjectExecutableOperationKind,
)
from agent.domain.project_execution_loop import (
    ProjectTaskExecutionResult,
    ProjectTaskExecutor,
)
from agent.domain.project_execution_model import ProjectExecutionModel
from agent.project.operation_intent_persistence import OperationIntentStore
from agent.project.operation_outcome_persistence import OperationOutcomeStore
from agent.project.project_execution_state_persistence import ProjectExecutionStateStore
from agent.side_effect_classification import ActionSideEffectClassifier
from agent.domain.project_task_routing import ProjectTaskRoutingResult
from agent.domain.operation_precondition import DirectoryPrecondition, FilePrecondition, MovePrecondition
from agent.domain.side_effect_reconciliation import ReconciliationResult, OperationIdentity


class DurableOperationExecutionBoundary:
    """Crash-safe outcome boundary composed around the canonical task executor."""

    def __init__(
        self,
        *,
        model: ProjectExecutionModel,
        workspace_id: str,
        state_store: ProjectExecutionStateStore,
        intent_store: OperationIntentStore,
        outcome_store: OperationOutcomeStore,
        executor: ProjectTaskExecutor,
        request_resolver: Callable[
            [Task, ProjectExecutableOperation], ActionRequest | None
        ],
        reconciliation_handler: Callable[[OperationIntent, object], ReconciliationResult] | None = None,
        filesystem_precondition_resolver: Callable[[OperationIntent], FilePrecondition | DirectoryPrecondition | MovePrecondition | None] | None = None,
    ) -> None:
        if not isinstance(model, ProjectExecutionModel):
            raise ValueError("model must be a ProjectExecutionModel")
        if not isinstance(workspace_id, str) or not workspace_id.strip():
            raise ValueError("workspace_id must not be empty")
        if not isinstance(state_store, ProjectExecutionStateStore):
            raise ValueError("state_store must be a ProjectExecutionStateStore")
        if not isinstance(intent_store, OperationIntentStore):
            raise ValueError("intent_store must be an OperationIntentStore")
        if not isinstance(outcome_store, OperationOutcomeStore):
            raise ValueError("outcome_store must be an OperationOutcomeStore")
        if not isinstance(executor, ProjectTaskExecutor):
            raise ValueError("executor must implement ProjectTaskExecutor")
        if not callable(request_resolver):
            raise ValueError("request_resolver must be callable")
        self._model = model
        self._workspace_id = workspace_id
        self._state_store = state_store
        self._intent_store = intent_store
        self._outcome_store = outcome_store
        self._executor = executor
        self._request_resolver = request_resolver
        if filesystem_precondition_resolver is not None and not callable(filesystem_precondition_resolver):
            raise ValueError("filesystem_precondition_resolver must be callable")
        self._filesystem_precondition_resolver = filesystem_precondition_resolver
        self._reconciliation_handler = reconciliation_handler
        self._last_unknown: tuple[OperationIntent, object] | None = None

    async def reconcile_unresolved(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
    ) -> ReconciliationResult | None:
        """Discover and reconcile one unresolved operation for the active execution context."""
        state = self._state_store.load()
        if state is None:
            raise ValueError("unresolved operation recovery requires persisted project state")
        if state.project_id != self._model.project_id or state.workspace_id != self._workspace_id:
            raise ValueError("unresolved operation recovery state identity mismatch")
        if not state.plan_revision_id or not state.execution_lineage_id:
            raise ValueError("unresolved operation recovery requires explicit revision and lineage identity")

        request = self._request_resolver(task, operation)
        if request is None:
            raise ValueError("unresolved operation recovery requires a canonical ActionRequest")
        normalized = ActionProtocol.normalize(request)
        if normalized is None or normalized != request:
            raise ValueError("unresolved operation recovery requires a canonical ActionRequest")

        candidates: list[tuple[OperationIntent, object]] = []
        for outcome in self._outcome_store.load_unresolved():
            if (
                outcome.project_id != state.project_id
                or outcome.workspace_id != state.workspace_id
                or outcome.task_id != task.id
                or outcome.plan_id != state.plan_id
                or outcome.plan_revision_id != state.plan_revision_id
                or outcome.execution_lineage_id != state.execution_lineage_id
            ):
                continue

            intent = self._intent_store.load(outcome.operation_id)
            if intent is None:
                raise ValueError("unresolved operation outcome is missing its durable intent")
            if (
                intent.project_id != outcome.project_id
                or intent.workspace_id != outcome.workspace_id
                or intent.task_id != outcome.task_id
                or intent.plan_id != outcome.plan_id
                or intent.plan_revision_id != outcome.plan_revision_id
                or intent.execution_lineage_id != outcome.execution_lineage_id
                or intent.attempt != outcome.attempt
                or intent.operation_id != outcome.operation_id
                or intent.action_name != request.name
                or intent.parameters_fingerprint != self._parameters_fingerprint(request)
            ):
                raise ValueError("unresolved operation identity does not match active execution context")
            candidates.append((intent, outcome))

        if not candidates:
            return None
        if len(candidates) > 1:
            raise ValueError("multiple unresolved operations match the active execution context")

        if self._reconciliation_handler is None:
            raise ValueError("unresolved operation recovery requires a reconciliation handler")

        intent, outcome = candidates[0]
        if outcome.status is OperationOutcomeStatus.IN_PROGRESS:
            outcome = self._outcome_store.mark_unknown(
                intent,
                reason="restart_or_crash_left_operation_in_progress",
            )
        self._last_unknown = (intent, outcome)
        result = self._reconciliation_handler(intent, outcome)
        if not isinstance(result, ReconciliationResult):
            raise ValueError("reconciliation handler must return ReconciliationResult")
        if result.identity != OperationIdentity.from_intent(intent):
            raise ValueError("reconciliation identity mismatch")
        return result

    async def execute(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
        routing: ProjectTaskRoutingResult,
    ) -> ProjectTaskExecutionResult:
        # Provider execution is orchestration, not a Workspace side effect.
        # Its provider response is canonicalized and executed through
        # ActionProtocol/ActionExecutor inside the provider task executor.
        # Do not force this non-Action operation through the durable
        # ActionRequest intent/outcome boundary.
        if operation.kind is ProjectExecutableOperationKind.PROVIDER_EXECUTION:
            return await self._executor.execute(
                task=task,
                operation=operation,
                routing=routing,
            )

        request = self._request_resolver(task, operation)
        if request is None:
            raise ValueError("durable operation execution requires a canonical ActionRequest")
        normalized = ActionProtocol.normalize(request)
        if normalized is None or normalized != request:
            raise ValueError("durable operation execution requires a canonical ActionRequest")

        state = self._state_store.load()
        if state is None:
            raise ValueError("durable operation execution requires persisted project state")
        if state.project_id != self._model.project_id or state.workspace_id != self._workspace_id:
            raise ValueError("durable operation execution state identity mismatch")
        if not state.plan_revision_id or not state.execution_lineage_id:
            raise ValueError("durable operation execution requires explicit revision and lineage identity")

        task_state = state.task_state(task.id)
        attempt = task_state.attempt_count
        if task_state.status is not TaskStatus.RUNNING:
            raise ValueError("durable operation execution requires a persisted RUNNING task")
        operation_id = self._operation_id(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            task_id=task.id,
            plan_id=state.plan_id,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            action_name=request.name,
            parameters_fingerprint=self._parameters_fingerprint(request),
            attempt=attempt,
        )
        intent = OperationIntent.from_request(
            project_id=state.project_id,
            workspace_id=state.workspace_id,
            task_id=task.id,
            plan_id=state.plan_id,
            plan_revision_id=state.plan_revision_id,
            execution_lineage_id=state.execution_lineage_id,
            operation_id=operation_id,
            request=request,
            attempt=attempt,
        )
        classification = ActionSideEffectClassifier.classify(request)
        existing_intent = self._intent_store.load(intent.operation_id)
        if existing_intent is not None:
            intent = existing_intent
        else:
            if request.name in {"create_file", "write_file", "delete_file", "move_file", "command"} and self._filesystem_precondition_resolver is not None:
                try:
                    precondition = self._filesystem_precondition_resolver(intent)
                except Exception as exc:
                    raise ValueError("filesystem precondition snapshot failed before side effect window") from exc
                if precondition is not None and not isinstance(precondition, (FilePrecondition, DirectoryPrecondition, MovePrecondition)):
                    raise ValueError("filesystem precondition resolver returned an invalid value")
                intent = replace(intent, filesystem_precondition=precondition)
            self._intent_store.record_intent(intent)
        outcome = self._outcome_store.ensure_not_started(
            intent=intent,
            classification=classification,
        )
        if outcome.status is OperationOutcomeStatus.IN_PROGRESS:
            self._outcome_store.mark_unknown(
                intent,
                reason="restart_or_crash_left_operation_in_progress",
            )
            self._last_unknown = (intent, self._outcome_store.load(intent.operation_id, intent.attempt))
            return ProjectTaskExecutionResult(
                status=TaskStatus.BLOCKED,
                reason="operation_outcome_unknown_requires_reconciliation",
            )
        if outcome.status is OperationOutcomeStatus.UNKNOWN:
            self._last_unknown = (intent, outcome)
            return ProjectTaskExecutionResult(
                status=TaskStatus.BLOCKED,
                reason="operation_outcome_unknown_requires_reconciliation",
            )
        if outcome.status is OperationOutcomeStatus.SUCCEEDED:
            return ProjectTaskExecutionResult(status=TaskStatus.COMPLETED)
        if outcome.status is OperationOutcomeStatus.FAILED:
            return ProjectTaskExecutionResult(
                status=TaskStatus.FAILED,
                reason=outcome.reason or "durable_operation_failed",
            )

        self._outcome_store.mark_in_progress(intent)
        try:
            result = await self._executor.execute(
                task=task,
                operation=operation,
                routing=routing,
            )
        except Exception:
            self._outcome_store.mark_unknown(
                intent,
                reason="execution_exception_after_in_progress",
            )
            self._last_unknown = (intent, self._outcome_store.load(intent.operation_id, intent.attempt))
            return ProjectTaskExecutionResult(
                status=TaskStatus.BLOCKED,
                reason="operation_outcome_unknown_requires_reconciliation",
            )
        except BaseException:
            self._outcome_store.mark_unknown(
                intent,
                reason="execution_exception_after_in_progress",
            )
            self._last_unknown = (intent, self._outcome_store.load(intent.operation_id, intent.attempt))
            raise

        if result.status is TaskStatus.COMPLETED:
            self._outcome_store.mark_succeeded(intent)
        elif result.status in {TaskStatus.FAILED, TaskStatus.BLOCKED, TaskStatus.CANCELLED}:
            self._outcome_store.mark_failed(
                intent,
                reason=result.reason or f"task_{result.status.value}",
            )
        else:
            self._outcome_store.mark_unknown(
                intent,
                reason="executor_returned_non_terminal_result",
            )
            return ProjectTaskExecutionResult(
                status=TaskStatus.BLOCKED,
                reason="operation_outcome_unknown_requires_reconciliation",
            )
        return result

    @staticmethod
    def _operation_id(
        *,
        project_id: str,
        workspace_id: str,
        task_id: str,
        plan_id: str,
        plan_revision_id: str,
        execution_lineage_id: str,
        action_name: str,
        parameters_fingerprint: str,
        attempt: int,
    ) -> str:
        material = "\x1f".join(
            (
                project_id,
                workspace_id,
                task_id,
                plan_id,
                plan_revision_id,
                execution_lineage_id,
                action_name,
                parameters_fingerprint,
                str(attempt),
            )
        )
        return "op-" + sha256(material.encode("utf-8")).hexdigest()

    @staticmethod
    def _parameters_fingerprint(request: ActionRequest) -> str:
        normalized = ActionProtocol.normalize(request)
        if normalized is None or normalized != request:
            raise ValueError("operation request must be canonical")
        try:
            encoded = json.dumps(
                normalized.parameters,
                ensure_ascii=True,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("operation parameters are not canonically serializable") from exc
        return sha256(encoded.encode("utf-8")).hexdigest()

    async def reconcile_unknown(
        self,
        *,
        task: Task,
        operation: ProjectExecutableOperation,
    ) -> ReconciliationResult | None:
        """Return evidence-only reconciliation for the last unresolved operation."""
        if self._reconciliation_handler is None or self._last_unknown is None:
            return None
        intent, outcome = self._last_unknown
        if intent.task_id != task.id:
            raise ValueError("reconciliation task identity mismatch")
        if intent.plan_id != self._model.plan_id:
            raise ValueError("reconciliation plan identity mismatch")
        result = self._reconciliation_handler(intent, outcome)
        if not isinstance(result, ReconciliationResult):
            raise ValueError("reconciliation handler must return ReconciliationResult")
        expected = OperationIdentity.from_intent(intent)
        if result.identity != expected:
            raise ValueError("reconciliation identity mismatch")
        return result
