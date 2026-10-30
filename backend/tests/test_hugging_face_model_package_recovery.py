from __future__ import annotations

import asyncio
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

    def test_recovery_ignores_symlinked_task_journal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            folder = HuggingFaceModelPackageTaskManager._Task__missing if False else None
            model_dir = root / "org--model-test"
            model_dir.mkdir()
            outside = root / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            (model_dir / ".myagent-download-task.json").symlink_to(outside)

            manager = HuggingFaceModelPackageTaskManager()
            asyncio.run(manager.recover(str(root)))
            self.assertEqual(asyncio.run(manager.list_tasks()), [])


if __name__ == "__main__":
    unittest.main()
