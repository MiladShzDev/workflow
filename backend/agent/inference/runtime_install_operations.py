"""Durable lifecycle for independently observable runtime installation operations.

Operation records are persisted in the private app-state directory. A process restart
cannot safely resume an in-flight installer, so stale nonterminal records are marked
failed with a stable public error code rather than being replayed.
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import stat
import threading
from collections.abc import Awaitable, Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

_TERMINAL = frozenset({"completed", "failed", "cancelled"})
_ACTIVE = ("queued", "running")
_PUBLIC_STAGES = frozenset(
    {
        "queued",
        "validating",
        "downloading",
        "downloading_source",
        "downloading_dependencies",
        "staging",
        "extracting",
        "installing",
        "publishing",
        "activating",
        "complete",
        "failed",
        "cancelled",
    }
)
_MAX_OPERATIONS = 64
_SCHEMA = """
CREATE TABLE IF NOT EXISTS runtime_install_operations (
    operation_id TEXT PRIMARY KEY,
    runtime_id TEXT NOT NULL,
    version TEXT NOT NULL,
    candidate_fingerprint TEXT NOT NULL,
    status TEXT NOT NULL,
    stage TEXT NOT NULL,
    completed INTEGER NOT NULL,
    total INTEGER NOT NULL,
    error_code TEXT,
    result_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    cancellation_requested INTEGER NOT NULL DEFAULT 0
)
"""


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class _PersistedCancellationSignal:
    """Thread-event interface that also observes cancellation requested by another worker."""

    def __init__(
        self, local_event: threading.Event, persisted_check: Callable[[], bool]
    ) -> None:
        self._local_event = local_event
        self._persisted_check = persisted_check

    def set(self) -> None:
        self._local_event.set()

    def is_set(self) -> bool:
        if self._local_event.is_set():
            return True
        try:
            requested = self._persisted_check()
        except Exception:  # noqa: BLE001 - inability to read durable cancellation must fail closed.
            # If durable cancellation state cannot be checked, stop acquisition
            # rather than silently continuing without a reliable cancellation gate.
            requested = True
        if requested:
            self._local_event.set()
        return requested


@dataclass
class RuntimeInstallOperation:
    operation_id: str
    runtime_id: str
    version: str
    candidate_fingerprint: str
    status: str = "queued"
    stage: str = "queued"
    completed: int = 0
    total: int = 0
    error_code: str | None = None
    result: dict[str, Any] | None = None
    created_at: str = field(default_factory=_utc_now)
    updated_at: str = field(default_factory=_utc_now)
    cancellation_requested: bool = False
    cancel_event: threading.Event = field(default_factory=threading.Event)
    task: asyncio.Task | None = field(default=None, repr=False)

    def public_snapshot(self) -> dict[str, Any]:
        # Never expose local paths, exception text, or internal trust diagnostics.
        return {
            "operation_id": self.operation_id,
            "runtime_id": self.runtime_id,
            "version": self.version,
            "candidate_fingerprint": self.candidate_fingerprint,
            "status": self.status,
            "stage": self.stage,
            "completed": self.completed,
            "total": self.total,
            "error_code": self.error_code,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "result": self.result,
            "cancellation_requested": self.cancellation_requested
            or self.cancel_event.is_set(),
        }


class RuntimeInstallOperationManager:
    """Single-install manager with SQLite-backed status and restart recovery.

    Passing no state_path explicitly keeps isolated unit tests in memory. The production
    singleton requires a durable path and fails closed when app storage is unavailable.
    """

    def __init__(
        self,
        state_path: str | Path | None = None,
        *,
        require_persistence: bool = False,
    ) -> None:
        self._lock = threading.RLock()
        self._operations: dict[str, RuntimeInstallOperation] = {}
        self._state_path = Path(state_path) if state_path is not None else None
        self._require_persistence = require_persistence
        self._initialized = False
        self._persistence_error: str | None = None
        if self._state_path is not None and self._state_path.parent.exists():
            try:
                self._initialize_and_recover()
            except (OSError, sqlite3.Error, RuntimeError, ValueError):
                # Importing the API must not crash if app state is temporarily
                # unavailable. Starting an install will fail closed instead.
                self._persistence_error = "runtime_operation_state_unavailable"

    def _connect(self) -> sqlite3.Connection:
        if self._state_path is None:
            raise RuntimeError("runtime_operation_state_unavailable")
        parent = self._state_path.parent
        if parent.is_symlink() or not parent.is_dir():
            raise RuntimeError("runtime_operation_state_unavailable")
        try:
            # Ancestors such as /var may be symlinks on macOS. Reject a symlink
            # at the configured state directory itself, but allow canonicalized
            # ancestors after confirming the directory exists.
            parent.resolve(strict=True)
            if os.name != "nt" and stat.S_IMODE(parent.stat().st_mode) & 0o077:
                raise RuntimeError("runtime_operation_state_permissions_rejected")
            if self._state_path.is_symlink():
                raise RuntimeError("runtime_operation_state_unavailable")
            connection = sqlite3.connect(str(self._state_path), timeout=5.0)
            try:
                if self._state_path.is_symlink() or not self._state_path.is_file():
                    raise RuntimeError("runtime_operation_state_unavailable")
                if os.name != "nt":
                    os.chmod(self._state_path, 0o600)
                connection.row_factory = sqlite3.Row
                connection.execute("PRAGMA busy_timeout = 5000")
                return connection
            except BaseException:
                connection.close()
                raise
        except (OSError, sqlite3.Error) as exc:
            raise RuntimeError("runtime_operation_state_unavailable") from exc

    @contextmanager
    def _database(self):
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize_and_recover(self) -> None:
        if self._state_path is None:
            return
        with self._database() as connection:
            connection.execute(_SCHEMA)
            now = _utc_now()
            placeholders = ",".join("?" for _ in _ACTIVE)
            connection.execute(
                f"""UPDATE runtime_install_operations
                    SET status='failed', stage='failed',
                        error_code='RUNTIME_INSTALL_INTERRUPTED_BY_RESTART',
                        updated_at=?, cancellation_requested=0
                    WHERE status IN ({placeholders})""",
                (now, *_ACTIVE),
            )
            rows = connection.execute(
                "SELECT * FROM runtime_install_operations ORDER BY rowid"
            ).fetchall()
        self._operations = {
            row["operation_id"]: self._from_row(row) for row in rows[-_MAX_OPERATIONS:]
        }
        self._initialized = True
        self._persistence_error = None
        self._prune_memory()

    @staticmethod
    def _from_row(row: sqlite3.Row) -> RuntimeInstallOperation:
        raw_result = row["result_json"]
        try:
            result = json.loads(raw_result) if raw_result is not None else None
        except (TypeError, ValueError, json.JSONDecodeError):
            result = None
        return RuntimeInstallOperation(
            operation_id=row["operation_id"],
            runtime_id=row["runtime_id"],
            version=row["version"],
            candidate_fingerprint=row["candidate_fingerprint"],
            status=row["status"],
            stage=row["stage"],
            completed=row["completed"],
            total=row["total"],
            error_code=row["error_code"],
            result=result if isinstance(result, dict) else None,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            cancellation_requested=bool(row["cancellation_requested"]),
        )

    def _read_persisted_cancellation(self, operation_id: str) -> bool:
        """Read the shared cancellation intent so another API worker can stop this runner."""
        if self._state_path is None:
            return False
        try:
            with self._database() as connection:
                row = connection.execute(
                    "SELECT cancellation_requested FROM runtime_install_operations WHERE operation_id=?",
                    (operation_id,),
                ).fetchone()
            # A missing durable record must not permit an installer to continue.
            return row is None or bool(row["cancellation_requested"])
        except (OSError, sqlite3.Error, RuntimeError):
            return True

    def _ensure_persistence(self) -> None:
        if self._state_path is None:
            if self._require_persistence:
                raise RuntimeError("runtime_operation_state_unavailable")
            return
        if not self._initialized:
            self._initialize_and_recover()

    @staticmethod
    def _serialize_result(result: dict[str, Any] | None) -> str | None:
        if result is None:
            return None
        return json.dumps(
            result, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        )

    def _write_operation(self, operation: RuntimeInstallOperation) -> None:
        if self._state_path is None:
            if self._require_persistence:
                raise RuntimeError("runtime_operation_state_unavailable")
            return
        self._ensure_persistence()
        try:
            with self._database() as connection:
                connection.execute(
                    """INSERT INTO runtime_install_operations (
                        operation_id, runtime_id, version, candidate_fingerprint,
                        status, stage, completed, total, error_code, result_json,
                        created_at, updated_at, cancellation_requested
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(operation_id) DO UPDATE SET
                        status=excluded.status, stage=excluded.stage,
                        completed=excluded.completed, total=excluded.total,
                        error_code=excluded.error_code, result_json=excluded.result_json,
                        updated_at=excluded.updated_at,
                        cancellation_requested=excluded.cancellation_requested""",
                    (
                        operation.operation_id,
                        operation.runtime_id,
                        operation.version,
                        operation.candidate_fingerprint,
                        operation.status,
                        operation.stage,
                        operation.completed,
                        operation.total,
                        operation.error_code,
                        self._serialize_result(operation.result),
                        operation.created_at,
                        operation.updated_at,
                        int(
                            operation.cancellation_requested
                            or operation.cancel_event.is_set()
                        ),
                    ),
                )
        except (OSError, sqlite3.Error) as exc:
            raise RuntimeError("runtime_operation_state_unavailable") from exc

    def _prune_memory(self) -> None:
        while len(self._operations) > _MAX_OPERATIONS:
            removable = next(
                (
                    key
                    for key, item in self._operations.items()
                    if item.status in _TERMINAL
                ),
                None,
            )
            if removable is None:
                break
            del self._operations[removable]

    def start(
        self,
        *,
        runtime_id: str,
        version: str,
        candidate_fingerprint: str,
        runner: Callable[
            [str, threading.Event, Callable[[dict[str, object]], None]],
            Awaitable[dict[str, Any]],
        ],
    ) -> dict[str, Any]:
        with self._lock:
            self._ensure_persistence()
            if self._state_path is not None:
                try:
                    with self._database() as connection:
                        connection.execute("BEGIN IMMEDIATE")
                        placeholders = ",".join("?" for _ in _ACTIVE)
                        active = connection.execute(
                            f"SELECT COUNT(*) FROM runtime_install_operations WHERE status IN ({placeholders})",
                            _ACTIVE,
                        ).fetchone()[0]
                        if active:
                            connection.rollback()
                            raise RuntimeError("runtime_install_already_in_progress")
                        count = connection.execute(
                            "SELECT COUNT(*) FROM runtime_install_operations"
                        ).fetchone()[0]
                        while count >= _MAX_OPERATIONS:
                            removed = connection.execute(
                                """DELETE FROM runtime_install_operations WHERE operation_id = (
                                    SELECT operation_id FROM runtime_install_operations
                                    WHERE status IN ('completed','failed','cancelled')
                                    ORDER BY rowid LIMIT 1
                                )"""
                            ).rowcount
                            if not removed:
                                connection.rollback()
                                raise RuntimeError("runtime_operation_capacity_reached")
                            count -= removed
                        operation = RuntimeInstallOperation(
                            operation_id=str(uuid4()),
                            runtime_id=runtime_id,
                            version=version,
                            candidate_fingerprint=candidate_fingerprint,
                            status="running",
                            stage="validating",
                        )
                        connection.execute(
                            """INSERT INTO runtime_install_operations (
                                operation_id, runtime_id, version, candidate_fingerprint,
                                status, stage, completed, total, error_code, result_json,
                                created_at, updated_at, cancellation_requested
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                operation.operation_id,
                                operation.runtime_id,
                                operation.version,
                                operation.candidate_fingerprint,
                                operation.status,
                                operation.stage,
                                operation.completed,
                                operation.total,
                                None,
                                None,
                                operation.created_at,
                                operation.updated_at,
                                0,
                            ),
                        )
                except RuntimeError:
                    raise
                except (OSError, sqlite3.Error) as exc:
                    raise RuntimeError("runtime_operation_state_unavailable") from exc
            else:
                active = [
                    item
                    for item in self._operations.values()
                    if item.status not in _TERMINAL
                ]
                if active:
                    raise RuntimeError("runtime_install_already_in_progress")
                while len(self._operations) >= _MAX_OPERATIONS:
                    removable = next(
                        (
                            key
                            for key, item in self._operations.items()
                            if item.status in _TERMINAL
                        ),
                        None,
                    )
                    if removable is None:
                        raise RuntimeError("runtime_operation_capacity_reached")
                    del self._operations[removable]
                operation = RuntimeInstallOperation(
                    operation_id=str(uuid4()),
                    runtime_id=runtime_id,
                    version=version,
                    candidate_fingerprint=candidate_fingerprint,
                    status="running",
                    stage="validating",
                )
            if self._state_path is not None:
                operation.cancel_event = _PersistedCancellationSignal(
                    operation.cancel_event,
                    lambda operation_id=operation.operation_id: (
                        self._read_persisted_cancellation(operation_id)
                    ),
                )
            self._operations[operation.operation_id] = operation
            try:
                operation.task = asyncio.create_task(self._run(operation, runner))
            except RuntimeError:
                operation.status = "failed"
                operation.stage = "failed"
                operation.error_code = "RUNTIME_INSTALL_TASK_START_FAILED"
                operation.updated_at = _utc_now()
                self._write_operation(operation)
                raise
            return operation.public_snapshot()

    async def _run(self, operation: RuntimeInstallOperation, runner) -> None:
        def report_progress(event: dict[str, object]) -> None:
            stage = event.get("stage")
            completed = event.get("completed", 0)
            total = event.get("total", 0)
            if (
                stage not in _PUBLIC_STAGES
                or isinstance(completed, bool)
                or not isinstance(completed, int)
                or completed < 0
                or isinstance(total, bool)
                or not isinstance(total, int)
                or total < 0
            ):
                raise ValueError("invalid_runtime_progress_event")
            with self._lock:
                if operation.status in _TERMINAL:
                    return
                operation.stage = str(stage)
                operation.completed = completed
                operation.total = total
                operation.updated_at = _utc_now()
                self._write_operation(operation)

        try:
            result = await runner(
                operation.operation_id, operation.cancel_event, report_progress
            )
            with self._lock:
                # A committed inactive install or activation result wins if the
                # updater crossed its atomic publication point before cancellation.
                if isinstance(result, dict) and result.get("status") in {
                    "installed",
                    "installed_and_activated",
                    "downloaded",
                }:
                    operation.result = {
                        key: result[key]
                        for key in (
                            "status",
                            "runtime_id",
                            "version",
                            "candidate_fingerprint",
                            "installed_packages",
                            "runtime_selected_for_inference",
                            "download_started",
                            "installation_enabled",
                            "generation_enabled",
                            "revision",
                            "bundle_sha256",
                            "wheel_count",
                            "size_bytes",
                        )
                        if key in result
                    }
                    operation.status = "completed"
                    operation.stage = "complete"
                elif operation.cancel_event.is_set():
                    operation.status = "cancelled"
                    operation.stage = "cancelled"
                elif result is None:
                    operation.status = "failed"
                    operation.stage = "failed"
                    operation.error_code = "RUNTIME_INSTALL_CONSENT_REJECTED"
                else:
                    operation.status = "failed"
                    operation.stage = "failed"
                    operation.error_code = "RUNTIME_INSTALL_UNEXPECTED_RESULT"
                operation.updated_at = _utc_now()
                self._write_operation(operation)
        except asyncio.CancelledError:
            with self._lock:
                operation.status = "cancelled"
                operation.stage = "cancelled"
                operation.error_code = "RUNTIME_INSTALL_CANCELLED"
                operation.updated_at = _utc_now()
                self._write_operation(operation)
            raise
        except Exception as exc:  # noqa: BLE001 - normalize unexpected installer failures into a stable operation result.
            with self._lock:
                if operation.status in _TERMINAL:
                    return
                detail = getattr(exc, "detail", None)
                supplied_code = detail.get("code") if isinstance(detail, dict) else None
                if (
                    not isinstance(supplied_code, str)
                    or not supplied_code.isascii()
                    or not supplied_code.replace("_", "").isalnum()
                ):
                    supplied_code = getattr(exc, "operation_error_code", None)
                if (
                    not isinstance(supplied_code, str)
                    or not supplied_code.isascii()
                    or not supplied_code.replace("_", "").isalnum()
                ):
                    supplied_code = None
                cancelled = operation.cancel_event.is_set() and (
                    "runtime_install_cancelled" in str(exc).lower()
                    or supplied_code == "RUNTIME_INSTALL_CANCELLED"
                )
                operation.status = "cancelled" if cancelled else "failed"
                operation.stage = "cancelled" if cancelled else "failed"
                operation.error_code = (
                    "RUNTIME_INSTALL_CANCELLED"
                    if cancelled
                    else supplied_code or "RUNTIME_INSTALL_FAILED"
                )
                operation.updated_at = _utc_now()
                self._write_operation(operation)

    def get(self, operation_id: str) -> dict[str, Any] | None:
        with self._lock:
            self._ensure_persistence()
            if self._state_path is not None:
                try:
                    with self._database() as connection:
                        row = connection.execute(
                            "SELECT * FROM runtime_install_operations WHERE operation_id=?",
                            (operation_id,),
                        ).fetchone()
                    if row is None:
                        return None
                    operation = self._from_row(row)
                    current = self._operations.get(operation_id)
                    if current is not None:
                        operation.task = current.task
                        operation.cancel_event = current.cancel_event
                    self._operations[operation_id] = operation
                    self._prune_memory()
                    return operation.public_snapshot()
                except (OSError, sqlite3.Error) as exc:
                    raise RuntimeError("runtime_operation_state_unavailable") from exc
            operation = self._operations.get(operation_id)
            return operation.public_snapshot() if operation else None

    def latest(self) -> dict[str, Any] | None:
        """Return the most recently created durable operation for UI recovery."""
        with self._lock:
            self._ensure_persistence()
            if self._state_path is not None:
                try:
                    with self._database() as connection:
                        row = connection.execute(
                            "SELECT * FROM runtime_install_operations ORDER BY created_at DESC, rowid DESC LIMIT 1"
                        ).fetchone()
                    if row is None:
                        return None
                    operation = self._from_row(row)
                    current = self._operations.get(operation.operation_id)
                    if current is not None:
                        operation.task = current.task
                        operation.cancel_event = current.cancel_event
                    self._operations[operation.operation_id] = operation
                    self._prune_memory()
                    return operation.public_snapshot()
                except (OSError, sqlite3.Error) as exc:
                    raise RuntimeError("runtime_operation_state_unavailable") from exc
            if not self._operations:
                return None
            return max(
                self._operations.values(), key=lambda item: item.created_at
            ).public_snapshot()

    def request_cancel(self, operation_id: str) -> dict[str, Any] | None:
        with self._lock:
            operation_snapshot = self.get(operation_id)
            if operation_snapshot is None:
                return None
            operation = self._operations[operation_id]
            if operation.status in _TERMINAL:
                return operation.public_snapshot()
            operation.cancellation_requested = True
            operation.cancel_event.set()
            operation.updated_at = _utc_now()
            self._write_operation(operation)
            return operation.public_snapshot()


def _default_state_path() -> Path | None:
    try:
        from agent.inference.managed_storage import ManagedInferenceStorage

        return (
            ManagedInferenceStorage.from_environment().app_state_root
            / "runtime-install-operations.sqlite3"
        )
    except (OSError, RuntimeError, ValueError):
        return None


runtime_install_operations = RuntimeInstallOperationManager(
    state_path=_default_state_path(),
    require_persistence=True,
)
