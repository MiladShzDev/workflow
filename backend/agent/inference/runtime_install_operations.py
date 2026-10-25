"""Process-scoped lifecycle for independently observable runtime installation operations.

Operation identifiers are opaque UUIDs. State survives client disconnects but is
intentionally process-local; a backend restart invalidates in-flight operations.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
import threading
from typing import Any, Awaitable, Callable
from uuid import uuid4


_TERMINAL = frozenset({"completed", "failed", "cancelled"})
_PUBLIC_STAGES = frozenset({
    "queued", "validating", "downloading", "staging", "activating",
    "complete", "failed", "cancelled",
})


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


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
            "cancellation_requested": self.cancel_event.is_set(),
        }


class RuntimeInstallOperationManager:
    """Bounded single-install manager with lock-protected terminal transitions."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._operations: dict[str, RuntimeInstallOperation] = {}

    def start(
        self,
        *,
        runtime_id: str,
        version: str,
        candidate_fingerprint: str,
        runner: Callable[[str, threading.Event, Callable[[dict[str, object]], None]], Awaitable[dict[str, Any]]],
    ) -> dict[str, Any]:
        with self._lock:
            active = [
                item for item in self._operations.values()
                if item.status not in _TERMINAL
            ]
            if active:
                raise RuntimeError("runtime_install_already_in_progress")
            # Bound memory use while keeping a useful recent-operation window.
            terminal_ids = [
                key for key, item in self._operations.items()
                if item.status in _TERMINAL
            ]
            while len(self._operations) >= 64 and terminal_ids:
                del self._operations[terminal_ids.pop(0)]
            if len(self._operations) >= 64:
                raise RuntimeError("runtime_operation_capacity_reached")
            operation = RuntimeInstallOperation(
                operation_id=str(uuid4()),
                runtime_id=runtime_id,
                version=version,
                candidate_fingerprint=candidate_fingerprint,
                status="running",
                stage="validating",
            )
            self._operations[operation.operation_id] = operation
            operation.task = asyncio.create_task(self._run(operation, runner))
            return operation.public_snapshot()

    async def _run(self, operation: RuntimeInstallOperation, runner) -> None:
        def report_progress(event: dict[str, object]) -> None:
            stage = event.get("stage")
            completed = event.get("completed", 0)
            total = event.get("total", 0)
            if stage not in _PUBLIC_STAGES or isinstance(completed, bool) or not isinstance(completed, int) or completed < 0 or isinstance(total, bool) or not isinstance(total, int) or total < 0:
                raise ValueError("invalid_runtime_progress_event")
            with self._lock:
                if operation.status in _TERMINAL:
                    return
                operation.stage = str(stage)
                operation.completed = completed
                operation.total = total
                operation.updated_at = _utc_now()

        try:
            result = await runner(operation.operation_id, operation.cancel_event, report_progress)
            with self._lock:
                # Activation result wins if the updater crossed its atomic commit
                # point before cancellation was observed.
                if isinstance(result, dict) and result.get("status") == "installed_and_activated":
                    operation.result = {
                        key: result[key] for key in (
                            "status", "runtime_id", "version", "candidate_fingerprint",
                            "runtime_selected_for_inference", "download_started",
                            "installation_enabled", "generation_enabled",
                        ) if key in result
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
        except asyncio.CancelledError:
            # The asyncio task is not cancelled by the API; explicit cancellation
            # is cooperative via the threading.Event and updater checkpoints.
            with self._lock:
                operation.status = "cancelled"
                operation.stage = "cancelled"
                operation.error_code = "RUNTIME_INSTALL_CANCELLED"
                operation.updated_at = _utc_now()
            raise
        except Exception as exc:
            with self._lock:
                if operation.status in _TERMINAL:
                    return
                detail = getattr(exc, "detail", None)
                reported_code = detail.get("code") if isinstance(detail, dict) else None
                cancelled = operation.cancel_event.is_set() and (
                    "runtime_install_cancelled" in str(exc).lower()
                    or reported_code == "RUNTIME_INSTALL_CANCELLED"
                )
                operation.status = "cancelled" if cancelled else "failed"
                operation.stage = "cancelled" if cancelled else "failed"
                detail = getattr(exc, "detail", None)
                supplied_code = detail.get("code") if isinstance(detail, dict) else None
                if not isinstance(supplied_code, str) or not supplied_code.isascii() or not supplied_code.replace("_", "").isalnum():
                    supplied_code = None
                operation.error_code = (
                    "RUNTIME_INSTALL_CANCELLED" if cancelled
                    else supplied_code or getattr(exc, "operation_error_code", None) or "RUNTIME_INSTALL_FAILED"
                )
                operation.updated_at = _utc_now()

    def get(self, operation_id: str) -> dict[str, Any] | None:
        with self._lock:
            operation = self._operations.get(operation_id)
            return operation.public_snapshot() if operation else None

    def request_cancel(self, operation_id: str) -> dict[str, Any] | None:
        with self._lock:
            operation = self._operations.get(operation_id)
            if operation is None:
                return None
            if operation.status in _TERMINAL:
                return operation.public_snapshot()
            operation.cancel_event.set()
            operation.updated_at = _utc_now()
            return operation.public_snapshot()


runtime_install_operations = RuntimeInstallOperationManager()
