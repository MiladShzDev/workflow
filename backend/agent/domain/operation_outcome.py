from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from agent.domain.operation_intent import OperationIntent
from agent.side_effect_classification import SideEffectClassification

MAX_REASON_LENGTH = 2048


class OperationOutcomeStatus(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class OperationOutcomeError(ValueError):
    """Raised when a durable operation outcome violates its contract."""


_TERMINAL = {
    OperationOutcomeStatus.SUCCEEDED,
    OperationOutcomeStatus.FAILED,
    OperationOutcomeStatus.UNKNOWN,
}


@dataclass(frozen=True, slots=True)
class OperationOutcome:
    project_id: str
    workspace_id: str
    task_id: str
    plan_id: str
    plan_revision_id: str
    execution_lineage_id: str
    operation_id: str
    action_name: str
    parameters_fingerprint: str
    attempt: int
    side_effect_classification: SideEffectClassification
    status: OperationOutcomeStatus
    reason: str = ""

    def __post_init__(self) -> None:
        for field_name, value in (
            ("project_id", self.project_id),
            ("workspace_id", self.workspace_id),
            ("task_id", self.task_id),
            ("plan_id", self.plan_id),
            ("plan_revision_id", self.plan_revision_id),
            ("execution_lineage_id", self.execution_lineage_id),
            ("operation_id", self.operation_id),
        ):
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                raise OperationOutcomeError(
                    f"operation outcome {field_name} is invalid"
                )
        if (
            not isinstance(self.action_name, str)
            or not self.action_name.strip()
            or len(self.action_name) > 64
        ):
            raise OperationOutcomeError("operation outcome action_name is invalid")
        if (
            not isinstance(self.parameters_fingerprint, str)
            or len(self.parameters_fingerprint) != 64
        ):
            raise OperationOutcomeError(
                "operation outcome parameters_fingerprint is invalid"
            )
        try:
            int(self.parameters_fingerprint, 16)
        except ValueError as exc:
            raise OperationOutcomeError(
                "operation outcome parameters_fingerprint is invalid"
            ) from exc
        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool):
            raise OperationOutcomeError("operation outcome attempt is invalid")
        if not 0 <= self.attempt <= 32:
            raise OperationOutcomeError("operation outcome attempt is outside bounds")
        if not isinstance(self.side_effect_classification, SideEffectClassification):
            raise OperationOutcomeError(
                "operation outcome side-effect classification is invalid"
            )
        if not isinstance(self.status, OperationOutcomeStatus):
            raise OperationOutcomeError("operation outcome status is invalid")
        if not isinstance(self.reason, str) or len(self.reason) > MAX_REASON_LENGTH:
            raise OperationOutcomeError("operation outcome reason is invalid")

    @classmethod
    def not_started(
        cls,
        *,
        intent: OperationIntent,
        classification: SideEffectClassification,
    ) -> "OperationOutcome":
        return cls._from_intent(intent=intent, classification=classification, status=OperationOutcomeStatus.NOT_STARTED)

    @classmethod
    def in_progress(
        cls,
        *,
        intent: OperationIntent,
        classification: SideEffectClassification,
    ) -> "OperationOutcome":
        return cls._from_intent(intent=intent, classification=classification, status=OperationOutcomeStatus.IN_PROGRESS)

    def transition(
        self,
        status: OperationOutcomeStatus,
        *,
        reason: str = "",
    ) -> "OperationOutcome":
        if not isinstance(status, OperationOutcomeStatus):
            raise OperationOutcomeError("outcome status is invalid")
        if status is OperationOutcomeStatus.NOT_STARTED:
            raise OperationOutcomeError("an outcome cannot transition back to NOT_STARTED")
        if self.status is OperationOutcomeStatus.NOT_STARTED and status is not OperationOutcomeStatus.IN_PROGRESS:
            raise OperationOutcomeError("NOT_STARTED can only transition to IN_PROGRESS")
        if self.status is OperationOutcomeStatus.IN_PROGRESS and status not in _TERMINAL:
            raise OperationOutcomeError("IN_PROGRESS can only transition to a terminal outcome")
        if self.status in _TERMINAL:
            if status is not self.status:
                raise OperationOutcomeError("terminal outcome cannot change")
        if not isinstance(reason, str):
            raise OperationOutcomeError("outcome reason must be a string")
        if len(reason) > MAX_REASON_LENGTH:
            raise OperationOutcomeError("outcome reason exceeds maximum length")
        if status is OperationOutcomeStatus.SUCCEEDED and reason:
            raise OperationOutcomeError("successful outcome must not carry a reason")
        return OperationOutcome(
            project_id=self.project_id,
            workspace_id=self.workspace_id,
            task_id=self.task_id,
            plan_id=self.plan_id,
            plan_revision_id=self.plan_revision_id,
            execution_lineage_id=self.execution_lineage_id,
            operation_id=self.operation_id,
            action_name=self.action_name,
            parameters_fingerprint=self.parameters_fingerprint,
            attempt=self.attempt,
            side_effect_classification=self.side_effect_classification,
            status=status,
            reason=reason,
        )

    def resolve_unknown(
        self,
        status: OperationOutcomeStatus,
        *,
        reason: str = "",
    ) -> "OperationOutcome":
        """Resolve UNKNOWN using authoritative post-execution evidence."""
        if self.status is not OperationOutcomeStatus.UNKNOWN:
            raise OperationOutcomeError("only UNKNOWN outcome can be reconciled")
        if status not in {OperationOutcomeStatus.SUCCEEDED, OperationOutcomeStatus.FAILED}:
            raise OperationOutcomeError("UNKNOWN can only resolve to SUCCEEDED or FAILED")
        if not isinstance(reason, str) or len(reason) > MAX_REASON_LENGTH:
            raise OperationOutcomeError("outcome reason is invalid")
        if status is OperationOutcomeStatus.SUCCEEDED and reason:
            raise OperationOutcomeError("successful outcome must not carry a reason")
        return OperationOutcome(
            project_id=self.project_id,
            workspace_id=self.workspace_id,
            task_id=self.task_id,
            plan_id=self.plan_id,
            plan_revision_id=self.plan_revision_id,
            execution_lineage_id=self.execution_lineage_id,
            operation_id=self.operation_id,
            action_name=self.action_name,
            parameters_fingerprint=self.parameters_fingerprint,
            attempt=self.attempt,
            side_effect_classification=self.side_effect_classification,
            status=status,
            reason=reason,
        )

    def binding_key(self) -> tuple[str, str, str, str, str, str, str, int]:
        return (
            self.project_id,
            self.workspace_id,
            self.task_id,
            self.plan_id,
            self.plan_revision_id,
            self.execution_lineage_id,
            self.operation_id,
            self.attempt,
        )

    def assert_matches_intent(self, intent: OperationIntent) -> None:
        if self.binding_key() != (*intent.binding_key(), intent.attempt):
            raise OperationOutcomeError("operation outcome does not match operation intent")
        if self.action_name != intent.action_name:
            raise OperationOutcomeError("operation outcome action identity mismatch")
        if self.parameters_fingerprint != intent.parameters_fingerprint:
            raise OperationOutcomeError("operation outcome parameter fingerprint mismatch")

    @classmethod
    def _from_intent(
        cls,
        *,
        intent: OperationIntent,
        classification: SideEffectClassification,
        status: OperationOutcomeStatus,
    ) -> "OperationOutcome":
        if not isinstance(intent, OperationIntent):
            raise OperationOutcomeError("intent must be OperationIntent")
        if not isinstance(classification, SideEffectClassification):
            raise OperationOutcomeError("side-effect classification is invalid")
        return cls(
            project_id=intent.project_id,
            workspace_id=intent.workspace_id,
            task_id=intent.task_id,
            plan_id=intent.plan_id,
            plan_revision_id=intent.plan_revision_id,
            execution_lineage_id=intent.execution_lineage_id,
            operation_id=intent.operation_id,
            action_name=intent.action_name,
            parameters_fingerprint=intent.parameters_fingerprint,
            attempt=intent.attempt,
            side_effect_classification=classification,
            status=status,
        )
