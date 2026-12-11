from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from agent.inference.hugging_face_download_tasks import (
    HuggingFaceDownloadTaskManager,
    _DownloadTask,
)


class _ControlledDownloader:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.release = asyncio.Event()

    async def download(self, *, repo_id, revision, filename, expected_sha256, model_store_root, consent_granted, progress_callback=None):
        self.started.set()
        if progress_callback is not None:
            progress_callback(25, 100)
        await self.release.wait()
        return {
            "status": "downloaded_and_digest_verified",
            "model_id": repo_id,
            "revision": revision,
            "artifact_filename": filename,
            "path": str(Path(model_store_root) / filename),
            "size_bytes": 100,
            "sha256": expected_sha256,
            "generation_enabled": False,
            "model_loaded": False,
        }


class HuggingFaceDownloadTaskManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_tracks_real_byte_progress_and_completion(self):
        downloader = _ControlledDownloader()
        manager = HuggingFaceDownloadTaskManager(downloader=downloader)
        with tempfile.TemporaryDirectory() as root:
            started = await manager.start(repo_id="org/model", revision="a" * 40, filename="model.gguf", expected_sha256="b" * 64, model_store_root=root)
            self.assertEqual(started["status"], "queued")
            task_id = started["task_id"]
            await downloader.started.wait()
            running = await manager.get(task_id)
            self.assertEqual(running["status"], "running")
            self.assertEqual(running["bytes_received"], 25)
            self.assertEqual(running["total_bytes"], 100)
            self.assertEqual(running["progress_percent"], 25)
            downloader.release.set()
            for _ in range(20):
                current = await manager.get(task_id)
                if current["status"] == "completed":
                    break
                await asyncio.sleep(0)
            self.assertEqual(current["status"], "completed")
            self.assertEqual(current["result"]["sha256"], "b" * 64)

    async def test_cancel_waits_for_task_cleanup_and_is_terminal(self):
        downloader = _ControlledDownloader()
        manager = HuggingFaceDownloadTaskManager(downloader=downloader)
        with tempfile.TemporaryDirectory() as root:
            started = await manager.start(repo_id="org/model", revision="a" * 40, filename="model.gguf", expected_sha256="b" * 64, model_store_root=root)
            await downloader.started.wait()
            cancelled = await manager.cancel(started["task_id"])
            self.assertEqual(cancelled["status"], "cancelled")
            self.assertEqual(cancelled["error_code"], "MODEL_DOWNLOAD_CANCELLED")
            self.assertIsNone(cancelled["result"])


    async def test_cancel_before_first_scheduling_turn_reaches_terminal_state(self):
        downloader = _ControlledDownloader()
        manager = HuggingFaceDownloadTaskManager(downloader=downloader)
        with tempfile.TemporaryDirectory() as root:
            started = await manager.start(repo_id="org/model", revision="a" * 40, filename="model.gguf", expected_sha256="b" * 64, model_store_root=root)
            cancelled = await manager.cancel(started["task_id"])
            self.assertEqual(cancelled["status"], "cancelled")
            self.assertEqual(cancelled["error_code"], "MODEL_DOWNLOAD_CANCELLED")
            self.assertFalse(downloader.started.is_set())

    async def test_rejects_duplicate_active_download(self):
        downloader = _ControlledDownloader()
        manager = HuggingFaceDownloadTaskManager(downloader=downloader)
        with tempfile.TemporaryDirectory() as root:
            kwargs = {
                "repo_id": "org/model",
                "revision": "a" * 40,
                "filename": "model.gguf",
                "expected_sha256": "b" * 64,
                "model_store_root": root,
            }
            await manager.start(**kwargs)
            await downloader.started.wait()
            with self.assertRaisesRegex(ValueError, "model_download_already_active"):
                await manager.start(**kwargs)

    async def test_bounds_concurrent_downloads(self):
        downloader = _ControlledDownloader()
        manager = HuggingFaceDownloadTaskManager(downloader=downloader)
        with tempfile.TemporaryDirectory() as root:
            for index in range(2):
                await manager.start(repo_id=f"org/model-{index}", revision="a" * 40, filename="model.gguf", expected_sha256="b" * 64, model_store_root=root)
            await downloader.started.wait()
            with self.assertRaisesRegex(ValueError, "model_download_concurrency_limit"):
                await manager.start(repo_id="org/model-third", revision="a" * 40, filename="model.gguf", expected_sha256="b" * 64, model_store_root=root)

    async def test_pruning_never_removes_task_that_just_completed(self):
        manager = HuggingFaceDownloadTaskManager(downloader=_ControlledDownloader())
        protected = _DownloadTask(
            task_id="newly-completed",
            fingerprint=("org/model", "a" * 40, "model.gguf", "b" * 64),
            repo_id="org/model",
            revision="a" * 40,
            filename="model.gguf",
            expected_sha256="b" * 64,
            model_store_root="/tmp/models",
            status="completed",
        )
        manager._tasks[protected.task_id] = protected
        for index in range(100):
            record = _DownloadTask(
                task_id=f"terminal-{index}",
                fingerprint=(f"org/model-{index}", "a" * 40, "model.gguf", "b" * 64),
                repo_id=f"org/model-{index}",
                revision="a" * 40,
                filename="model.gguf",
                expected_sha256="b" * 64,
                model_store_root="/tmp/models",
                status="failed",
            )
            manager._tasks[record.task_id] = record

        manager._prune_terminal_tasks(protected_task_id=protected.task_id)

        self.assertIn(protected.task_id, manager._tasks)
        self.assertLessEqual(len(manager._tasks), 100)
        self.assertNotIn("terminal-0", manager._tasks)
