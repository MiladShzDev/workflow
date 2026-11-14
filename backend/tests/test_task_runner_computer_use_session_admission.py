import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore
from agent.task_runner import TaskRunner


class TaskRunnerComputerUseSessionAdmissionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.request_manager = RequestStateManager(RequestStore(str(root / "requests")))
        self.session_store = ComputerUseSessionStore(root / "sessions")
        self.runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(timeout_seconds=180),
            context=Mock(),
            request_manager=self.request_manager,
            intent_integration=Mock(),
            computer_use_session_store=self.session_store,
        )

    def tearDown(self):
        self.temp.cleanup()

    async def test_task_admission_creates_durable_session_bound_to_request_identity(self):
        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "queued")
        request_id = result["id"]
        request = self.request_manager.get(request_id)
        session = self.session_store.find_by_request(request_id)

        self.assertIsNotNone(session)
        self.assertEqual(session["request_id"], request_id)
        self.assertEqual(session["conversation_id"], "c" * 32)
        self.assertEqual(session["provider_id"], "provider-local")
        self.assertEqual(session["model_id"], "model-local")
        self.assertEqual(session["provider_fingerprint"], "a" * 64)
        self.assertEqual(session["status"], "created")
        self.assertLessEqual(
            session["deadline_at"],
            request["deadline_at"],
        )
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    async def test_computer_use_admission_fails_closed_without_session_store(self):
        self.runner.computer_use_session_store = None

        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            self.request_manager.get(result["id"])["status"],
            "failed",
        )


if __name__ == "__main__":
    unittest.main()
