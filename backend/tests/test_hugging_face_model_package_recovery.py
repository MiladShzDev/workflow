from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.hugging_face_model_package_tasks import (
    HuggingFaceModelPackageTaskManager,
    _Task,
)


class HuggingFaceModelPackageRecoveryTests(unittest.TestCase):
    def test_active_task_is_restored_as_interrupted_and_partial_bytes_are_retained(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            files = [{
                "filename": "model.gguf",
                "sha256": "a" * 64,
                "size_bytes": 1024,
            }]
            first = HuggingFaceModelPackageTaskManager()
            record = _Task(
                task_id="1" * 32,
                repo_id="org/model",
                revision="b" * 40,
                files=files,
                root=str(root),
                status="running",
                bytes_received=512,
                total_bytes=1024,
                current_file="model.gguf",
            )
            first._persist(record)

            restored = HuggingFaceModelPackageTaskManager()
            asyncio.run(restored.recover(str(root)))
            task = asyncio.run(restored.get(record.task_id))

            self.assertIsNotNone(task)
            self.assertEqual(task["status"], "cancelled")
            self.assertEqual(task["error_code"], "PROCESS_RESTARTED_PARTIAL_RETAINED")
            self.assertEqual(task["bytes_received"], 512)
            self.assertEqual(task["progress_percent"], 50)

    def test_recovery_skips_invalid_size_journal_and_continues_scanning(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            manager = HuggingFaceModelPackageTaskManager()
            valid = _Task(
                task_id="1" * 32, repo_id="org/valid-model", revision="a" * 40,
                files=[{"filename": "model.gguf", "sha256": "a" * 64, "size_bytes": 1024}],
                root=str(root), status="completed",
            )
            invalid = _Task(
                task_id="2" * 32, repo_id="org/invalid-model", revision="b" * 40,
                files=[{"filename": "model.gguf", "sha256": "b" * 64, "size_bytes": 1024}],
                root=str(root), status="completed",
            )
            manager._persist(valid)
            manager._persist(invalid)

            invalid_journal = manager._journal_path(invalid)
            payload = json.loads(invalid_journal.read_text("utf-8"))
            payload["files"][0]["size_bytes"] = 0
            invalid_journal.write_text(json.dumps(payload), encoding="utf-8")

            asyncio.run(manager.recover(str(root)))
            tasks = asyncio.run(manager.list_tasks())

            self.assertEqual([task["task_id"] for task in tasks], [valid.task_id])
            self.assertTrue(invalid_journal.is_file())

    def test_recovery_ignores_symlinked_task_journal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            model_dir = root / "org--model-test"
            model_dir.mkdir()
            outside = root / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            (model_dir / ".myagent-download-task.json").symlink_to(outside)

            manager = HuggingFaceModelPackageTaskManager()
            asyncio.run(manager.recover(str(root)))
            self.assertEqual(asyncio.run(manager.list_tasks()), [])




    def test_hugging_face_token_is_transient_and_never_written_to_recovery_journal(self):
        from agent.inference.model_package_downloader import HuggingFaceModelPackageDownloader

        class CapturingDownloader:
            model_directory = staticmethod(HuggingFaceModelPackageDownloader.model_directory)

            async def download(self, **kwargs):
                self.received_token = kwargs.get("hf_token")
                return {"status": "downloaded_digest_verified_and_gguf_validated"}

        async def run():
            with tempfile.TemporaryDirectory() as temporary:
                root = str(Path(temporary).resolve())
                downloader = CapturingDownloader()
                manager = HuggingFaceModelPackageTaskManager(downloader=downloader)
                task = await manager.start(
                    repo_id="org/model", revision="c" * 40,
                    files=[{"filename": "model.gguf", "sha256": "d" * 64, "size_bytes": 10}],
                    model_store_root=root, hf_token="hf_abcdefghij123456",
                )
                record = manager._tasks[task["task_id"]]
                await record.task
                journal = manager._journal_path(record).read_text("utf-8")
                self.assertEqual(downloader.received_token, "hf_abcdefghij123456")
                self.assertNotIn("hf_abcdefghij123456", journal)
                self.assertIsNone(record.hf_token)
        asyncio.run(run())


    def test_image_package_type_survives_task_journal_recovery(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            first = HuggingFaceModelPackageTaskManager()
            record = _Task(
                task_id="3" * 32,
                repo_id="org/image-model",
                revision="d" * 40,
                files=[{
                    "filename": "model_index.json",
                    "sha256": None,
                    "git_sha1": "a" * 40,
                    "size_bytes": 128,
                }],
                root=str(root),
                package_type="mlx_image",
                status="completed",
            )
            first._persist(record)
            restored = HuggingFaceModelPackageTaskManager()
            asyncio.run(restored.recover(str(root)))
            task = asyncio.run(restored.get(record.task_id))
            self.assertIsNotNone(task)
            self.assertEqual(task["package_type"], "mlx_image")


if __name__ == "__main__":
    unittest.main()
