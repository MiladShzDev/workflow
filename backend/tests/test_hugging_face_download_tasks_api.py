from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime import RuntimeRegistry
from api.native_inference import router


class _FakeDownloadTaskManager:
    def __init__(self) -> None:
        self.tasks = {}
        self.next_id = "task-123"

    async def start(self, **kwargs):
        task = {
            "task_id": self.next_id,
            "status": "queued",
            "model_id": kwargs["repo_id"],
            "revision": kwargs["revision"],
            "artifact_filename": kwargs["filename"],
            "bytes_received": 0,
            "total_bytes": None,
            "progress_percent": None,
            "result": None,
            "error_code": None,
        }
        self.tasks[self.next_id] = task
        return task

    async def get(self, task_id):
        return self.tasks.get(task_id)

    async def list_tasks(self):
        return list(self.tasks.values())

    async def cancel(self, task_id):
        task = self.tasks.get(task_id)
        if task is not None and task["status"] in {"queued", "running", "cancelling"}:
            task["status"] = "cancelled"
            task["error_code"] = "MODEL_DOWNLOAD_CANCELLED"
        return task


class HuggingFaceDownloadTaskApiTests(unittest.TestCase):
    def _client(self):
        app = FastAPI()
        app.state.native_runtime_registry = RuntimeRegistry()
        app.include_router(router)
        return TestClient(app)

    def test_start_download_task_requires_validated_artifact_and_returns_task_id(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            artifact = {
                "repo_id": "org/model",
                "revision": "a" * 40,
                "filename": "model.gguf",
                "expected_sha256": "b" * 64,
            }
            manager = _FakeDownloadTaskManager()
            with (
                patch(
                    "api.native_inference._prepare_hugging_face_download",
                    new=AsyncMock(return_value=(root, artifact)),
                ),
                patch(
                    "agent.inference.hugging_face_download_tasks.HuggingFaceDownloadTaskManager",
                    return_value=manager,
                ),
                self._client() as client,
            ):
                        response = client.post("/api/v1/native-inference/hugging-face/download-tasks", json={**artifact, "consent_granted": True})
                        self.assertEqual(response.status_code, 202, response.text)
                        self.assertEqual(response.json()["download"]["task_id"], "task-123")
                        self.assertFalse(response.json()["generation_enabled"])
                        status = client.get("/api/v1/native-inference/hugging-face/download-tasks/task-123")
                        self.assertEqual(status.status_code, 200)
                        self.assertEqual(status.json()["download"]["status"], "queued")
                        listed = client.get("/api/v1/native-inference/hugging-face/download-tasks")
                        self.assertEqual(len(listed.json()["downloads"]), 1)
                        cancelled = client.delete("/api/v1/native-inference/hugging-face/download-tasks/task-123")
                        self.assertEqual(cancelled.status_code, 200)
                        self.assertEqual(cancelled.json()["download"]["status"], "cancelled")

    def test_missing_task_returns_not_found(self):
        with self._client() as client:
            response = client.get("/api/v1/native-inference/hugging-face/download-tasks/missing")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"]["code"], "MODEL_DOWNLOAD_TASK_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
