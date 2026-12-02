import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStateRecoveryTests(unittest.TestCase):
    def test_terminal_reconciliation_skips_ordinary_and_nonterminal_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("ordinary-terminal-request", "provider-a", "ordinary request")
            self.assertTrue(manager.update_status("ordinary-terminal-request", "queued"))
            self.assertTrue(manager.update_status("ordinary-terminal-request", "running"))
            self.assertTrue(manager.set_response(
                "ordinary-terminal-request",
                {"success": True, "status": "completed"},
            ))

            manager.create(
                "computer-use-active-request",
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
            )
            self.assertTrue(manager.update_status("computer-use-active-request", "queued"))

            callback = Mock()
            manager._on_terminal = callback
            with patch.object(manager._logger, "error") as log_error:
                self.assertEqual(manager.reconcile_terminal_requests(), 0)

            log_error.assert_not_called()
            callback.assert_not_called()

    def test_running_request_is_failed_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("running-001", "provider_a", "execute task")
            self.assertTrue(manager.update_status("running-001", "queued"))
            self.assertTrue(manager.update_status("running-001", "running"))

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("running-001")["status"], "running")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("running-001")

            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"],
                {
                    "success": False,
                    "status": "failed",
                    "reason": "Execution interrupted by process restart",
                },
            )

    def test_queued_request_is_failed_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("queued-001", "provider_a", "execute task")
            self.assertTrue(manager.update_status("queued-001", "queued"))

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("queued-001")["status"], "queued")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("queued-001")

            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"]["reason"],
                "Execution interrupted by process restart",
            )

    def test_multiple_interrupted_requests_are_recovered_together(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)

            manager.create("queued-batch-001", "provider_a", "queued task")
            manager.create("running-batch-001", "provider_b", "running task")
            manager.create("completed-batch-001", "provider_c", "completed task")

            self.assertTrue(
                manager.update_status("queued-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("running-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("running-batch-001", "running")
            )
            self.assertTrue(
                manager.update_status("completed-batch-001", "queued")
            )
            self.assertTrue(
                manager.update_status("completed-batch-001", "running")
            )
            self.assertTrue(
                manager.set_response(
                    "completed-batch-001",
                    {"success": True, "status": "completed", "result": "ok"},
                )
            )

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.recover_interrupted_requests(), 2)

            for request_id in ("queued-batch-001", "running-batch-001"):
                state = reloaded.get(request_id)
                self.assertEqual(state["status"], "failed")
                self.assertEqual(
                    state["response"]["reason"],
                    "Execution interrupted by process restart",
                )

            completed = reloaded.get("completed-batch-001")
            self.assertEqual(completed["status"], "completed")
            self.assertEqual(
                completed["response"],
                {"success": True, "status": "completed", "result": "ok"},
            )

    def test_admitted_computer_use_request_is_failed_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            self.assertTrue(manager.register_local_computer_use_request(
                "computer-use-001", "provider_local", "open Calculator",
                model_id="model-local",
            ))
            self.assertTrue(manager.update_status("computer-use-001", "queued"))
            self.assertTrue(manager.update_status("computer-use-001", "running"))
            self.assertTrue(manager.update_status("computer-use-001", "awaiting_computer_use"))
            admitted, _ = manager.run_if_operation_action_active(
                "computer-use-001", "a" * 32,
                lambda: {"action_id": "b" * 32},
            )
            self.assertTrue(admitted)

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.get("computer-use-001")["status"], "awaiting_computer_use")
            self.assertEqual(reloaded.recover_interrupted_requests(), 1)
            state = reloaded.get("computer-use-001")
            self.assertEqual(state["status"], "failed")
            self.assertIs(state["computer_use_execution_admitted"], True)
            self.assertEqual(
                state["response"]["reason"],
                "Execution interrupted by process restart",
            )

    def test_feedback_restart_recovery_requires_exact_builtin_claim_metadata(self):
        class StringSubclass(str):
            def __init__(self, value):
                self.compared = False

            def __eq__(self, other):
                self.compared = True
                raise AssertionError("untrusted recovery string comparison executed")

            __hash__ = str.__hash__

        class DictSubclass(dict):
            def get(self, key, default=None):
                raise AssertionError("untrusted recovery mapping accessed")

        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))

            def create_running(request_id):
                manager.create(
                    request_id,
                    "provider-a",
                    "Continue Computer Use",
                    computer_use_enabled=True,
                )
                self.assertTrue(manager.update_status(request_id, "queued"))
                self.assertTrue(manager.update_status(request_id, "running"))

            create_running("valid-feedback-recovery")
            manager.requests["valid-feedback-recovery"].update({
                "computer_use_feedback_state": "queued",
                "computer_use_feedback_operation_id": "a" * 32,
                "computer_use_feedback_digest": "d" * 64,
            })

            create_running("malformed-feedback-state-recovery")
            malformed_feedback_state = StringSubclass("queued")
            manager.requests["malformed-feedback-state-recovery"].update({
                "computer_use_feedback_state": malformed_feedback_state,
                "computer_use_feedback_operation_id": "b" * 32,
                "computer_use_feedback_digest": "e" * 64,
            })

            create_running("malformed-feedback-operation-recovery")
            malformed_feedback_operation = StringSubclass("c" * 32)
            manager.requests["malformed-feedback-operation-recovery"].update({
                "computer_use_feedback_state": "queued",
                "computer_use_feedback_operation_id": malformed_feedback_operation,
                "computer_use_feedback_digest": "f" * 64,
            })

            create_running("malformed-feedback-digest-recovery")
            malformed_feedback_digest = StringSubclass("g" * 64)
            manager.requests["malformed-feedback-digest-recovery"].update({
                "computer_use_feedback_state": "queued",
                "computer_use_feedback_operation_id": "h" * 32,
                "computer_use_feedback_digest": malformed_feedback_digest,
            })

            create_running("untrusted-status-recovery")
            untrusted_status = StringSubclass("running")
            manager.requests["untrusted-status-recovery"]["status"] = untrusted_status

            create_running("untrusted-identity-recovery")
            untrusted_request_id = StringSubclass("untrusted-identity-recovery")
            manager.requests["untrusted-identity-recovery"]["request_id"] = untrusted_request_id

            create_running("custom-mapping-recovery")
            manager.requests["custom-mapping-recovery"] = DictSubclass(
                manager.requests["custom-mapping-recovery"]
            )

            recovered = manager.recover_interrupted_requests()

            self.assertEqual(recovered, 4)
            self.assertEqual(
                manager.get("valid-feedback-recovery")["response"]["reason"],
                "computer_use_feedback_dispatch_interrupted",
            )
            for request_id in (
                "malformed-feedback-state-recovery",
                "malformed-feedback-operation-recovery",
                "malformed-feedback-digest-recovery",
            ):
                self.assertEqual(
                    manager.get(request_id)["response"]["reason"],
                    "Execution interrupted by process restart",
                )
            self.assertEqual(str(manager.requests["untrusted-status-recovery"]["status"]), "running")
            self.assertEqual(str(manager.requests["untrusted-identity-recovery"]["request_id"]), "untrusted-identity-recovery")
            self.assertIsInstance(manager.requests["custom-mapping-recovery"], DictSubclass)
            self.assertFalse(malformed_feedback_state.compared)
            self.assertFalse(malformed_feedback_operation.compared)
            self.assertFalse(malformed_feedback_digest.compared)
            self.assertFalse(untrusted_status.compared)
            self.assertFalse(untrusted_request_id.compared)

    def test_terminal_requests_are_unchanged_after_explicit_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("completed-001", "provider_a", "done")
            self.assertTrue(manager.update_status("completed-001", "queued"))
            self.assertTrue(manager.update_status("completed-001", "running"))
            self.assertTrue(
                manager.set_response(
                    "completed-001",
                    {"success": True, "status": "completed", "result": "ok"},
                )
            )

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(reloaded.recover_interrupted_requests(), 0)
            state = reloaded.get("completed-001")

            self.assertEqual(state["status"], "completed")
            self.assertEqual(
                state["response"],
                {"success": True, "status": "completed", "result": "ok"},
            )

    def test_recovery_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("running-002", "provider_a", "execute task")
            self.assertTrue(manager.update_status("running-002", "queued"))
            self.assertTrue(manager.update_status("running-002", "running"))

            self.assertEqual(manager.recover_interrupted_requests(), 1)
            self.assertEqual(manager.recover_interrupted_requests(), 0)
            self.assertEqual(manager.get("running-002")["status"], "failed")


if __name__ == "__main__":
    unittest.main()
