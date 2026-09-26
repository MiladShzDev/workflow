from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from agent.workspace import ProjectWorkspace
from agent.domain.models import TaskStatus
from agent.domain.project_execution_state import (
    ProjectExecutionState,
    ProjectExecutionStatus,
    ProjectExecutionVerificationStatus,
    ProjectTaskExecutionState,
)


MAX_SERIALIZED_BYTES = 256 * 1024
_SCHEMA_VERSION = 1


class ProjectExecutionStatePersistenceError(ValueError):
    """Raised when project execution state is missing, corrupt, unsafe, or invalid."""


class ProjectExecutionStateStore:
    """Bounded, atomic persistence for one project execution state."""

    FILE_NAME = "project-execution-state.json"

    def __init__(self, workspace: ProjectWorkspace, *, filename: str = FILE_NAME) -> None:
        if not isinstance(workspace, ProjectWorkspace):
            raise TypeError("workspace must be ProjectWorkspace")
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("filename must not be empty")
        if "/" in filename or "\\" in filename or filename in {".", ".."}:
            raise ValueError("filename must be a simple file name")
        self._workspace = workspace
        self._path = workspace.state_path / filename
        self._validate_workspace_boundary()

    def save(self, state: ProjectExecutionState) -> None:
        if not isinstance(state, ProjectExecutionState):
            raise TypeError("state must be ProjectExecutionState")
        if state.project_id != self._workspace.project_id or state.workspace_id != self._workspace.workspace_id:
            raise ProjectExecutionStatePersistenceError("execution state identity does not match workspace")
        self._validate_workspace_boundary()
        encoded = json.dumps(
            {"schema_version": _SCHEMA_VERSION, "state": self._encode_state(state)},
            ensure_ascii=True,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        if len(encoded) > MAX_SERIALIZED_BYTES:
            raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
        self._atomic_replace(encoded)

    def load(self) -> ProjectExecutionState | None:
        self._validate_workspace_boundary()
        if not self._path.exists():
            return None
        if self._path.is_symlink():
            raise ProjectExecutionStatePersistenceError("execution state artifact cannot be a symlink")
        try:
            raw = self._path.read_bytes()
            if len(raw) > MAX_SERIALIZED_BYTES:
                raise ProjectExecutionStatePersistenceError("execution state exceeds size limit")
            document = json.loads(raw.decode("utf-8"))
        except ProjectExecutionStatePersistenceError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state is unreadable or corrupt") from exc
        if not isinstance(document, dict) or set(document) != {"schema_version", "state"}:
            raise ProjectExecutionStatePersistenceError("execution state document is malformed")
        if document["schema_version"] != _SCHEMA_VERSION:
            raise ProjectExecutionStatePersistenceError("execution state schema is invalid")
        try:
            return self._decode_state(document["state"])
        except (TypeError, ValueError, KeyError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state failed validation") from exc

    def exists(self) -> bool:
        self._validate_workspace_boundary()
        return self._path.exists()

    def _validate_workspace_boundary(self) -> None:
        root = self._workspace.root_path
        state_dir = self._workspace.state_path
        if root.is_symlink() or state_dir.is_symlink():
            raise ProjectExecutionStatePersistenceError("workspace state boundary cannot contain symlinks")
        try:
            root_resolved = root.resolve()
            state_resolved = state_dir.resolve()
            state_resolved.relative_to(root_resolved)
            self._path.relative_to(state_dir)
        except (OSError, ValueError) as exc:
            raise ProjectExecutionStatePersistenceError("execution state path escapes workspace boundary") from exc
        if not state_dir.exists() or not state_dir.is_dir():
            raise ProjectExecutionStatePersistenceError("workspace state directory is unavailable")

    @staticmethod
    def _encode_task(task: ProjectTaskExecutionState) -> dict[str, Any]:
        return {
            "task_id": task.task_id,
            "status": task.status.value,
            "attempt_count": task.attempt_count,
            "last_error": task.last_error,
            "verification_status": task.verification_status.value,
            "verification_reason": task.verification_reason,
        }

    @classmethod
    def _encode_state(cls, state: ProjectExecutionState) -> dict[str, Any]:
        return {
            "project_id": state.project_id,
            "workspace_id": state.workspace_id,
            "plan_id": state.plan_id,
            "status": state.status.value,
            "current_phase_id": state.current_phase_id,
            "current_batch_id": state.current_batch_id,
            "active_task_id": state.active_task_id,
            "tasks": [cls._encode_task(task) for task in state.tasks],
            "verification_status": state.verification_status.value,
            "verification_reason": state.verification_reason,
            "recovery_attempts": state.recovery_attempts,
            "replan_attempts": state.replan_attempts,
            "plan_revision_id": state.plan_revision_id,
            "execution_lineage_id": state.execution_lineage_id,
        }

    @staticmethod
    def _decode_task(payload: Any) -> ProjectTaskExecutionState:
        if not isinstance(payload, dict):
            raise ValueError("task execution record must be an object")
        if set(payload) != {
            "task_id", "status", "attempt_count", "last_error",
            "verification_status", "verification_reason",
        }:
            raise ValueError("task execution record is malformed")
        return ProjectTaskExecutionState(
            task_id=payload["task_id"],
            status=TaskStatus(payload["status"]),
            attempt_count=payload["attempt_count"],
            last_error=payload["last_error"],
            verification_status=ProjectExecutionVerificationStatus(payload["verification_status"]),
            verification_reason=payload["verification_reason"],
        )

    @classmethod
    def _decode_state(cls, payload: Any) -> ProjectExecutionState:
        if not isinstance(payload, dict):
            raise ValueError("execution state must be an object")
        required = {
            "project_id", "workspace_id", "plan_id", "status",
            "current_phase_id", "current_batch_id", "active_task_id",
            "tasks", "verification_status", "verification_reason",
            "recovery_attempts", "replan_attempts",
        }
        payload_keys = set(payload)
        identity_keys = {"plan_revision_id", "execution_lineage_id"}
        if payload_keys == required:
            plan_revision_id = None
            execution_lineage_id = None
        elif payload_keys == required | {"plan_revision_id"}:
            plan_revision_id = payload["plan_revision_id"]
            execution_lineage_id = None
        elif payload_keys == required | identity_keys:
            plan_revision_id = payload["plan_revision_id"]
            execution_lineage_id = payload["execution_lineage_id"]
        else:
            raise ValueError("execution state is malformed")

        replan_attempts = payload["replan_attempts"]
        if not isinstance(replan_attempts, int) or isinstance(replan_attempts, bool):
            raise ValueError("execution_state.replan_attempts must be an integer")
        if replan_attempts > 0:
            if payload_keys != required | identity_keys:
                raise ValueError(
                    "revised execution state requires explicit revision and lineage identity"
                )
            if not isinstance(plan_revision_id, str) or not plan_revision_id.strip():
                raise ValueError("revised execution state has invalid plan revision identity")
            if not isinstance(execution_lineage_id, str) or not execution_lineage_id.strip():
                raise ValueError("revised execution state has invalid execution lineage identity")
        return ProjectExecutionState(
            project_id=payload["project_id"],
            workspace_id=payload["workspace_id"],
            plan_id=payload["plan_id"],
            status=ProjectExecutionStatus(payload["status"]),
            current_phase_id=payload["current_phase_id"],
            current_batch_id=payload["current_batch_id"],
            active_task_id=payload["active_task_id"],
            tasks=tuple(cls._decode_task(item) for item in payload["tasks"]),
            verification_status=ProjectExecutionVerificationStatus(payload["verification_status"]),
            verification_reason=payload["verification_reason"],
            recovery_attempts=payload["recovery_attempts"],
            replan_attempts=payload["replan_attempts"],
            plan_revision_id=plan_revision_id,
            execution_lineage_id=execution_lineage_id,
        )

    def _atomic_replace(self, encoded: bytes) -> None:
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
            raise ProjectExecutionStatePersistenceError("execution state replacement failed") from exc
