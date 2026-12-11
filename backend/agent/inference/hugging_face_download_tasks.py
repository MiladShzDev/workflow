"""In-process lifecycle manager for explicit, cancellable Hugging Face model downloads."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from agent.inference.model_artifact_downloader import (
    HuggingFaceModelArtifactDownloader,
    ModelArtifactDownloadError,
)


_ACTIVE_STATES = {"queued", "running", "cancelling"}
_TERMINAL_STATES = {"cancelled", "failed", "completed"}
_MAX_ACTIVE_DOWNLOADS = 2
_MAX_RETAINED_TASKS = 100


@dataclass
class _DownloadTask:
    task_id: str
    fingerprint: tuple[str, str, str, str]
    repo_id: str
    revision: str
    filename: str
    expected_sha256: str
    model_store_root: str
    source_path: str | None = None
    status: str = "queued"
    bytes_received: int = 0
    total_bytes: int | None = None
    result: dict[str, Any] | None = None
    error_code: str | None = None
    task: asyncio.Task[None] | None = field(default=None, repr=False)

    def snapshot(self) -> dict[str, Any]:
        percent = None
        if self.total_bytes is not None and self.total_bytes > 0:
            percent = min(100, int(self.bytes_received * 100 / self.total_bytes))
        return {
            "task_id": self.task_id,
            "status": self.status,
            "model_id": self.repo_id,
            "revision": self.revision,
            "artifact_filename": self.filename,
            "bytes_received": self.bytes_received,
            "total_bytes": self.total_bytes,
            "progress_percent": percent,
            "result": self.result,
            "error_code": self.error_code,
        }


class HuggingFaceDownloadTaskManager:
    """Bounded process-local task lifecycle; cancellation delegates to the downloader."""

    def __init__(
        self,
        downloader: HuggingFaceModelArtifactDownloader | None = None,
        *,
        completion_callback: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        if completion_callback is not None and not callable(completion_callback):
            raise TypeError("download_completion_callback_invalid")
        self._downloader = downloader or HuggingFaceModelArtifactDownloader()
        self._completion_callback = completion_callback
        self._tasks: dict[str, _DownloadTask] = {}
        self._lock = asyncio.Lock()

    async def start(
        self,
        *,
        repo_id: str,
        revision: str,
        filename: str,
        expected_sha256: str,
        model_store_root: str,
        source_path: str | None = None,
    ) -> dict[str, Any]:
        fingerprint = (repo_id, revision, filename, expected_sha256.lower())
        async with self._lock:
            for existing in self._tasks.values():
                if existing.fingerprint == fingerprint and existing.status in _ACTIVE_STATES:
                    raise ValueError("model_download_already_active")
            active_count = sum(item.status in _ACTIVE_STATES for item in self._tasks.values())
            if active_count >= _MAX_ACTIVE_DOWNLOADS:
                raise ValueError("model_download_concurrency_limit")
            record = _DownloadTask(
                task_id=uuid4().hex,
                fingerprint=fingerprint,
                repo_id=repo_id,
                revision=revision,
                filename=filename,
                expected_sha256=expected_sha256.lower(),
                model_store_root=model_store_root,
                source_path=source_path,
            )
            self._tasks[record.task_id] = record
            record.task = asyncio.create_task(self._run(record))
            self._prune_terminal_tasks()
            return record.snapshot()

    async def _run(self, record: _DownloadTask) -> None:
        record.status = "running"

        def report_progress(received: int, total: int | None) -> None:
            record.bytes_received = max(0, received)
            record.total_bytes = total if isinstance(total, int) and total > 0 else None

        extra = {"source_path": record.source_path} if record.source_path else {}
        try:
            record.result = await self._downloader.download(
                repo_id=record.repo_id,
                revision=record.revision,
                filename=record.filename,
                expected_sha256=record.expected_sha256,
                model_store_root=record.model_store_root,
                consent_granted=True,
                progress_callback=report_progress,
                **extra,
            )
            if self._completion_callback is not None:
                try:
                    await asyncio.to_thread(
                        self._completion_callback,
                        {
                            "repo_id": record.repo_id,
                            "revision": record.revision,
                            "filename": record.filename,
                            "expected_sha256": record.expected_sha256,
                            "model_store_root": record.model_store_root,
                            "source_path": record.source_path,
                            "result": record.result,
                        },
                    )
                except (OSError, TypeError, ValueError, RuntimeError):
                    record.status = "failed"
                    record.error_code = "MODEL_COMPONENT_PROVENANCE_WRITE_FAILED"
                    record.result = None
                    return
            record.status = "completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            record.error_code = "MODEL_DOWNLOAD_CANCELLED"
        except ModelArtifactDownloadError as exc:
            record.status = "failed"
            record.error_code = str(exc).upper()
        except (OSError, RuntimeError, TypeError, ValueError):
            record.status = "failed"
            record.error_code = "MODEL_DOWNLOAD_FAILED"
        finally:
            self._prune_terminal_tasks(protected_task_id=record.task_id)

    async def get(self, task_id: str) -> dict[str, Any] | None:
        async with self._lock:
            record = self._tasks.get(task_id)
            return record.snapshot() if record is not None else None

    async def list_tasks(self) -> list[dict[str, Any]]:
        async with self._lock:
            return [record.snapshot() for record in self._tasks.values()]

    async def cancel(self, task_id: str) -> dict[str, Any] | None:
        async with self._lock:
            record = self._tasks.get(task_id)
            if record is None:
                return None
            if record.status in _TERMINAL_STATES:
                return record.snapshot()
            record.status = "cancelling"
            task = record.task
            if task is not None:
                task.cancel()
        if task is not None:
            try:
                await task
            except asyncio.CancelledError:
                # Defensive: _run normally consumes cancellation after cleanup.
                pass
        # If cancellation wins before the coroutine's first scheduling turn,
        # its body never executes the CancelledError handler.
        async with self._lock:
            current = self._tasks.get(task_id)
            if current is not None and current.status == "cancelling":
                current.status = "cancelled"
                current.error_code = "MODEL_DOWNLOAD_CANCELLED"
        return await self.get(task_id)

    def _prune_terminal_tasks(self, *, protected_task_id: str | None = None) -> None:
        """Bound history without deleting the task whose terminal state just changed."""
        terminal = [
            key for key, value in self._tasks.items()
            if value.status in _TERMINAL_STATES and key != protected_task_id
        ]
        excess = max(0, len(self._tasks) - _MAX_RETAINED_TASKS)
        for key in terminal[:excess]:
            self._tasks.pop(key, None)
