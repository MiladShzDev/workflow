import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore
from tests.request_store_isolation import RequestStoreIsolationMixin


class RequestStateResponseContractTests(RequestStoreIsolationMixin, unittest.TestCase):

    def _create_running_request(self, manager, request_id):
        manager.create(request_id, "auto", "test prompt")
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))

    def test_feedback_claim_and_operation_scope_release_share_one_durable_save(self):
        manager = RequestStateManager()
        request_id = "request-feedback-atomic-claim"
        operation_id = "a" * 32
        feedback_digest = "d" * 64
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.bind_computer_use_operation(
            request_id,
            operation_id,
            provider_id="provider-a",
            model_id="model-a",
        ))

        with patch.object(manager.store, "save", wraps=manager.store.save) as save:
            self.assertTrue(manager.release_operation_scope_and_prepare_computer_use_feedback(
                request_id,
                operation_id=operation_id,
                feedback_digest=feedback_digest,
            ))

        save.assert_called_once()
        state = manager.get(request_id)
        self.assertEqual(state["status"], "queued")
        self.assertIsNone(state["computer_use_operation_id"])
        self.assertIsNone(state["computer_use_operation_action_id"])
        self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
        self.assertEqual(state["computer_use_feedback_digest"], feedback_digest)
        self.assertEqual(state["computer_use_feedback_state"], "queued")

    def test_feedback_claim_save_failure_preserves_operation_scope_and_request_state(self):
        manager = RequestStateManager()
        request_id = "request-feedback-atomic-claim-save-failure"
        operation_id = "b" * 32
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.bind_computer_use_operation(
            request_id,
            operation_id,
            provider_id="provider-a",
            model_id="model-a",
        ))
        before = manager.get(request_id)

        with patch.object(manager.store, "save", side_effect=OSError("disk unavailable")) as save:
            self.assertFalse(manager.release_operation_scope_and_prepare_computer_use_feedback(
                request_id,
                operation_id=operation_id,
                feedback_digest="e" * 64,
            ))

        save.assert_called_once()
        self.assertEqual(manager.get(request_id), before)

    def test_computer_use_feedback_terminalization_releases_scope_in_same_persisted_transition(self):
        manager = RequestStateManager()
        request_id = "request-feedback-atomic-terminalization"
        operation_id = "a" * 32
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.bind_computer_use_operation(
            request_id,
            operation_id,
            provider_id="provider-a",
            model_id="model-a",
        ))
        terminal_callback = Mock()
        manager._on_terminal = terminal_callback
        session_guard = Mock(return_value=True)

        self.assertTrue(manager.terminalize_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            reason="computer_use_feedback_deadline_elapsed",
            session_guard=session_guard,
        ))

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"],
            {
                "success": False,
                "status": "failed",
                "reason": "computer_use_feedback_deadline_elapsed",
            },
        )
        self.assertIsNone(state["computer_use_operation_id"])
        self.assertIsNone(state["computer_use_operation_action_id"])
        session_guard.assert_called_once()
        terminal_callback.assert_called_once_with(request_id)

    def test_computer_use_feedback_terminalization_rejects_stale_session_guard_without_mutation(self):
        manager = RequestStateManager()
        request_id = "request-feedback-stale-terminalization"
        operation_id = "b" * 32
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.bind_computer_use_operation(
            request_id,
            operation_id,
            provider_id="provider-a",
            model_id="model-a",
        ))
        terminal_callback = Mock()
        manager._on_terminal = terminal_callback

        self.assertFalse(manager.terminalize_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            reason="computer_use_session_expired",
            session_guard=Mock(return_value=False),
        ))

        state = manager.get(request_id)
        self.assertEqual(state["status"], "awaiting_computer_use")
        self.assertEqual(state["computer_use_operation_id"], operation_id)
        self.assertIsNone(state["response"])
        terminal_callback.assert_not_called()

    def test_feedback_dispatch_guard_rejection_terminalizes_atomically_and_preserves_claim(self):
        manager = RequestStateManager()
        request_id = "request-feedback-dispatch-guard-rejected"
        operation_id = "c" * 32
        feedback_digest = "d" * 64
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))
        terminal_callback = Mock()
        manager._on_terminal = terminal_callback
        admission = Mock(return_value=None)

        result = manager.run_computer_use_feedback_dispatch_admission(
            request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
            admission=admission,
            terminalize_on_rejection=True,
        )

        self.assertIsNone(result)
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"],
            {
                "success": False,
                "status": "failed",
                "reason": "computer_use_feedback_session_admission_rejected",
            },
        )
        self.assertEqual(state["computer_use_feedback_operation_id"], operation_id)
        self.assertEqual(state["computer_use_feedback_digest"], feedback_digest)
        self.assertEqual(state["computer_use_feedback_state"], "queued")
        admission.assert_called_once()
        terminal_callback.assert_called_once_with(request_id)

    def test_feedback_dispatch_guard_rejection_is_not_applied_to_stale_claim(self):
        manager = RequestStateManager()
        request_id = "request-feedback-dispatch-stale-claim"
        operation_id = "e" * 32
        feedback_digest = "f" * 64
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))
        admission = Mock(return_value=None)

        result = manager.run_computer_use_feedback_dispatch_admission(
            request_id,
            operation_id=operation_id,
            feedback_digest="0" * 64,
            admission=admission,
            terminalize_on_rejection=True,
        )

        self.assertIsNone(result)
        self.assertEqual(manager.get(request_id)["status"], "queued")
        admission.assert_not_called()

    def test_terminal_cleanup_logs_metadata_only_and_retries_after_failure(self):
        request_id = "request-terminal-cleanup-safe-diagnostics"
        callback = Mock(side_effect=[
            RuntimeError("sensitive storage path and payload details"),
            None,
        ])
        manager = RequestStateManager(on_terminal=callback)
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))

        with (
            patch.object(manager._logger, "error") as safe_log,
            patch.object(manager._logger, "exception") as traceback_log,
        ):
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "status": "failed", "reason": "operation failed"},
            ))

        safe_log.assert_called_once_with(
            "REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED request_id=%s status=%s error_type=%s",
            request_id,
            "failed",
            "RuntimeError",
        )
        traceback_log.assert_not_called()
        self.assertIn(request_id, manager._terminal_cleanup_pending)

        self.assertEqual(manager.retry_terminal_cleanup(), 1)
        self.assertEqual(callback.call_count, 2)
        self.assertNotIn(request_id, manager._terminal_cleanup_pending)

    def test_terminal_reconciliation_rejects_non_builtin_snapshot_state(self):
        broken_id = "request-terminal-reconcile-snapshot-unreadable"
        valid_id = "request-terminal-reconcile-snapshot-valid"
        manager = RequestStateManager()
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class UnreadableSnapshot(dict):
            accessor_called = False

            def get(self, key, default=None):
                self.accessor_called = True
                raise RuntimeError("untrusted snapshot accessor must not run")

        with manager._computer_use_admission_lock:
            manager.requests[broken_id] = UnreadableSnapshot(
                manager.requests[broken_id]
            )
        callback = Mock()
        manager._on_terminal = callback

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.reconcile_terminal_requests(), 1)

        callback.assert_called_once_with(valid_id)
        self.assertNotIn(broken_id, manager._terminal_cleanup_pending)
        self.assertFalse(manager.requests[broken_id].accessor_called)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_INVALID_STATE", output)
        self.assertNotIn("REQUEST_TERMINAL_RECONCILIATION_CANDIDATE_READ_FAILED", output)
        self.assertNotIn("untrusted snapshot accessor must not run", output)

    def test_terminal_reconciliation_rejects_non_builtin_live_candidate_state(self):
        broken_id = "request-terminal-reconcile-live-unreadable"
        valid_id = "request-terminal-reconcile-live-valid"
        manager = RequestStateManager()
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class UnreadableLiveRequest(dict):
            accessor_called = False

            def get(self, key, default=None):
                self.accessor_called = True
                raise RuntimeError("untrusted live accessor must not run")

        snapshot_requests = manager.snapshot_requests

        def corrupt_live_candidate(*, status=None):
            snapshots = snapshot_requests(status=status)
            with manager._computer_use_admission_lock:
                manager.requests[broken_id] = UnreadableLiveRequest(
                    manager.requests[broken_id]
                )
            return snapshots

        callback = Mock()
        manager._on_terminal = callback
        with (
            patch.object(
                manager,
                "snapshot_requests",
                side_effect=corrupt_live_candidate,
            ),
            self.assertLogs("agent.core.request_state", level="ERROR") as captured,
        ):
            self.assertEqual(manager.reconcile_terminal_requests(), 1)

        callback.assert_called_once_with(valid_id)
        self.assertNotIn(broken_id, manager._terminal_cleanup_pending)
        self.assertFalse(manager.requests[broken_id].accessor_called)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH", output)
        self.assertIn(broken_id, output)
        self.assertNotIn("REQUEST_TERMINAL_RECONCILIATION_CANDIDATE_READ_FAILED", output)
        self.assertNotIn("untrusted live accessor must not run", output)

    def test_terminal_reconciliation_revalidates_live_request_after_snapshot(self):
        manager = RequestStateManager()
        request_id = "request-terminal-reconcile-live-check"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.set_response(
            request_id,
            {"success": False, "reason": "interrupted"},
        ))
        terminal_callback = Mock()
        manager._on_terminal = terminal_callback
        snapshot_requests = manager.snapshot_requests

        def mutate_after_snapshot(*, status=None):
            snapshots = snapshot_requests(status=status)
            with manager._computer_use_admission_lock:
                manager.requests[request_id]["computer_use_enabled"] = False
            return snapshots

        with patch.object(manager, "snapshot_requests", side_effect=mutate_after_snapshot):
            self.assertEqual(manager.reconcile_terminal_requests(), 0)

        terminal_callback.assert_not_called()

    def test_terminal_reconciliation_isolates_live_snapshot_failures(self):
        broken_id = "request-terminal-reconcile-unreadable"
        mismatch_id = "request-terminal-reconcile-identity-mismatch"
        valid_id = "request-terminal-reconcile-independent"
        manager = RequestStateManager()
        for request_id in (broken_id, mismatch_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class UncopyableValue:
            def __deepcopy__(self, memo):
                raise RuntimeError("private terminal Request payload")

        callback = Mock()
        manager._on_terminal = callback
        snapshot_requests = manager.snapshot_requests

        def corrupt_live_candidates(*, status=None):
            snapshots = snapshot_requests(status=status)
            manager.requests[broken_id]["unavailable_payload"] = UncopyableValue()
            manager.requests[mismatch_id]["request_id"] = "different-request-id"
            return snapshots

        with (
            patch.object(manager, "snapshot_requests", side_effect=corrupt_live_candidates),
            self.assertLogs("agent.core.request_state", level="ERROR") as captured,
        ):
            self.assertEqual(manager.reconcile_terminal_requests(), 1)

        callback.assert_called_once_with(valid_id)
        self.assertIn(broken_id, manager._terminal_cleanup_pending)
        self.assertNotIn(valid_id, manager._terminal_cleanup_pending)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_RECONCILIATION_SNAPSHOT_FAILED", output)
        self.assertIn("REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH", output)
        self.assertIn(broken_id, output)
        self.assertIn(mismatch_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private terminal Request payload", output)

    def test_terminal_reconciliation_retries_request_omitted_by_initial_snapshot_copy(self):
        broken_id = "request-terminal-reconcile-initial-copy-failure"
        manager = RequestStateManager()
        manager.create(
            broken_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(broken_id, "queued"))
        self.assertTrue(manager.update_status(broken_id, "running"))
        self.assertTrue(manager.set_response(
            broken_id,
            {"success": False, "reason": "interrupted"},
        ))

        class FailsFirstCopy:
            def __init__(self):
                self.copy_attempts = 0

            def __deepcopy__(self, memo):
                self.copy_attempts += 1
                if self.copy_attempts == 1:
                    raise RuntimeError("private initial snapshot payload")
                return self

        manager.requests[broken_id]["unavailable_payload"] = FailsFirstCopy()
        callback = Mock()
        manager._on_terminal = callback

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.reconcile_terminal_requests(), 0)

        callback.assert_not_called()
        self.assertIn(broken_id, manager._terminal_cleanup_pending)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_COPY_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private initial snapshot payload", output)

        self.assertEqual(manager.retry_terminal_cleanup(), 1)
        callback.assert_called_once_with(broken_id)
        self.assertNotIn(broken_id, manager._terminal_cleanup_pending)

    def test_terminal_cleanup_retry_passes_an_isolated_state_snapshot(self):
        manager = RequestStateManager()
        request_id = "request-terminal-cleanup-retry-snapshot"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.set_response(
            request_id,
            {"success": False, "reason": "interrupted"},
        ))
        manager._terminal_cleanup_pending.add(request_id)

        def mutate_callback_state(_request_id, state):
            state["response"]["reason"] = "mutated by cleanup callback"

        with patch.object(
            manager,
            "_notify_terminal",
            side_effect=mutate_callback_state,
        ):
            self.assertEqual(manager.retry_terminal_cleanup(), 1)

        self.assertEqual(
            manager.get(request_id)["response"]["reason"],
            "interrupted",
        )

    def test_terminal_cleanup_retry_skips_unreadable_request_and_continues(self):
        broken_id = "request-terminal-cleanup-unreadable"
        valid_id = "request-terminal-cleanup-independent"
        callback = Mock(side_effect=[
            RuntimeError("private cleanup failure"),
            RuntimeError("private cleanup failure"),
            None,
        ])
        manager = RequestStateManager(on_terminal=callback)

        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class UncopyableValue:
            def __deepcopy__(self, memo):
                raise RuntimeError("private terminal Request payload")

        manager.requests[broken_id]["unavailable_payload"] = UncopyableValue()

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.retry_terminal_cleanup(), 1)

        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_CLEANUP_SNAPSHOT_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private terminal Request payload", output)
        self.assertIn(broken_id, manager._terminal_cleanup_pending)
        self.assertNotIn(valid_id, manager._terminal_cleanup_pending)
        self.assertEqual(callback.call_count, 3)
        self.assertEqual(manager.get(valid_id)["status"], "failed")

    def test_terminal_cleanup_retry_isolates_unreadable_candidate_fields(self):
        broken_id = "request-terminal-cleanup-unreadable-fields"
        valid_id = "request-terminal-cleanup-after-unreadable-fields"
        manager = RequestStateManager()
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class UnreadableTerminalState(dict):
            def get(self, key, default=None):
                if key == "computer_use_enabled":
                    raise RuntimeError("private terminal state detail")
                return super().get(key, default)

        # Custom mappings are rejected by the exact built-in-dict fence before
        # any caller-controlled accessor can execute.
        manager.requests[broken_id] = UnreadableTerminalState(
            manager.requests[broken_id]
        )
        callback = Mock()
        manager._on_terminal = callback
        manager._terminal_cleanup_pending.update({broken_id, valid_id})
        callback.reset_mock()

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.retry_terminal_cleanup(), 1)

        callback.assert_called_once_with(valid_id)
        self.assertIn(broken_id, manager._terminal_cleanup_pending)
        self.assertNotIn(valid_id, manager._terminal_cleanup_pending)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_CLEANUP_STATE_INVALID", output)
        self.assertIn(broken_id, output)
        self.assertIn("UnreadableTerminalState", output)
        self.assertNotIn("private terminal state detail", output)
        self.assertEqual(dict.__getitem__(manager.requests[broken_id], "status"), "failed")

    def test_terminal_reconciliation_rejects_non_string_live_identity_without_comparison(self):
        request_id = "request-terminal-reconcile-exact-identity"
        valid_id = "request-terminal-reconcile-exact-identity-independent"
        manager = RequestStateManager()
        for candidate_id in (request_id, valid_id):
            manager.create(
                candidate_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(candidate_id, "queued"))
            self.assertTrue(manager.update_status(candidate_id, "running"))
            self.assertTrue(manager.set_response(
                candidate_id,
                {"success": False, "reason": "interrupted"},
            ))

        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom identity comparison executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom identity comparison executed")

        bomb = EqualityBomb()
        snapshot_requests = manager.snapshot_requests

        def corrupt_live_identity(*, status=None):
            snapshots = snapshot_requests(status=status)
            with manager._computer_use_admission_lock:
                manager.requests[request_id]["request_id"] = bomb
            return snapshots

        callback = Mock()
        manager._on_terminal = callback
        with (
            patch.object(manager, "snapshot_requests", side_effect=corrupt_live_identity),
            self.assertLogs("agent.core.request_state", level="ERROR") as captured,
        ):
            self.assertEqual(manager.reconcile_terminal_requests(), 1)

        self.assertFalse(bomb.compared)
        callback.assert_called_once_with(valid_id)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH", output)
        self.assertIn(request_id, output)

    def test_terminal_cleanup_retry_rejects_non_string_identity_without_comparison(self):
        broken_id = "request-terminal-cleanup-exact-identity"
        valid_id = "request-terminal-cleanup-exact-identity-independent"
        callback = Mock()
        manager = RequestStateManager(on_terminal=callback)
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom identity comparison executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom identity comparison executed")

        bomb = EqualityBomb()
        with manager._computer_use_admission_lock:
            manager.requests[broken_id]["request_id"] = bomb
            manager._terminal_cleanup_pending.update({broken_id, valid_id})
        callback.reset_mock()

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.retry_terminal_cleanup(), 1)

        self.assertFalse(bomb.compared)
        callback.assert_called_once_with(valid_id)
        self.assertIn(broken_id, manager._terminal_cleanup_pending)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_CLEANUP_IDENTITY_MISMATCH", output)
        self.assertIn(broken_id, output)

    def test_terminal_cleanup_retry_rejects_custom_state_and_status_without_comparison(self):
        broken_mapping_id = "request-terminal-cleanup-custom-mapping"
        broken_status_id = "request-terminal-cleanup-custom-status"
        valid_id = "request-terminal-cleanup-type-fence-independent"
        callback = Mock()
        manager = RequestStateManager(on_terminal=callback)
        for request_id in (broken_mapping_id, broken_status_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom status comparison executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom status comparison executed")

        class CustomRequest(dict):
            def get(self, key, default=None):
                raise RuntimeError("custom mapping accessor executed")

        bomb = EqualityBomb()
        with manager._computer_use_admission_lock:
            manager.requests[broken_mapping_id] = CustomRequest(
                manager.requests[broken_mapping_id]
            )
            manager.requests[broken_status_id]["status"] = bomb
            manager._terminal_cleanup_pending.update(
                {broken_mapping_id, broken_status_id, valid_id}
            )
        callback.reset_mock()

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            self.assertEqual(manager.retry_terminal_cleanup(), 1)

        self.assertFalse(bomb.compared)
        callback.assert_called_once_with(valid_id)
        self.assertIn(broken_mapping_id, manager._terminal_cleanup_pending)
        self.assertIn(broken_status_id, manager._terminal_cleanup_pending)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_CLEANUP_STATE_INVALID", output)
        self.assertIn("REQUEST_TERMINAL_CLEANUP_STATUS_INVALID", output)
        self.assertNotIn("custom mapping accessor executed", output)
        self.assertNotIn("custom status comparison executed", output)

    def test_terminal_reconciliation_rejects_untyped_live_status_before_comparison(self):
        broken_id = "request-terminal-reconcile-untyped-live-status"
        valid_id = "request-terminal-reconcile-untyped-live-status-independent"
        callback = Mock()
        manager = RequestStateManager(on_terminal=callback)
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.set_response(
                request_id,
                {"success": False, "reason": "interrupted"},
            ))

        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom live status comparison executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom live status comparison executed")

        bomb = EqualityBomb()
        snapshot_requests = manager.snapshot_requests

        def corrupt_live_status(*, status=None):
            snapshots = snapshot_requests(status=status)
            with manager._computer_use_admission_lock:
                manager.requests[broken_id]["status"] = bomb
            return snapshots

        callback.reset_mock()
        with (
            patch.object(manager, "snapshot_requests", side_effect=corrupt_live_status),
            self.assertLogs("agent.core.request_state", level="ERROR") as captured,
        ):
            self.assertEqual(manager.reconcile_terminal_requests(), 1)

        self.assertFalse(bomb.compared)
        callback.assert_called_once_with(valid_id)
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH", output)
        self.assertNotIn("custom live status comparison executed", output)

    def test_restart_marks_queued_feedback_claim_as_interrupted_without_replay(self):
        manager = RequestStateManager()
        request_id = "request-feedback-claim-restart"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id="a" * 32,
            feedback_digest="d" * 64,
        ))

        # Re-open the same durable store to model a process restart. The
        # pre-queued claim must fail closed, not be replayed as a new Provider turn.
        restarted_manager = RequestStateManager(store=manager.store)
        self.assertEqual(restarted_manager.recover_interrupted_requests(), 1)

        recovered = restarted_manager.get(request_id)
        self.assertEqual(recovered["status"], "failed")
        self.assertEqual(
            recovered["response"]["reason"],
            "computer_use_feedback_dispatch_interrupted",
        )
        self.assertEqual(recovered["computer_use_feedback_operation_id"], "a" * 32)
        self.assertEqual(recovered["computer_use_feedback_digest"], "d" * 64)

    def test_restart_marks_running_feedback_claim_as_interrupted_without_replay(self):
        manager = RequestStateManager()
        request_id = "request-feedback-claim-running-restart"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id="b" * 32,
            feedback_digest="e" * 64,
        ))
        # Model a crash after the accepted Worker begins processing and
        # transitions the Request from queued to running.
        self.assertTrue(manager.update_status(request_id, "running"))

        restarted_manager = RequestStateManager(store=manager.store)
        self.assertEqual(restarted_manager.recover_interrupted_requests(), 1)

        recovered = restarted_manager.get(request_id)
        self.assertEqual(recovered["status"], "failed")
        self.assertEqual(
            recovered["response"]["reason"],
            "computer_use_feedback_dispatch_interrupted",
        )
        self.assertEqual(recovered["computer_use_feedback_operation_id"], "b" * 32)
        self.assertEqual(recovered["computer_use_feedback_digest"], "e" * 64)

    def test_restart_recovery_does_not_overwrite_request_transition_after_snapshot(self):
        manager = RequestStateManager()
        request_id = "request-restart-snapshot-transition"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))

        def transition_after_snapshot(candidate_id, expected_status):
            self.assertEqual(candidate_id, request_id)
            self.assertEqual(expected_status, "running")
            self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
            return False

        with patch.object(
            manager,
            "_recover_durable_computer_use_completion",
            side_effect=transition_after_snapshot,
        ):
            self.assertEqual(manager.recover_interrupted_requests(), 0)

        current = manager.get(request_id)
        self.assertEqual(current["status"], "awaiting_computer_use")
        self.assertIsNone(current["response"])

    def test_response_completed_rejection_code_identifies_missing_result(self):
        response = {
            "success": True,
            "status": "response_completed",
            "response": {
                "success": True,
                "result": None,
                "actions": [],
                "interaction_kind": "chat",
            },
        }

        self.assertEqual(
            RequestStateManager._response_completed_rejection_code(response),
            "result_not_string",
        )

    def test_response_completed_accepts_valid_response_only_envelope(self):
        response = {
            "success": True,
            "status": "response_completed",
            "response": {
                "success": True,
                "result": "A final answer",
                "actions": [],
                "interaction_kind": "chat",
            },
        }

        self.assertIsNone(
            RequestStateManager._response_completed_rejection_code(response)
        )

    def test_malformed_dict_response_fails_closed(self):
        manager = RequestStateManager()
        request_id = "request-state-malformed-dict"
        self._create_running_request(manager, request_id)

        self.assertTrue(
            manager.set_response(
                request_id,
                {"message": "unexpected payload"},
            )
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Invalid execution response",
        )

    def test_non_dict_response_fails_closed(self):
        manager = RequestStateManager()
        request_id = "request-state-non-dict"
        self._create_running_request(manager, request_id)

        self.assertTrue(
            manager.set_response(
                request_id,
                ["unexpected"],
            )
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(
            state["response"]["reason"],
            "Invalid execution response",
        )

    def test_explicit_success_false_remains_failed(self):
        manager = RequestStateManager()
        request_id = "request-state-explicit-failure"
        self._create_running_request(manager, request_id)

        response = {
            "success": False,
            "reason": "provider failed",
        }

        self.assertTrue(
            manager.set_response(request_id, response)
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"], response)

    def test_plan_review_required_is_a_terminal_successful_admission(self):
        manager = RequestStateManager()
        request_id = "request-plan-review-required"
        self._create_running_request(manager, request_id)

        response = {
            "success": True,
            "status": "planning_review_required",
            "project": {"id": "project-review"},
        }
        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "planning_review_required")
        self.assertEqual(state["response"], response)
        self.assertIn("planning_review_required", manager.TERMINAL_STATUSES)

    def test_explicit_cancelled_status_is_terminal(self):
        manager = RequestStateManager()
        request_id = "request-state-cancelled-response"
        self._create_running_request(manager, request_id)

        response = {
            "success": False,
            "status": "cancelled",
            "reason": "provider cancellation",
        }

        self.assertTrue(
            manager.set_response(request_id, response)
        )

        state = manager.get(request_id)
        self.assertEqual(state["status"], "cancelled")
        self.assertEqual(state["response"], response)

    def test_completed_status_requires_success_true(self):
        manager = RequestStateManager()
        request_id = "request-state-completed-status-mismatch"
        self._create_running_request(manager, request_id)

        response = {
            "success": False,
            "status": "completed",
            "reason": "inconsistent response",
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["reason"], "Invalid execution response")
        self.assertEqual(state["response"]["response"], response)

    def test_failed_status_requires_success_false(self):
        manager = RequestStateManager()
        request_id = "request-state-failed-status-mismatch"
        self._create_running_request(manager, request_id)

        response = {
            "success": True,
            "status": "failed",
            "reason": "inconsistent response",
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["reason"], "Invalid execution response")
        self.assertEqual(state["response"]["response"], response)

    def test_cancelled_status_requires_success_false(self):
        manager = RequestStateManager()
        request_id = "request-state-cancelled-status-mismatch"
        self._create_running_request(manager, request_id)

        response = {
            "success": True,
            "status": "cancelled",
            "reason": "inconsistent response",
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["reason"], "Invalid execution response")
        self.assertEqual(state["response"]["response"], response)

    def test_no_provider_available_maps_to_failed(self):
        manager = RequestStateManager()
        request_id = "request-state-no-provider"
        self._create_running_request(manager, request_id)

        response = {
            "status": "no_provider_available",
            "route": {"provider": None},
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"], response)

    def test_unknown_explicit_status_fails_closed(self):
        manager = RequestStateManager()
        request_id = "request-state-unknown-status"
        self._create_running_request(manager, request_id)

        response = {
            "success": True,
            "status": "running",
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["response"]["reason"], "Invalid execution response")
        self.assertEqual(state["response"]["response"], response)

    def test_request_store_cleans_temporary_file_when_replace_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            state = {"request_id": "store-cleanup", "status": "created"}

            with (
                patch(
                    "agent.storage.request_store.os.replace",
                    side_effect=OSError("replace failed"),
                ),
                self.assertRaises(OSError),
            ):
                store.save("store-cleanup", state)

            self.assertEqual(list(Path(directory).glob("*.tmp")), [])

    def test_request_store_fsyncs_directory_after_replace(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            state = {"request_id": "store-durability", "status": "created"}

            with patch(
                "agent.storage.request_store.os.fsync",
                wraps=__import__("os").fsync,
            ) as fsync:
                store.save("store-durability", state)

            self.assertGreaterEqual(fsync.call_count, 2)
            self.assertEqual(store.load("store-durability"), state)

    def test_update_status_does_not_mutate_memory_when_persistence_fails(self):
        manager = RequestStateManager()
        request_id = "request-state-persistence-failure-status"
        manager.create(request_id, "auto", "test prompt")
        original = manager.get(request_id).copy()

        with (
            patch.object(
                manager.store,
                "save",
                side_effect=OSError("persistence failed"),
            ),
            self.assertRaises(OSError),
        ):
            manager.update_status(request_id, "queued")

        self.assertEqual(manager.get(request_id), original)

    def test_set_response_does_not_mutate_memory_when_persistence_fails(self):
        manager = RequestStateManager()
        request_id = "request-state-persistence-failure-response"
        self._create_running_request(manager, request_id)
        original = manager.get(request_id).copy()
        response = {"success": True, "status": "completed"}

        with (
            patch.object(
                manager.store,
                "save",
                side_effect=OSError("persistence failed"),
            ),
            self.assertRaises(OSError),
        ):
            manager.set_response(request_id, response)

        self.assertEqual(manager.get(request_id), original)

    def test_cancel_does_not_mutate_memory_when_persistence_fails(self):
        manager = RequestStateManager()
        request_id = "request-state-persistence-failure-cancel"
        self._create_running_request(manager, request_id)
        original = manager.get(request_id).copy()

        with (
            patch.object(
                manager.store,
                "save",
                side_effect=OSError("persistence failed"),
            ),
            self.assertRaises(OSError),
        ):
            manager.cancel(request_id)

        self.assertEqual(manager.get(request_id), original)

    def test_get_returns_isolated_state_copy(self):
        manager = RequestStateManager()
        request_id = "request-state-get-isolation"
        manager.create(request_id, "auto", "test prompt")
        manager.set_response(
            request_id,
            {"success": False, "reason": "provider failed"},
        )

        state = manager.get(request_id)
        state["status"] = "completed"
        state["response"]["reason"] = "mutated externally"

        stored = manager.get(request_id)
        self.assertEqual(stored["status"], "failed")
        self.assertEqual(stored["response"]["reason"], "provider failed")

    def test_snapshot_requests_returns_lock_consistent_isolated_filtered_copies(self):
        manager = RequestStateManager()
        pending_id = "request-state-snapshot-pending"
        completed_id = "request-state-snapshot-completed"
        manager.create(pending_id, "auto", "pending")
        manager.create(completed_id, "auto", "completed")
        self.assertTrue(manager.update_status(pending_id, "queued"))
        self.assertTrue(manager.update_status(completed_id, "queued"))
        self.assertTrue(manager.update_status(completed_id, "running"))
        self.assertTrue(manager.set_response(
            completed_id,
            {"success": False, "reason": "finished"},
        ))

        snapshot = manager.snapshot_requests(status="queued")
        self.assertEqual([item["request_id"] for item in snapshot], [pending_id])
        snapshot[0]["status"] = "completed"
        snapshot[0]["prompt"] = "externally mutated"

        stored = manager.get(pending_id)
        self.assertEqual(stored["status"], "queued")
        self.assertEqual(stored["prompt"], "pending")
        self.assertEqual(
            {item["request_id"] for item in manager.snapshot_requests()},
            {pending_id, completed_id},
        )

    def test_snapshot_requests_isolates_unreadable_status_filter_fields(self):
        manager = RequestStateManager()
        broken_id = "request-state-snapshot-filter-unreadable"
        valid_id = "request-state-snapshot-filter-valid"

        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))

        class UnreadableFilterState(dict):
            def get(self, key, default=None):
                if key == "status":
                    raise RuntimeError("private filter state")
                return super().get(key, default)

        with manager._computer_use_admission_lock:
            manager.requests[broken_id] = UnreadableFilterState(
                manager.requests[broken_id]
            )

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            snapshots = manager.snapshot_requests(status="awaiting_computer_use")

        self.assertEqual([item["request_id"] for item in snapshots], [valid_id])
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_INVALID_STATE", output)
        self.assertNotIn("REQUEST_SNAPSHOT_FILTER_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertNotIn("private filter state", output)
        self.assertEqual(
            dict.__getitem__(manager.requests[broken_id], "status"),
            "awaiting_computer_use",
        )
        self.assertIsNotNone(manager.get(valid_id))

    def test_snapshot_requests_rejects_non_string_status_before_comparison(self):
        manager = RequestStateManager()
        broken_id = "request-state-snapshot-status-equality"
        valid_id = "request-state-snapshot-status-valid"
        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))

        class EqualityBomb:
            def __eq__(self, other):
                raise AssertionError("untrusted Request status equality was invoked")

        manager.requests[broken_id]["status"] = EqualityBomb()
        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            snapshots = manager.snapshot_requests(status="awaiting_computer_use")

        self.assertEqual([item["request_id"] for item in snapshots], [valid_id])
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_FILTER_INVALID", output)
        self.assertIn(broken_id, output)
        self.assertNotIn("untrusted Request status equality", output)

    def test_snapshot_requests_skips_one_unreadable_state_and_keeps_other_candidates(self):
        manager = RequestStateManager()
        broken_id = "request-state-snapshot-unreadable"
        valid_id = "request-state-snapshot-valid"

        for request_id in (broken_id, valid_id):
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))

        class UncopyableValue:
            def __deepcopy__(self, memo):
                raise RuntimeError("private snapshot payload")

        manager.requests[broken_id]["unavailable_payload"] = UncopyableValue()

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            snapshots = manager.snapshot_requests(status="awaiting_computer_use")

        self.assertEqual([item["request_id"] for item in snapshots], [valid_id])
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_COPY_FAILED", output)
        self.assertIn(broken_id, output)
        self.assertIn("RuntimeError", output)
        self.assertNotIn("private snapshot payload", output)
        self.assertIsNotNone(manager.get(valid_id))
        # get() deliberately deep-copies state; inspect the manager-owned
        # mapping directly because this fixture contains an uncopyable value.
        self.assertIn(broken_id, manager.requests)
        self.assertIs(type(manager.requests[broken_id]), dict)

    def test_feedback_dispatch_admission_holds_cancellation_lock_until_task_registration(self):
        manager = RequestStateManager()
        request_id = "request-feedback-dispatch-admission"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        operation_id = "a" * 32
        feedback_digest = "d" * 64
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))

        admission_entered = threading.Event()
        release_admission = threading.Event()
        cancellation_started = threading.Event()
        cancellation_finished = threading.Event()
        admission_result = []
        cancellation_result = []

        def register_task(state):
            admission_result.append((
                state["status"],
                state["computer_use_feedback_operation_id"],
            ))
            admission_entered.set()
            if not release_admission.wait(timeout=2):
                raise TimeoutError("test admission release timed out")
            return "task-registered"

        def run_admission():
            admission_result.append(manager.run_computer_use_feedback_dispatch_admission(
                request_id,
                operation_id=operation_id,
                feedback_digest=feedback_digest,
                admission=register_task,
            ))

        def cancel_request():
            cancellation_started.set()
            cancellation_result.append(manager.cancel(request_id))
            cancellation_finished.set()

        admission_thread = threading.Thread(target=run_admission)
        admission_thread.start()
        self.assertTrue(admission_entered.wait(timeout=2))

        cancellation_thread = threading.Thread(target=cancel_request)
        cancellation_thread.start()
        self.assertTrue(cancellation_started.wait(timeout=2))
        self.assertFalse(cancellation_finished.wait(timeout=0.05))

        release_admission.set()
        admission_thread.join(timeout=2)
        cancellation_thread.join(timeout=2)

        self.assertFalse(admission_thread.is_alive())
        self.assertFalse(cancellation_thread.is_alive())
        self.assertEqual(admission_result, [("queued", operation_id), "task-registered"])
        self.assertEqual(cancellation_result, [True])
        self.assertEqual(manager.get(request_id)["status"], "cancelled")

    def test_feedback_dispatch_admission_rejects_mismatched_digest_without_callback(self):
        manager = RequestStateManager()
        request_id = "request-feedback-dispatch-mismatch"
        manager.create(
            request_id,
            "provider-a",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="conversation-a",
            computer_use_provider_id="provider-a",
            computer_use_model_id="model-a",
            computer_use_provider_fingerprint="f" * 64,
        )
        self.assertTrue(manager.update_status(request_id, "queued"))
        self.assertTrue(manager.update_status(request_id, "running"))
        self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
        operation_id = "a" * 32
        self.assertTrue(manager.prepare_computer_use_feedback(
            request_id,
            operation_id=operation_id,
            feedback_digest="d" * 64,
        ))
        admission = Mock(return_value="unexpected")

        result = manager.run_computer_use_feedback_dispatch_admission(
            request_id,
            operation_id=operation_id,
            feedback_digest="e" * 64,
            admission=admission,
        )

        self.assertIsNone(result)
        admission.assert_not_called()
        self.assertEqual(manager.get(request_id)["status"], "queued")

    def test_feedback_claim_and_dispatch_require_builtin_lifecycle_state(self):
        class StringSubclass(str):
            def __eq__(self, other):
                raise AssertionError("untrusted lifecycle comparison executed")

            __hash__ = str.__hash__

        class DictSubclass(dict):
            def get(self, key, default=None):
                raise AssertionError("untrusted Request mapping accessed")

        request_sequence = 0
        operation_id = "a" * 32
        feedback_digest = "d" * 64

        def create_scoped_request():
            nonlocal request_sequence
            request_id = f"request-feedback-lifecycle-types-{request_sequence}"
            request_sequence += 1
            manager = RequestStateManager()
            manager.create(
                request_id,
                "provider-a",
                "Open Calculator",
                computer_use_enabled=True,
                conversation_id="conversation-a",
                computer_use_provider_id="provider-a",
                computer_use_model_id="model-a",
                computer_use_provider_fingerprint="f" * 64,
            )
            self.assertTrue(manager.update_status(request_id, "queued"))
            self.assertTrue(manager.update_status(request_id, "running"))
            self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
            self.assertTrue(manager.bind_computer_use_operation(
                request_id,
                operation_id,
                provider_id="provider-a",
                model_id="model-a",
            ))
            return manager, request_id

        for field in ("status",):
            with self.subTest(boundary="claim", field=field):
                manager, scoped_request_id = create_scoped_request()
                manager.requests[scoped_request_id][field] = StringSubclass("awaiting_computer_use")
                with patch.object(manager.store, "save", wraps=manager.store.save) as save:
                    self.assertFalse(manager.release_operation_scope_and_prepare_computer_use_feedback(
                        scoped_request_id,
                        operation_id=operation_id,
                        feedback_digest=feedback_digest,
                    ))
                    save.assert_not_called()

        manager, scoped_request_id = create_scoped_request()
        manager.requests[scoped_request_id] = DictSubclass(manager.requests[scoped_request_id])
        self.assertFalse(manager.release_operation_scope_and_prepare_computer_use_feedback(
            scoped_request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))

        manager, scoped_request_id = create_scoped_request()
        manager.requests[scoped_request_id]["computer_use_execution_admitted"] = True
        self.assertFalse(manager.release_operation_scope_and_prepare_computer_use_feedback(
            scoped_request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))

        manager, scoped_request_id = create_scoped_request()
        self.assertTrue(manager.release_operation_scope_and_prepare_computer_use_feedback(
            scoped_request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
        ))
        admission = Mock(return_value="task-registered")
        for field, value in (
            ("status", StringSubclass("queued")),
            ("computer_use_feedback_state", StringSubclass("queued")),
            ("computer_use_execution_admitted", True),
        ):
            with self.subTest(boundary="worker-admission", field=field):
                manager.requests[scoped_request_id][field] = value
                self.assertIsNone(manager.run_computer_use_feedback_dispatch_admission(
                    scoped_request_id,
                    operation_id=operation_id,
                    feedback_digest=feedback_digest,
                    admission=admission,
                ))
                admission.assert_not_called()
                manager.requests[scoped_request_id][field] = (
                    False if field == "computer_use_execution_admitted"
                    else "queued"
                )

        manager.requests[scoped_request_id] = DictSubclass(manager.requests[scoped_request_id])
        self.assertIsNone(manager.run_computer_use_feedback_dispatch_admission(
            scoped_request_id,
            operation_id=operation_id,
            feedback_digest=feedback_digest,
            admission=admission,
        ))
        admission.assert_not_called()

    def test_feedback_claim_transition_rejects_untrusted_identity_values_without_comparison(self):
        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom equality executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom inequality executed")

        operation_id = "a" * 32
        fields = (
            "request_id",
            "computer_use_operation_id",
            "computer_use_feedback_operation_id",
        )
        for field in fields:
            with self.subTest(field=field):
                request_id = f"request-feedback-claim-exact-identity-{field}"
                manager = RequestStateManager()
                manager.create(
                    request_id,
                    "provider-a",
                    "Open Calculator",
                    computer_use_enabled=True,
                    conversation_id="conversation-a",
                    computer_use_provider_id="provider-a",
                    computer_use_model_id="model-a",
                    computer_use_provider_fingerprint="f" * 64,
                )
                self.assertTrue(manager.update_status(request_id, "queued"))
                self.assertTrue(manager.update_status(request_id, "running"))
                self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
                self.assertTrue(manager.bind_computer_use_operation(
                    request_id,
                    operation_id,
                    provider_id="provider-a",
                    model_id="model-a",
                ))
                bomb = EqualityBomb()
                with manager._computer_use_admission_lock:
                    manager.requests[request_id][field] = bomb

                self.assertFalse(manager.release_operation_scope_and_prepare_computer_use_feedback(
                    request_id,
                    operation_id=operation_id,
                    feedback_digest="d" * 64,
                ))
                self.assertFalse(bomb.compared)

    def test_feedback_dispatch_admission_rejects_untrusted_claim_values_without_comparison(self):
        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom equality executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom inequality executed")

        operation_id = "b" * 32
        feedback_digest = "e" * 64
        fields = (
            "request_id",
            "computer_use_feedback_operation_id",
            "computer_use_feedback_digest",
        )
        for field in fields:
            with self.subTest(field=field):
                request_id = f"request-feedback-dispatch-exact-identity-{field}"
                manager = RequestStateManager()
                manager.create(
                    request_id,
                    "provider-a",
                    "Open Calculator",
                    computer_use_enabled=True,
                    conversation_id="conversation-a",
                    computer_use_provider_id="provider-a",
                    computer_use_model_id="model-a",
                    computer_use_provider_fingerprint="f" * 64,
                )
                self.assertTrue(manager.update_status(request_id, "queued"))
                self.assertTrue(manager.update_status(request_id, "running"))
                self.assertTrue(manager.update_status(request_id, "awaiting_computer_use"))
                self.assertTrue(manager.prepare_computer_use_feedback(
                    request_id,
                    operation_id=operation_id,
                    feedback_digest=feedback_digest,
                ))
                bomb = EqualityBomb()
                with manager._computer_use_admission_lock:
                    manager.requests[request_id][field] = bomb
                admission = Mock(return_value="task-registered")

                result = manager.run_computer_use_feedback_dispatch_admission(
                    request_id,
                    operation_id=operation_id,
                    feedback_digest=feedback_digest,
                    admission=admission,
                )

                self.assertIsNone(result)
                self.assertFalse(bomb.compared)
                admission.assert_not_called()

    def test_list_requests_returns_isolated_state_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            request_id = "request-state-list-isolation"
            manager.create(request_id, "auto", "test prompt")
            manager.set_response(
                request_id,
                {"success": False, "reason": "provider failed"},
            )

            requests = manager.list_requests()
            self.assertEqual(len(requests), 1)
            requests[0]["status"] = "completed"
            requests[0]["response"]["reason"] = "mutated externally"

            stored = manager.get(request_id)
            self.assertEqual(stored["status"], "failed")
            self.assertEqual(
                stored["response"]["reason"],
                "provider failed",
            )


    def test_response_completed_chat_text_is_accepted_without_actions(self):
        manager = RequestStateManager()
        request_id = "request-state-chat-response-completed"
        self._create_running_request(manager, request_id)
        response = {
            "success": True,
            "status": "response_completed",
            "provider": "chatgpt",
            "response": {
                "success": True,
                "provider": "chatgpt",
                "request_id": request_id,
                "result": "سلام، پاسخ در یک جمله.",
                "actions": [],
                "interaction_kind": "chat",
            },
        }

        self.assertTrue(manager.set_response(request_id, response))
        state = manager.get(request_id)
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["response"], response)
        self.assertEqual(state["response"]["response"]["actions"], [])

    def test_response_completed_question_text_is_accepted_without_actions(self):
        manager = RequestStateManager()
        request_id = "request-state-question-response-completed"
        self._create_running_request(manager, request_id)
        response = {
            "success": True,
            "status": "response_completed",
            "response": {
                "success": True,
                "result": "The answer is 42.",
                "actions": [],
                "interaction_kind": "question",
            },
        }

        self.assertTrue(manager.set_response(request_id, response))
        self.assertEqual(manager.get(request_id)["status"], "completed")

    def test_response_completed_rejects_malformed_or_action_bearing_payload(self):
        invalid_payloads = [
            {
                "success": True,
                "status": "response_completed",
                "response": {
                    "success": True,
                    "result": "Looks fine but has no action contract",
                    "actions": [{"name": "write_file"}],
                    "interaction_kind": "chat",
                },
            },
            {
                "success": True,
                "status": "response_completed",
                "response": {
                    "success": True,
                    "result": " ",
                    "actions": [],
                    "interaction_kind": "chat",
                },
            },
            {
                "success": False,
                "status": "response_completed",
                "response": {
                    "success": True,
                    "result": "Not accepted",
                    "actions": [],
                    "interaction_kind": "question",
                },
            },
        ]
        for index, response in enumerate(invalid_payloads):
            with self.subTest(index=index):
                manager = RequestStateManager()
                request_id = f"request-state-invalid-response-completed-{index}"
                self._create_running_request(manager, request_id)

                self.assertTrue(manager.set_response(request_id, response))
                state = manager.get(request_id)
                self.assertEqual(state["status"], "failed")
                self.assertEqual(
                    state["response"]["reason"],
                    "Invalid execution response",
                )

    def test_snapshot_requests_rejects_invalid_keys_identity_drift_and_non_builtin_state(self):
        manager = RequestStateManager()
        valid_id = "snapshot-valid-request"
        mismatch_key = "snapshot-mismatched-key"
        unreadable_id = "snapshot-unreadable-identity"
        for request_id in (valid_id, mismatch_key, unreadable_id):
            manager.create(request_id, "provider-a", "Continue work")

        manager.requests[mismatch_key]["request_id"] = "different-request-id"

        class UnreadableIdentity(dict):
            def get(self, key, default=None):
                if key == "request_id":
                    raise RuntimeError("private identity accessor detail")
                return super().get(key, default)

        manager.requests[unreadable_id] = UnreadableIdentity(
            manager.requests[unreadable_id]
        )
        manager.requests[object()] = {"request_id": "invalid-key-request"}

        with self.assertLogs("agent.core.request_state", level="ERROR") as captured:
            snapshots = manager.snapshot_requests()

        self.assertEqual([item["request_id"] for item in snapshots], [valid_id])
        output = "\\n".join(captured.output)
        self.assertIn("REQUEST_SNAPSHOT_IDENTITY_MISMATCH", output)
        self.assertIn("REQUEST_SNAPSHOT_INVALID_STATE", output)
        self.assertNotIn("REQUEST_SNAPSHOT_IDENTITY_READ_FAILED", output)
        self.assertIn("REQUEST_SNAPSHOT_INVALID_KEY", output)
        self.assertNotIn("private identity accessor detail", output)

    def test_snapshot_requests_rejects_non_string_identity_without_comparison(self):
        manager = RequestStateManager()
        valid_id = "snapshot-valid-built-in-identity"
        hostile_id = "snapshot-hostile-identity"
        manager.create(valid_id, "provider-a", "Continue work")
        manager.create(hostile_id, "provider-a", "Continue work")

        class EqualityBomb:
            def __eq__(self, other):
                raise RuntimeError("identity comparison must never execute")

        manager.requests[hostile_id]["request_id"] = EqualityBomb()

        snapshots = manager.snapshot_requests()

        self.assertEqual([item["request_id"] for item in snapshots], [valid_id])

if __name__ == "__main__":
    unittest.main()
