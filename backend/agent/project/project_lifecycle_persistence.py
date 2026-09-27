from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from agent.domain.project_revision_transaction import ProjectRevisionTransactionStage
from agent.domain.project_lifecycle import (
    ProjectLifecycleCheckpoint,
    ProjectLifecycleIdentity,
    ProjectLifecycleOperation,
    ProjectLifecycleStage,
)


MAX_CHECKPOINTS = 256
MAX_SERIALIZED_BYTES = 256 * 1024
_SCHEMA_VERSION = 1


class ProjectLifecyclePersistenceError(ValueError):
    """Base error for invalid or unusable lifecycle persistence data."""


class ProjectLifecycleCheckpointStore:
    """Bounded, file-backed checkpoint store with atomic replacement."""

    def __init__(self, path: str | Path, *, max_checkpoints: int = MAX_CHECKPOINTS) -> None:
        if not isinstance(max_checkpoints, int) or isinstance(max_checkpoints, bool):
            raise ValueError("max_checkpoints must be an integer")
        if not 1 <= max_checkpoints <= MAX_CHECKPOINTS:
            raise ValueError("max_checkpoints is outside the bounded range")
        self._path = Path(path)
        if self._path.exists() and self._path.is_dir():
            raise ValueError("checkpoint store path must be a file")
        self._max_checkpoints = max_checkpoints

    def save(self, checkpoint: ProjectLifecycleCheckpoint) -> None:
        if not isinstance(checkpoint, ProjectLifecycleCheckpoint):
            raise TypeError("checkpoint must be ProjectLifecycleCheckpoint")
        records = self._read_records()
        key = self._key(checkpoint.identity)
        records[key] = self._encode_checkpoint(checkpoint)
        if len(records) > self._max_checkpoints:
            raise ProjectLifecyclePersistenceError("checkpoint store capacity exceeded")
        self._write_records(records)

    def load(self, identity: ProjectLifecycleIdentity) -> ProjectLifecycleCheckpoint | None:
        self._validate_identity(identity)
        records = self._read_records()
        payload = records.get(self._key(identity))
        if payload is None:
            return None
        return self._decode_checkpoint(payload, identity)

    def delete(self, identity: ProjectLifecycleIdentity) -> bool:
        self._validate_identity(identity)
        records = self._read_records()
        key = self._key(identity)
        if key not in records:
            return False
        del records[key]
        self._write_records(records)
        return True

    def exists(self, identity: ProjectLifecycleIdentity) -> bool:
        self._validate_identity(identity)
        return self._key(identity) in self._read_records()

    @staticmethod
    def _validate_identity(identity: ProjectLifecycleIdentity) -> None:
        if not isinstance(identity, ProjectLifecycleIdentity):
            raise TypeError("identity must be ProjectLifecycleIdentity")

    @staticmethod
    def _key(identity: ProjectLifecycleIdentity) -> str:
        return f"{identity.project_id}\u0000{identity.workspace_id}"

    @staticmethod
    def _encode_checkpoint(checkpoint: ProjectLifecycleCheckpoint) -> dict[str, Any]:
        return {
            "project_id": checkpoint.identity.project_id,
            "workspace_id": checkpoint.identity.workspace_id,
            "operation": checkpoint.operation.value,
            "operation_id": checkpoint.operation_id,
            "stage": checkpoint.stage.value,
            "step_index": checkpoint.step_index,
            "total_steps": checkpoint.total_steps,
            "resume_token": checkpoint.resume_token,
            **({
                "revision_id": checkpoint.revision_id,
                "revision_project_version": checkpoint.revision_project_version,
                "revision_stage": checkpoint.revision_stage.value,
            } if checkpoint.revision_id is not None else {}),
        }

    @staticmethod
    def _decode_checkpoint(payload: Any, identity: ProjectLifecycleIdentity) -> ProjectLifecycleCheckpoint:
        if not isinstance(payload, dict):
            raise ProjectLifecyclePersistenceError("checkpoint record is malformed")
        base_keys = {
            "project_id", "workspace_id", "operation", "operation_id", "stage",
            "step_index", "total_steps", "resume_token",
        }
        revision_keys = {"revision_id", "revision_project_version", "revision_stage"}
        if set(payload) not in {base_keys, base_keys | revision_keys}:
            raise ProjectLifecyclePersistenceError("checkpoint record is malformed")
        if payload["project_id"] != identity.project_id or payload["workspace_id"] != identity.workspace_id:
            raise ProjectLifecyclePersistenceError("checkpoint identity mismatch")
        try:
            return ProjectLifecycleCheckpoint(
                identity=identity,
                operation=ProjectLifecycleOperation(payload["operation"]),
                operation_id=payload["operation_id"],
                stage=ProjectLifecycleStage(payload["stage"]),
                step_index=payload["step_index"],
                total_steps=payload["total_steps"],
                resume_token=payload["resume_token"],
                revision_id=payload.get("revision_id"),
                revision_project_version=payload.get("revision_project_version"),
                revision_stage=(ProjectRevisionTransactionStage(payload["revision_stage"]) if "revision_stage" in payload else None),
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectLifecyclePersistenceError("checkpoint record failed validation") from exc

    def _read_records(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise ProjectLifecyclePersistenceError("checkpoint store exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except ProjectLifecyclePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectLifecyclePersistenceError("checkpoint store is unreadable or corrupt") from exc
        if not isinstance(document, dict) or document.get("schema_version") != _SCHEMA_VERSION:
            raise ProjectLifecyclePersistenceError("checkpoint store schema is invalid")
        records = document.get("records")
        if not isinstance(records, dict) or len(records) > self._max_checkpoints:
            raise ProjectLifecyclePersistenceError("checkpoint store records are invalid")
        return records

    def _write_records(self, records: dict[str, Any]) -> None:
        document = {"schema_version": _SCHEMA_VERSION, "records": dict(sorted(records.items()))}
        encoded = json.dumps(document, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise ProjectLifecyclePersistenceError("checkpoint store exceeds size limit")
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
            raise ProjectLifecyclePersistenceError("checkpoint store replacement failed") from exc
