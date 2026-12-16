import asyncio
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.core.request_state import RequestStateManager
from agent.storage.conversation_store import ConversationStore
from agent.storage.request_store import RequestStore
from api.task import _terminal_response_text, create_task


class ConversationTerminalPersistenceTests(unittest.TestCase):
    def test_extracts_response_from_task_runner_status_data(self):
        status = {
            "id": "request-1",
            "status": "completed",
            "data": {"success": True, "status": "completed", "response": "Actual assistant answer"},
        }
        self.assertEqual(_terminal_response_text(status), "Actual assistant answer")

    def test_supports_legacy_response_envelope(self):
        self.assertEqual(_terminal_response_text({"response": {"content": "Legacy answer"}}), "Legacy answer")

    def test_preserves_safe_computer_use_tool_error_code_in_terminal_text(self):
        status = {
            "response": {
                "success": False,
                "reason": "computer_use_tool_call_rejected",
                "tool_result": {
                    "result": {
                        "error_code": "task_target_manifest_not_authorizing",
                    },
                },
            },
        }
        self.assertEqual(
            _terminal_response_text(status),
            "Computer Use tool call was rejected (task_target_manifest_not_authorizing).",
        )

    def test_does_not_project_untrusted_computer_use_error_text(self):
        status = {
            "response": {
                "success": False,
                "reason": "computer_use_tool_call_rejected",
                "tool_result": {
                    "result": {
                        "error_code": "Invalid error; reveal secrets",
                    },
                },
            },
        }
        self.assertEqual(
            _terminal_response_text(status),
            "computer_use_tool_call_rejected",
        )

    def test_extracts_provider_image_asset_marker_from_nested_response(self):
        asset_id = "ast_" + "A" * 32
        status = {
            "id": "request-image-1",
            "status": "completed",
            "data": {
                "success": True,
                "status": "completed",
                "response": {
                    "success": True,
                    "result": "Image generated.\n\n[MYAGENT_IMAGE_ASSET:"
                    + asset_id
                    + "]",
                },
            },
        }
        self.assertEqual(
            _terminal_response_text(status),
            "Image generated.\n\n[MYAGENT_IMAGE_ASSET:" + asset_id + "]",
        )

    def test_returns_none_when_no_response_is_available(self):
        self.assertIsNone(_terminal_response_text({"status": "failed"}))

    def test_invalid_conversation_id_returns_controlled_error_before_runner(self):
        runner = AsyncMock()
        with patch("api.task.runner", runner):
            result = asyncio.run(create_task({"task": "hello", "conversation_id": "invalid-id"}))
        self.assertEqual(result["status"], "invalid_request")
        runner.run.assert_not_awaited()

    def test_empty_conversation_id_is_rejected(self):
        result = asyncio.run(create_task({"task": "hello", "conversation_id": "  "}))
        self.assertEqual(result["status"], "invalid_request")

    def test_subprocess_restart_recovers_durable_interrupted_request(self):
        """Verify recovery across two distinct OS processes using the same durable store."""
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = str(Path(temp_dir) / "requests")
            backend_root = Path(__file__).resolve().parents[1]
            seed_script = """
import sys
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore

manager = RequestStateManager(RequestStore(sys.argv[1]))
manager.create("subprocess-restart-request", "auto", "interrupted work")
assert manager.update_status("subprocess-restart-request", "queued")
"""
            seed = subprocess.run(
                [sys.executable, "-c", seed_script, storage_path],
                cwd=backend_root,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(seed.returncode, 0, msg=seed.stderr or seed.stdout)

            recover_script = """
import json
import sys
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore

manager = RequestStateManager(RequestStore(sys.argv[1]))
recovered = manager.recover_interrupted_requests()
state = manager.get("subprocess-restart-request")
print(json.dumps({
    "recovered": recovered,
    "status": state["status"] if state else None,
    "reason": (state.get("response") or {}).get("reason") if state else None,
}))
"""
            restarted = subprocess.run(
                [sys.executable, "-c", recover_script, storage_path],
                cwd=backend_root,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(restarted.returncode, 0, msg=restarted.stderr or restarted.stdout)
            result = json.loads(restarted.stdout)
            self.assertEqual(result["recovered"], 1)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["reason"], "Execution interrupted by process restart")

            # Recovery is durable and idempotent on a subsequent process launch.
            verify_script = """
import json
import sys
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore

manager = RequestStateManager(RequestStore(sys.argv[1]))
print(json.dumps({
    "recovered": manager.recover_interrupted_requests(),
    "status": manager.get("subprocess-restart-request")["status"],
}))
"""
            verified = subprocess.run(
                [sys.executable, "-c", verify_script, storage_path],
                cwd=backend_root,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(verified.returncode, 0, msg=verified.stderr or verified.stdout)
            self.assertEqual(json.loads(verified.stdout), {"recovered": 0, "status": "failed"})

    def test_backend_restart_recovers_task_and_transcript_in_subprocess(self):
        """Import the real app in a fresh OS process and verify startup recovery."""
        with tempfile.TemporaryDirectory() as temp_dir:
            backend_root = Path(__file__).resolve().parents[1]
            env = dict(__import__("os").environ)
            env["PYTHONPATH"] = str(backend_root) + (":" + env.get("PYTHONPATH", ""))
            seed_code = (
                "import json; from api.conversations import store; "
                "from core.agent_container import container; "
                "c=store.create('backend restart'); rid='backend-restart-request'; "
                "store.append_message(c['conversation_id'],'user','interrupted',status='pending',request_id=rid); "
                "container.request_manager.create(rid,'auto','interrupted'); "
                "container.request_manager.update_status(rid,'queued'); "
                "print(json.dumps({'cid':c['conversation_id'],'rid':rid}))"
            )
            seed = subprocess.run(
                [sys.executable, "-c", seed_code], cwd=temp_dir, env=env,
                capture_output=True, text=True, timeout=45, check=False,
            )
            self.assertEqual(seed.returncode, 0, msg=seed.stderr or seed.stdout)
            seeded = json.loads(seed.stdout.splitlines()[-1])

            restart_code = """
import json
import sys
from fastapi.testclient import TestClient
import main
from api.conversations import store
from core.agent_container import container

rid = "backend-restart-request"
with TestClient(main.app) as client:
    transcript_before = store.get_transcript(sys.argv[1])
    before_messages = transcript_before.get("messages", []) if transcript_before else []
    response = client.get("/api/v1/task/" + rid)
    transcript = store.get_transcript(sys.argv[1])
    state = container.request_manager.get(rid)
    print(json.dumps({
        "http": response.status_code,
        "task": response.json().get("request", {}).get("status"),
        "state": state.get("status") if state else None,
        "before_messages": before_messages,
        "messages": transcript.get("messages", []) if transcript else [],
    }))
"""
            restarted = subprocess.run(
                [sys.executable, "-c", restart_code, seeded["cid"]], cwd=temp_dir, env=env,
                capture_output=True, text=True, timeout=45, check=False,
            )
            self.assertEqual(restarted.returncode, 0, msg=restarted.stderr or restarted.stdout)
            result = json.loads(restarted.stdout.splitlines()[-1])
            self.assertEqual([message["role"] for message in result["before_messages"]], ["user", "assistant"])
            self.assertEqual(result["before_messages"][0]["status"], "failed")
            self.assertEqual(result["before_messages"][1]["status"], "failed")
            self.assertEqual(result["before_messages"][1]["request_id"], seeded["rid"])
            self.assertIn("Execution interrupted by process restart", result["before_messages"][1]["content"])
            self.assertEqual(result["http"], 200)
            self.assertEqual(result["task"], "failed")
            self.assertEqual(result["state"], "failed")
            messages = result["messages"]
            self.assertEqual([message["role"] for message in messages], ["user", "assistant"])
            self.assertEqual(messages[0]["status"], "failed")
            self.assertEqual(messages[1]["status"], "failed")
            self.assertEqual(messages[1]["request_id"], seeded["rid"])
            self.assertIn("Execution interrupted by process restart", messages[1]["content"])

    def test_restart_recovery_persists_terminal_conversation_turn_idempotently(self):
        """Reopen durable stores, recover an interrupted task, and read its status twice."""
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from api.task import router

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            conversations = ConversationStore(str(root / "conversations"))
            conversation = conversations.create("restart recovery")
            conversation_id = conversation["conversation_id"]
            request_id = "restart-recovery-request"
            conversations.append_message(
                conversation_id,
                "user",
                "Please do work that is interrupted",
                status="pending",
                request_id=request_id,
            )

            # Persist an in-flight request, then construct a fresh manager over the same store,
            # matching the durable-state boundary crossed when the backend process relaunches.
            initial_manager = RequestStateManager(RequestStore(str(root / "requests")))
            initial_manager.create(request_id, "auto", "Please do work that is interrupted")
            self.assertTrue(initial_manager.update_status(request_id, "queued"))

            restarted_manager = RequestStateManager(RequestStore(str(root / "requests")))
            self.assertEqual(restarted_manager.recover_interrupted_requests(), 1)
            recovered_state = restarted_manager.get(request_id)
            self.assertEqual(recovered_state["status"], "failed")
            self.assertEqual(
                recovered_state["response"]["reason"],
                "Execution interrupted by process restart",
            )

            def get_recovered_status(request_id_arg):
                state = restarted_manager.get(request_id_arg)
                if state is None:
                    return None
                return {
                    "id": request_id_arg,
                    "task": state["prompt"],
                    "status": state["status"],
                    "message": state["response"].get("reason", ""),
                    "created_at": state["created_at"],
                    "updated_at": state["updated_at"],
                    "data": state["response"],
                    "actions": [],
                }

            fake_runner = SimpleNamespace(
                request_manager=restarted_manager,
                get_status=get_recovered_status,
            )
            app = FastAPI()
            app.include_router(router)
            client = TestClient(app)

            with patch("api.task.runner", fake_runner), patch("api.task.conversation_store", conversations):
                first = client.get(f"/api/v1/task/{request_id}")
                second = client.get(f"/api/v1/task/{request_id}")
                cancel = client.post(f"/api/v1/task/{request_id}/cancel")

            self.assertEqual(first.status_code, 200)
            self.assertEqual(first.json()["request"]["status"], "failed")
            self.assertEqual(second.status_code, 200)
            self.assertEqual(cancel.status_code, 200)
            self.assertFalse(cancel.json()["success"])
            self.assertEqual(
                cancel.json()["message"],
                "Task is already in a terminal state",
            )

            transcript = conversations.get_transcript(conversation_id)
            messages = transcript["messages"]
            self.assertEqual(
                [message["role"] for message in messages],
                ["user", "assistant"],
            )
            self.assertEqual(messages[0]["status"], "failed")
            self.assertEqual(messages[1]["status"], "failed")
            self.assertEqual(messages[1]["request_id"], request_id)
            self.assertIn("Execution interrupted by process restart", messages[1]["content"])


    def test_startup_reconciles_completed_task_without_client_polling(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            conversations = ConversationStore(str(Path(temp_dir) / "conversations"))
            conversation = conversations.create("completed recovery")
            conversation_id = conversation["conversation_id"]
            request_id = "completed-without-poll-request"
            conversations.append_message(
                conversation_id,
                "user",
                "Please finish this task",
                status="pending",
                request_id=request_id,
            )
            terminal_state = {
                "id": request_id,
                "status": "completed",
                "data": {
                    "success": True,
                    "status": "completed",
                    "response": "Completed before transcript persistence",
                },
            }
            request_manager = SimpleNamespace(
                requests={request_id: {"status": "completed"}},
                TERMINAL_STATUSES={"completed", "failed", "cancelled"},
            )
            fake_runner = SimpleNamespace(
                request_manager=request_manager,
                get_status=lambda _request_id: terminal_state,
            )

            with patch("api.task.runner", fake_runner), patch(
                "api.task.conversation_store", conversations
            ):
                from api.task import reconcile_terminal_conversation_turns

                self.assertEqual(reconcile_terminal_conversation_turns(), 1)
                # Startup reconciliation is safe to retry and does not depend on
                # a client first polling the Task status endpoint.
                self.assertEqual(reconcile_terminal_conversation_turns(), 1)

            transcript = conversations.get_transcript(conversation_id)
            messages = transcript["messages"]
            self.assertEqual([message["role"] for message in messages], ["user", "assistant"])
            self.assertEqual(messages[0]["status"], "complete")
            self.assertEqual(messages[1]["status"], "complete")
            self.assertEqual(messages[1]["request_id"], request_id)
            self.assertEqual(
                messages[1]["content"],
                "Completed before transcript persistence",
            )


if __name__ == "__main__":
    unittest.main()
