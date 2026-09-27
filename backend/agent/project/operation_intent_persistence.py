from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from agent.domain.operation_intent import OperationIntent
from agent.domain.operation_precondition import decode_precondition, encode_precondition

MAX_OPERATION_INTENTS = 256
MAX_SERIALIZED_BYTES = 1024 * 1024
_SCHEMA_VERSION = 1


class OperationIntentPersistenceError(ValueError):
    """Raised when durable operation-intent data is invalid or unusable."""


class OperationIntentStore:
    """Bounded atomic file-backed store for durable INTENDED operation records."""

    def __init__(self, path: str | Path, *, max_intents: int = MAX_OPERATION_INTENTS) -> None:
        if not isinstance(max_intents, int) or isinstance(max_intents, bool):
            raise ValueError("max_intents must be an integer")
        if not 1 <= max_intents <= MAX_OPERATION_INTENTS:
            raise ValueError("max_intents is outside the bounded range")
        self._path = Path(path)
        if self._path.exists() and self._path.is_dir():
            raise ValueError("operation intent store path must be a file")
        self._max_intents = max_intents

    def record_intent(self, intent: OperationIntent) -> OperationIntent:
        if not isinstance(intent, OperationIntent):
            raise TypeError("intent must be OperationIntent")
        records = self._read_records()
        key = intent.operation_id
        existing = records.get(key)
        if existing is not None:
            existing_intent = self._decode(existing)
            if existing_intent != intent:
                raise OperationIntentPersistenceError(
                    "operation_id is already bound to a different intent"
                )
            return existing_intent
        if len(records) >= self._max_intents:
            raise OperationIntentPersistenceError("operation intent store capacity exceeded")
        records[key] = self._encode(intent)
        self._write_records(records)
        return intent

    def load(self, operation_id: str) -> OperationIntent | None:
        if not isinstance(operation_id, str) or not operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")
        records = self._read_records()
        payload = records.get(operation_id)
        return None if payload is None else self._decode(payload)

    def assert_binding(self, intent: OperationIntent) -> OperationIntent:
        existing = self.load(intent.operation_id)
        if existing is None:
            raise OperationIntentPersistenceError("operation intent is missing")
        if existing != intent:
            raise OperationIntentPersistenceError("operation intent binding mismatch")
        return existing

    @staticmethod
    def _encode(intent: OperationIntent) -> dict[str, Any]:
        return {
            "project_id": intent.project_id,
            "workspace_id": intent.workspace_id,
            "task_id": intent.task_id,
            "plan_id": intent.plan_id,
            "plan_revision_id": intent.plan_revision_id,
            "execution_lineage_id": intent.execution_lineage_id,
            "operation_id": intent.operation_id,
            "action_name": intent.action_name,
            "parameters_json": intent.parameters_json,
            "parameters_fingerprint": intent.parameters_fingerprint,
            "attempt": intent.attempt,
            "filesystem_precondition": encode_precondition(intent.filesystem_precondition),
            "state": intent.state,
        }

    @staticmethod
    def _decode(payload: Any) -> OperationIntent:
        fields = {
            "project_id", "workspace_id", "task_id", "plan_id", "plan_revision_id",
            "execution_lineage_id", "operation_id", "action_name", "parameters_json",
            "parameters_fingerprint", "attempt", "filesystem_precondition", "state",
        }
        if not isinstance(payload, dict) or set(payload) not in (fields, fields - {"filesystem_precondition"}):
            raise OperationIntentPersistenceError("operation intent record is malformed")
        payload = dict(payload)
        if "filesystem_precondition" not in payload:
            payload["filesystem_precondition"] = None
        try:
            payload["filesystem_precondition"] = decode_precondition(payload["filesystem_precondition"])
        except ValueError as exc:
            raise OperationIntentPersistenceError("operation intent precondition is invalid") from exc
        try:
            return OperationIntent(**payload)
        except (TypeError, ValueError) as exc:
            raise OperationIntentPersistenceError(
                "operation intent record failed validation"
            ) from exc

    def _read_records(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise OperationIntentPersistenceError("operation intent store exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except OperationIntentPersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise OperationIntentPersistenceError("operation intent store is unreadable or corrupt") from exc
        if not isinstance(document, dict) or document.get("schema_version") != _SCHEMA_VERSION:
            raise OperationIntentPersistenceError("operation intent store schema is invalid")
        records = document.get("records")
        if not isinstance(records, dict) or len(records) > self._max_intents:
            raise OperationIntentPersistenceError("operation intent records are invalid")
        return records

    def _write_records(self, records: dict[str, Any]) -> None:
        document = {"schema_version": _SCHEMA_VERSION, "records": dict(sorted(records.items()))}
        encoded = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise OperationIntentPersistenceError("operation intent store exceeds size limit")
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
            raise OperationIntentPersistenceError("operation intent store replacement failed") from exc
