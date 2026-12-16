"""Durable task journal for resumable Hugging Face model packages."""
from __future__ import annotations

import asyncio
import errno
import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from agent.inference.model_package_downloader import (
    HuggingFaceModelPackageDownloader,
    ModelPackageDownloadError,
    _validate_file,
    _validate_model_metadata,
)
from agent.inference.model_sources import (
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
)

_ACTIVE = {"queued", "running", "cancelling"}
_TERMINAL = {"cancelled", "failed", "completed"}
_MAX_ACTIVE = 2
_MAX_HISTORY = 100
_JOURNAL = ".myagent-download-task.json"
_PERSIST_PROGRESS_BYTES = 8 * 1024 * 1024


@dataclass
class _Task:
    task_id: str
    repo_id: str
    revision: str
    files: list[dict[str, Any]]
    root: str
    package_type: str = "gguf"
    model_metadata: dict[str, Any] = field(default_factory=dict)
    status: str = "queued"
    bytes_received: int = 0
    total_bytes: int | None = None
    current_file: str | None = None
    result: dict[str, Any] | None = None
    error_code: str | None = None
    task: asyncio.Task[None] | None = field(default=None, repr=False)
    last_persisted_bytes: int = 0
    hf_token: str | None = field(default=None, repr=False)

    def snapshot(self) -> dict[str, Any]:
        percent = None
        if self.total_bytes:
            percent = min(100, int(self.bytes_received * 100 / self.total_bytes))
        return {
            "task_id": self.task_id, "model_id": self.repo_id,
            "revision": self.revision, "package_type": self.package_type, "status": self.status,
            "bytes_received": self.bytes_received, "total_bytes": self.total_bytes,
            "progress_percent": percent, "current_file": self.current_file,
            "result": self.result, "error_code": self.error_code,
        }


