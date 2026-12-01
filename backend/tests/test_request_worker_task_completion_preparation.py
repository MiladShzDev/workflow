import asyncio
import tempfile
import threading
import unittest
from unittest.mock import AsyncMock, Mock

from agent.computer_use.provider_tool_interaction_lifecycle import (
    ProviderToolInteractionLifecycle,
)
from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker
from agent.storage.request_store import RequestStore


class CompletedTaskEngine:
    async def execute(self, *_args, **_kwargs):
        return {"success": True, "status": "completed", "result": "verified"}


class RequestWorkerTaskCompletionPreparationTests(unittest.TestCase):
    def _worker(self, prepare):
        lifecycle = Mock(spec=ProviderToolInteractionLifecycle)
        lifecycle.begin_request_interaction.return_value = object()
        worker = RequestWorker(
            CompletedTaskEngine(),
            prepare_computer_use_completion=prepare,
            computer_use_interaction_lifecycle=lifecycle,
            prepare_computer_use_tool_turn=AsyncMock(return_value=object()),
        )
        return worker, lifecycle

    def _manager(self, before_complete):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        manager = RequestStateManager(
            RequestStore(temporary.name),
            before_complete=before_complete,
            prepare_complete=lambda _request_id: self.fail(
                "RequestWorker must supply its offloaded preparation result"
            ),
        )
        manager.create(
            "request-worker-task-completion",
            "provider-api",
            "open and verify editor",
            computer_use_enabled=True,
            computer_use_deadline_seconds=30,
        )
        self.assertTrue(manager.update_status("request-worker-task-completion", "queued"))
        return manager

    def test_task_evidence_preparation_runs_off_event_loop_before_locked_commit(self):
        loop_thread_id = threading.get_ident()
        preparation_thread_ids = []
        commit_states = []
        manager = self._manager(
            lambda request_id: commit_states.append(manager.get(request_id)["status"]) or True
        )

        def prepare(_request_id):
            preparation_thread_ids.append(threading.get_ident())
            return True

        worker, lifecycle = self._worker(prepare)
        result = asyncio.run(worker.process(
            request_id="request-worker-task-completion",
            project_id="project",
            capability="text-generation",
            task="open and verify editor",
            request_manager=manager,
        ))

        self.assertEqual(result["status"], "completed")
        self.assertNotEqual(preparation_thread_ids, [loop_thread_id])
        self.assertEqual(commit_states, ["running"])
        self.assertEqual(
            manager.get("request-worker-task-completion")["status"],
            "completed",
        )

    def test_failed_preparation_prevents_request_completion_commit(self):
        commit_calls = []
        manager = self._manager(lambda _request_id: commit_calls.append("commit") or True)
        worker, lifecycle = self._worker(lambda _request_id: False)
        result = asyncio.run(worker.process(
            request_id="request-worker-task-completion",
            project_id="project",
            capability="text-generation",
            task="open and verify editor",
            request_manager=manager,
        ))

        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["reason"], "computer_use_task_completion_unverified")
        self.assertEqual(commit_calls, [])
        self.assertEqual(
            manager.get("request-worker-task-completion")["status"],
            "failed",
        )


if __name__ == "__main__":
    unittest.main()
