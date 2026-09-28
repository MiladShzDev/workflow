from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from agent.domain.operation_intent import OperationIntent
from agent.domain.side_effect_reconciliation import EffectClassification, ReconciliationResult, OperationIdentity
from agent.domain.operation_outcome import (
    MAX_REASON_LENGTH,
    OperationOutcome,
    OperationOutcomeError,
    OperationOutcomeStatus,
)
from agent.side_effect_classification import SideEffectClassification

MAX_OPERATION_OUTCOMES = 256
MAX_SERIALIZED_BYTES = 1024 * 1024
_SCHEMA_VERSION = 1


class OperationOutcomePersistenceError(ValueError):
    """Raised when durable operation-outcome data is invalid or unusable."""


class OperationOutcomeStore:
    """Bounded atomic file-backed store for durable operation execution outcomes."""

    def __init__(self, path: str | Path, *, max_outcomes: int = MAX_OPERATION_OUTCOMES) -> None:
        if not isinstance(max_outcomes, int) or isinstance(max_outcomes, bool):
            raise ValueError("max_outcomes must be an integer")
        if not 1 <= max_outcomes <= MAX_OPERATION_OUTCOMES:
            raise ValueError("max_outcomes is outside the bounded range")
        self._path = Path(path)
        if self._path.exists() and self._path.is_dir():
            raise ValueError("operation outcome store path must be a file")
        self._max_outcomes = max_outcomes

    def ensure_not_started(
        self,
        *,
        intent: OperationIntent,
        classification: SideEffectClassification,
    ) -> OperationOutcome:
        current = self.load(intent.operation_id, intent.attempt)
        if current is not None:
            current.assert_matches_intent(intent)
            if current.side_effect_classification is not classification:
                raise OperationOutcomePersistenceError("operation outcome classification mismatch")
            return current
        outcome = OperationOutcome.not_started(intent=intent, classification=classification)
        records = self._read_records()
        key = self._key(intent.operation_id, intent.attempt)
        if key in records:
            return self._decode(records[key])
        if len(records) >= self._max_outcomes:
            raise OperationOutcomePersistenceError("operation outcome store capacity exceeded")
        records[key] = self._encode(outcome)
        self._write_records(records)
        return outcome

    def mark_in_progress(self, intent: OperationIntent) -> OperationOutcome:
        current = self._require(intent)
        if current.status is OperationOutcomeStatus.IN_PROGRESS:
            return current
        updated = current.transition(OperationOutcomeStatus.IN_PROGRESS)
        self._write_update(updated)
        return updated

    def mark_succeeded(self, intent: OperationIntent) -> OperationOutcome:
        current = self._require(intent)
        current.assert_matches_intent(intent)
        updated = current.transition(OperationOutcomeStatus.SUCCEEDED)
        self._write_update(updated)
        return updated

    def mark_failed(self, intent: OperationIntent, *, reason: str) -> OperationOutcome:
        current = self._require(intent)
        current.assert_matches_intent(intent)
        updated = current.transition(OperationOutcomeStatus.FAILED, reason=reason[:MAX_REASON_LENGTH])
        self._write_update(updated)
        return updated

    def mark_unknown(self, intent: OperationIntent, *, reason: str = "execution_outcome_unknown") -> OperationOutcome:
        current = self._require(intent)
        current.assert_matches_intent(intent)
        updated = current.transition(OperationOutcomeStatus.UNKNOWN, reason=reason[:MAX_REASON_LENGTH])
        self._write_update(updated)
        return updated

    def resolve_reconciliation(
        self,
        *,
        intent: OperationIntent,
        reconciliation: ReconciliationResult,
    ) -> OperationOutcome:
        """Resolve UNKNOWN from authoritative reconciliation evidence.

        EFFECT_PRESENT resolves the operation to SUCCEEDED; EFFECT_ABSENT resolves
        it to FAILED. EFFECT_UNKNOWN remains UNKNOWN. Resolution is identity-bound,
        idempotent for the already-resolved terminal state, and never executes or
        retries the operation.
        """
        if not isinstance(intent, OperationIntent):
            raise OperationOutcomePersistenceError("intent must be OperationIntent")
        if not isinstance(reconciliation, ReconciliationResult):
            raise OperationOutcomePersistenceError(
                "reconciliation must be ReconciliationResult"
            )
        expected_identity = OperationIdentity.from_intent(intent)
        if reconciliation.identity != expected_identity:
            raise OperationOutcomePersistenceError(
                "reconciliation identity does not match operation intent"
            )
        current = self._require(intent)
        if current.status is OperationOutcomeStatus.UNKNOWN:
            if reconciliation.effect is EffectClassification.EFFECT_PRESENT:
                updated = current.resolve_unknown(OperationOutcomeStatus.SUCCEEDED)
            elif reconciliation.effect is EffectClassification.EFFECT_ABSENT:
                updated = current.resolve_unknown(
                    OperationOutcomeStatus.FAILED,
                    reason=reconciliation.reason[:MAX_REASON_LENGTH],
                )
            elif reconciliation.effect is EffectClassification.EFFECT_UNKNOWN:
                return current
            else:
                raise OperationOutcomePersistenceError(
                    "reconciliation effect is invalid"
                )
            self._write_update(updated)
            return updated
        if reconciliation.effect is EffectClassification.EFFECT_PRESENT and current.status is OperationOutcomeStatus.SUCCEEDED:
            return current
        if reconciliation.effect is EffectClassification.EFFECT_ABSENT and current.status is OperationOutcomeStatus.FAILED:
            return current
        if reconciliation.effect is EffectClassification.EFFECT_UNKNOWN and current.status is OperationOutcomeStatus.UNKNOWN:
            return current
        raise OperationOutcomePersistenceError(
            "reconciliation resolution requires an UNKNOWN operation outcome"
        )

    def load(self, operation_id: str, attempt: int) -> OperationOutcome | None:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")
        if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 0 or attempt > 32:
            raise ValueError("attempt is outside the bounded range")
        payload = self._read_records().get(self._key(operation_id, attempt))
        return None if payload is None else self._decode(payload)

    def classify_unresolved(self) -> tuple[OperationOutcome, ...]:
        records = self._read_records()
        unresolved = []
        for payload in records.values():
            outcome = self._decode(payload)
            if outcome.status is OperationOutcomeStatus.IN_PROGRESS:
                unresolved.append(outcome)
        return tuple(unresolved)

    def load_unresolved(self) -> tuple[OperationOutcome, ...]:
        """Return durable outcomes that still require crash reconciliation."""
        records = self._read_records()
        unresolved = []
        for payload in records.values():
            outcome = self._decode(payload)
            if outcome.status in {
                OperationOutcomeStatus.IN_PROGRESS,
                OperationOutcomeStatus.UNKNOWN,
            }:
                unresolved.append(outcome)
        return tuple(unresolved)

    def _require(self, intent: OperationIntent) -> OperationOutcome:
        current = self.load(intent.operation_id, intent.attempt)
        if current is None:
            raise OperationOutcomePersistenceError("operation outcome is missing")
        current.assert_matches_intent(intent)
        return current

    def _write_update(self, outcome: OperationOutcome) -> None:
        records = self._read_records()
        key = self._key(outcome.operation_id, outcome.attempt)
        existing = records.get(key)
        if existing is None:
            raise OperationOutcomePersistenceError("operation outcome disappeared")
        current = self._decode(existing)
        if current.binding_key() != outcome.binding_key():
            raise OperationOutcomePersistenceError("operation outcome binding conflict")
        records[key] = self._encode(outcome)
        self._write_records(records)

    @staticmethod
    def _key(operation_id: str, attempt: int) -> str:
        return f"{operation_id}:{attempt}"

    @staticmethod
    def _encode(outcome: OperationOutcome) -> dict[str, Any]:
        return {
            "project_id": outcome.project_id,
            "workspace_id": outcome.workspace_id,
            "task_id": outcome.task_id,
            "plan_id": outcome.plan_id,
            "plan_revision_id": outcome.plan_revision_id,
            "execution_lineage_id": outcome.execution_lineage_id,
            "operation_id": outcome.operation_id,
            "action_name": outcome.action_name,
            "parameters_fingerprint": outcome.parameters_fingerprint,
            "attempt": outcome.attempt,
            "side_effect_classification": outcome.side_effect_classification.value,
            "status": outcome.status.value,
            "reason": outcome.reason,
        }

    @staticmethod
    def _decode(payload: Any) -> OperationOutcome:
        fields = {
            "project_id", "workspace_id", "task_id", "plan_id", "plan_revision_id",
            "execution_lineage_id", "operation_id", "action_name", "parameters_fingerprint",
            "attempt", "side_effect_classification", "status", "reason",
        }
        if not isinstance(payload, dict) or set(payload) != fields:
            raise OperationOutcomePersistenceError("operation outcome record is malformed")
        try:
            return OperationOutcome(
                project_id=payload["project_id"],
                workspace_id=payload["workspace_id"],
                task_id=payload["task_id"],
                plan_id=payload["plan_id"],
                plan_revision_id=payload["plan_revision_id"],
                execution_lineage_id=payload["execution_lineage_id"],
                operation_id=payload["operation_id"],
                action_name=payload["action_name"],
                parameters_fingerprint=payload["parameters_fingerprint"],
                attempt=payload["attempt"],
                side_effect_classification=SideEffectClassification(payload["side_effect_classification"]),
                status=OperationOutcomeStatus(payload["status"]),
                reason=payload["reason"],
            )
        except (TypeError, ValueError, OperationOutcomeError) as exc:
            raise OperationOutcomePersistenceError("operation outcome record failed validation") from exc

    def _read_records(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise OperationOutcomePersistenceError("operation outcome store exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except OperationOutcomePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise OperationOutcomePersistenceError("operation outcome store is unreadable or corrupt") from exc
        if not isinstance(document, dict) or document.get("schema_version") != _SCHEMA_VERSION:
            raise OperationOutcomePersistenceError("operation outcome store schema is invalid")
        records = document.get("records")
        if not isinstance(records, dict) or len(records) > self._max_outcomes:
            raise OperationOutcomePersistenceError("operation outcome records are invalid")
        return records

    def _write_records(self, records: dict[str, Any]) -> None:
        document = {"schema_version": _SCHEMA_VERSION, "records": dict(sorted(records.items()))}
        encoded = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise OperationOutcomePersistenceError("operation outcome store exceeds size limit")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=f".{self._path.name}.", dir=self._path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self._path)
        except OSError as exc:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise OperationOutcomePersistenceError("operation outcome store replacement failed") from exc