class HuggingFaceModelPackageTaskManager:
    """Task lifecycle wrapper; package bytes and task journal survive restarts."""

    def __init__(self, downloader: HuggingFaceModelPackageDownloader | None = None):
        self._downloader = downloader or HuggingFaceModelPackageDownloader()
        self._tasks: dict[str, _Task] = {}
        self._lock = asyncio.Lock()
        self._recovered_roots: set[str] = set()

    def _journal_path(self, record: _Task) -> Path:
        folder = self._downloader.model_directory(record.root, record.repo_id, record.revision)
        path = folder / _JOURNAL
        if path.is_symlink():
            raise ModelPackageDownloadError("unsafe_task_journal")
        return path

    def _persist(self, record: _Task) -> None:
        path = self._journal_path(record)
        payload = {
            "task_id": record.task_id, "repo_id": record.repo_id,
            "revision": record.revision, "files": record.files, "root": record.root,
            "package_type": record.package_type,
            "model_metadata": record.model_metadata,
            "status": record.status, "bytes_received": record.bytes_received,
            "total_bytes": record.total_bytes, "current_file": record.current_file,
            "result": record.result, "error_code": record.error_code,
        }
        fd, temporary = tempfile.mkstemp(prefix=".task-", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)

    async def recover(self, model_store_root: str) -> None:
        root = Path(model_store_root)
        if root.is_symlink() or not root.is_dir() or root.resolve(strict=True) != root:
            raise ModelPackageDownloadError("unsafe_model_store_root")
        root_key = str(root)
        async with self._lock:
            if root_key in self._recovered_roots:
                return
            self._recovered_roots.add(root_key)
            for folder in root.iterdir():
                if folder.is_symlink() or not folder.is_dir():
                    continue
                resolved = folder.resolve(strict=True)
                if resolved.parent != root:
                    continue
                journal = resolved / _JOURNAL
                if journal.is_symlink() or not journal.is_file():
                    continue
                try:
                    if journal.stat().st_size > 1024 * 1024:
                        continue
                    data = json.loads(journal.read_text("utf-8"))
                    task_id = data["task_id"]
                    repo_id = validate_hugging_face_repo_id(data["repo_id"])
                    revision = validate_hugging_face_revision(data["revision"])
                    raw_files = data["files"]
                    if (not isinstance(task_id, str) or len(task_id) != 32
                            or any(ch not in "0123456789abcdef" for ch in task_id)
                            or not isinstance(raw_files, list) or not 1 <= len(raw_files) <= 256
                            or data.get("root") != root_key):
                        continue
                    files = []
                    for raw_file in raw_files:
                        filename, digest, size = _validate_file(raw_file)
                        files.append({
                            "filename": filename,
                            "sha256": digest if not digest.startswith("git-sha1:") else None,
                            "git_sha1": digest.removeprefix("git-sha1:") if digest.startswith("git-sha1:") else None,
                            "size_bytes": size,
                        })
                    status = data.get("status")
                    error = data.get("error_code")
                    if status in _ACTIVE:
                        status = "cancelled"
                        error = "PROCESS_RESTARTED_PARTIAL_RETAINED"
                    received = data.get("bytes_received", 0)
                    total = data.get("total_bytes")
                    if isinstance(received, bool) or not isinstance(received, int) or received < 0:
                        continue
                    if total is not None and (isinstance(total, bool) or not isinstance(total, int) or total < 0):
                        continue
                    package_type = data.get("package_type", "gguf")
                    if not isinstance(package_type, str) or package_type not in {"gguf", "mlx_image", "model_package", "whisper_cpp"}:
                        continue
                    model_metadata = _validate_model_metadata(data.get("model_metadata", {}))
                    record = _Task(
                        task_id=task_id, repo_id=repo_id, revision=revision,
                        files=files, root=root_key, package_type=package_type,
                        model_metadata=model_metadata,
                        status=status if status in _TERMINAL else "failed",
                        bytes_received=received, total_bytes=total,
                        current_file=data.get("current_file") if isinstance(data.get("current_file"), str) else None,
                        result=data.get("result") if isinstance(data.get("result"), dict) else None,
                        error_code=error if isinstance(error, str) else None,
                    )
                    self._tasks.setdefault(task_id, record)
                    if record.status == "cancelled" and error == "PROCESS_RESTARTED_PARTIAL_RETAINED":
                        self._persist(record)
                except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, ModelPackageDownloadError):
                    continue
            self._prune()

    async def start(self, *, repo_id: str, revision: str, files: list[dict[str, Any]], model_store_root: str, hf_token: str | None = None, package_type: str = "gguf", model_metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        if package_type not in {"gguf", "mlx_image", "model_package", "whisper_cpp"}:
            raise ValueError("unsupported_model_package_type")
        try:
            model_metadata = _validate_model_metadata(model_metadata or {})
        except ModelPackageDownloadError as exc:
            raise ValueError(str(exc)) from exc
        await self.recover(model_store_root)
        fingerprint = (package_type, repo_id, revision, tuple((x["filename"], x.get("sha256"), x.get("git_sha1")) for x in files))
        async with self._lock:
            for item in self._tasks.values():
                other = (item.package_type, item.repo_id, item.revision, tuple((x["filename"], x.get("sha256"), x.get("git_sha1")) for x in item.files))
                if other == fingerprint and item.status in _ACTIVE:
                    raise ValueError("model_download_already_active")
            if sum(x.status in _ACTIVE for x in self._tasks.values()) >= _MAX_ACTIVE:
                raise ValueError("model_download_concurrency_limit")
            record = _Task(
                uuid4().hex, repo_id, revision, files, model_store_root,
                package_type=package_type, model_metadata=model_metadata, hf_token=hf_token,
            )
            self._tasks[record.task_id] = record
            self._persist(record)
            record.task = asyncio.create_task(self._run(record))
            self._prune()
            return record.snapshot()

    async def _run(self, record: _Task) -> None:
        record.status = "running"
        self._persist(record)

        def progress(received: int, total: int | None, filename: str) -> None:
            record.bytes_received = received
            record.total_bytes = total
            record.current_file = filename
            if received - record.last_persisted_bytes >= _PERSIST_PROGRESS_BYTES:
                self._persist(record)
                record.last_persisted_bytes = received

        try:
            record.result = await self._downloader.download(
                repo_id=record.repo_id, revision=record.revision, files=record.files,
                model_store_root=record.root, consent_granted=True, hf_token=record.hf_token,
                progress_callback=progress, package_type=record.package_type,
                model_metadata=record.model_metadata,
            )
            record.status = "completed"
        except asyncio.CancelledError:
            record.status = "cancelled"
            record.error_code = "MODEL_DOWNLOAD_CANCELLED"
        except ModelPackageDownloadError as exc:
            record.status = "failed"
            record.error_code = str(exc).upper()
        except httpx.TimeoutException:
            record.status = "failed"
            record.error_code = "DOWNLOAD_TIMEOUT"
        except httpx.TransportError:
            record.status = "failed"
            record.error_code = "DOWNLOAD_NETWORK_ERROR"
        except OSError as exc:
            record.status = "failed"
            record.error_code = "INSUFFICIENT_DISK_SPACE" if exc.errno in {errno.ENOSPC, getattr(errno, "EDQUOT", -1)} else "STORAGE_PERMISSION_DENIED" if exc.errno in {errno.EACCES, errno.EPERM, errno.EROFS} else "STORAGE_IO_ERROR"
        except Exception:  # noqa: BLE001 - persist unexpected worker failures
            record.status = "failed"
            record.error_code = "MODEL_DOWNLOAD_INTERNAL_ERROR"
        finally:
            record.hf_token = None
            self._persist(record)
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
            self._persist(item)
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
            if item:
                # Cancellation can win before _run starts; clear the transient
                # credential here as well as in _run's finally block.
                item.hf_token = None
                self._persist(item)
            return item.snapshot() if item else None

    def _prune(self, protected: str | None = None) -> None:
        excess = max(0, len(self._tasks) - _MAX_HISTORY)
        for key, value in list(self._tasks.items()):
            if excess <= 0:
                break
            if value.status in _TERMINAL and key != protected:
                self._tasks.pop(key, None)
                excess -= 1
