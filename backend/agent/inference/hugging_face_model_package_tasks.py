"""Bounded in-process tasks for resumable Hugging Face model packages."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
)

_ACTIVE = {"queued", "running", "cancelling"}
_TERMINAL = {"cancelled", "failed", "completed"}
_MAX_ACTIVE = 2
_MAX_HISTORY = 100


@dataclass
class _Task:
    task_id: str
    repo_id: str
    revision: str
    files: list[dict[str, Any]]
    root: str
    status: str = "queued"
    bytes_received: int = 0
    total_bytes: int | None = None
    current_file: str | None = None
    result: dict[str, Any] | None = None
    error_code: str | None = None
    task: asyncio.Task[None] | None = field(default=None, repr=False)

    def snapshot(self) -> dict[str, Any]:
        percent = None
        if self.total_bytes:
            percent = min(100, int(self.bytes_received * 100 / self.total_bytes))
        return {
            "task_id": self.task_id, "model_id": self.repo_id,
            "revision": self.revision, "status": self.status,
            "bytes_received": self.bytes_received, "total_bytes": self.total_bytes,
            "progress_percent": percent, "current_file": self.current_file,
            "result": self.result, "error_code": self.error_code,
        }


class HuggingFaceModelPackageTaskManager:
    """Task lifecycle wrapper; resumable bytes are owned by the package downloader."""

    def __init__(self, downloader: HuggingFaceModelPackageDownloader | None = None):
        self._downloader = downloader or HuggingFaceModelPackageDownloader()
        self._tasks: dict[str, _Task] = {}
        self._lock = asyncio.Lock()

    async def start(self, *, repo_id: str, revision: str, files: list[dict[str, Any]], model_store_root: str) -> dict[str, Any]:
        fingerprint = (repo_id, revision, tuple((x["filename"], x["sha256"]) for x in files))
        async with self._lock:
            for item in self._tasks.values():
                other = (item.repo_id, item.revision, tuple((x["filename"], x["sha256"]) for x in item.files))
                if other == fingerprint and item.status in _ACTIVE:
                    raise ValueError("model_download_already_active")
            if sum(x.status in _ACTIVE for x in self._tasks.values()) >= _MAX_ACTIVE:
                raise ValueError("model_download_concurrency_limit")
            record = _Task(uuid4().hex, repo_id, revision, files, model_store_root)
            self._tasks[record.task_id] = record
            record.task = asyncio.create_task(self._run(record))
            self._prune()
            return record.snapshot()

    async def _run(self, record: _Task) -> None:
        record.status = "running"
        def progress(received: int, total: int | None, filename: str) -> None:
            record.bytes_received = received
            record.total_bytes = total
            record.current_file = filename
        try:
            record.result = await self._downloader.download(
                repo_id=record.repo_id, revision=record.revision, files=record.files,
                model_store_root=record.root, consent_granted=True, progress_callback=progress,
            )
            record.status = "completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            record.error_code = "MODEL_DOWNLOAD_CANCELLED"
        except ModelPackageDownloadError as exc:
            record.status = "failed"
            record.error_code = str(exc).upper()
        except Exception:
            record.status = "failed"
            record.error_code = "MODEL_DOWNLOAD_FAILED"
        finally:
            self._prune(protected=record.task_id)

    async def get(self, task_id: str) -> dict[str, Any] | None:
        async with self._lock:
            item = self._tasks.get(task_id)
            return item.snapshot() if item else None

    async def list_tasks(self) -> list[dict[str, Any]]:
        async with self._lock:
            return [item.snapshot() for item in self._tasks.values()]

    async def cancel(self, task_id: str) -> dict[str, Any] | None:
        async with self._lock:
            item = self._tasks.get(task_id)
            if item is None:
                return None
            if item.status in _TERMINAL:
                return item.snapshot()
            item.status = "cancelling"
            task = item.task
            if task:
                task.cancel()
        if task:
            try:
                await task
            except asyncio.CancelledError:
                pass
        async with self._lock:
            item = self._tasks.get(task_id)
            if item and item.status == "cancelling":
                item.status = "cancelled"
                item.error_code = "MODEL_DOWNLOAD_CANCELLED"
            return item.snapshot() if item else None

    def _prune(self, protected: str | None = None) -> None:
        excess = max(0, len(self._tasks) - _MAX_HISTORY)
        for key, value in list(self._tasks.items()):
            if excess <= 0:
                break
            if value.status in _TERMINAL and key != protected:
                self._tasks.pop(key, None)
                excess -= 1
