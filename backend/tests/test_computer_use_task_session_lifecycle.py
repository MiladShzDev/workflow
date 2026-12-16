import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from agent.computer_use.session_domain import (
    SessionConflict,
    SessionStatus,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_lifecycle import (
    _has_durable_terminal_operation_event,
    assert_request_session_binding,
    reconcile_terminal_operation_session,
    reconcile_terminal_request_session,
)
from agent.computer_use.session_store import ComputerUseSessionStore


class ComputerUseTaskSessionLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = ComputerUseSessionStore(self.root)
        self.request_id = "request-terminal-lifecycle"
        now = utc_now()
        snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id=self.request_id,
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            policy_fingerprint="b" * 64,
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
            workspace_id=None,
        )
        self.session = self.store.create(snapshot, idempotency_key="create-task-session")

    def tearDown(self):
        self.temp.cleanup()

    def _request_state(self, status):
        return {
            "request_id": self.request_id,
            "conversation_id": "c" * 32,
            "status": status,
            "computer_use_enabled": True,
            "provider": "provider-local",
            "computer_use_provider_id": "provider-local",
            "computer_use_model_id": "model-local",
            "computer_use_provider_fingerprint": "a" * 64,
        }

    def _make_executing(self):
        session = self.store.record_event(
            self.session["session_id"], expected_revision=1,
            event_type="SessionActivated", payload={},
            idempotency_key="activate",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="IterationStarted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-start",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="OperationProposed", payload={"operation_id": "2" * 32},
            idempotency_key="operation-proposed",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="IterationCompleted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-completed",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="ApprovalDecided",
            payload={"operation_id": "2" * 32, "decision": "approved"},
            idempotency_key="approval",
        )["session"]
        return self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="OperationExecuting", payload={"operation_id": "2" * 32},
            idempotency_key="operation-executing",
        )["session"]

    def test_startup_reconciliation_retries_existing_terminal_request_callback(self):
        from unittest.mock import Mock

        from agent.core.request_state import RequestStateManager
        from agent.storage.request_store import RequestStore

        request_store = RequestStore(self.root / "requests")
        original = RequestStateManager(store=request_store)
        original.create(
            self.request_id,
            "provider-local",
            "task",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        self.assertTrue(original.update_status(self.request_id, "queued"))
        self.assertTrue(original.update_status(self.request_id, "running"))
        self.assertTrue(original.update_status(self.request_id, "failed"))

        callback = Mock()
        restarted = RequestStateManager(
            store=RequestStore(self.root / "requests"),
            on_terminal=callback,
        )
        self.assertEqual(restarted.reconcile_terminal_requests(), 1)
        callback.assert_called_once_with(self.request_id)

    def test_cancelled_request_cancels_idle_session_idempotently(self):
        result = reconcile_terminal_request_session(
            self.store, self._request_state("cancelled"),
        )
        self.assertEqual(result["status"], SessionStatus.CANCELLED.value)
        self.assertEqual(result["cancellation_state"], "cancelled")
        self.assertEqual(
            [event["event_type"] for event in self.store.list_events(result["session_id"])],
            ["SessionCreated", "SessionCancellationRequested", "SessionCancelled"],
        )
        repeated = reconcile_terminal_request_session(
            self.store, self._request_state("cancelled"),
        )
        self.assertEqual(repeated, result)
        self.assertEqual(len(self.store.list_events(result["session_id"])), 3)

    def test_rejected_operation_approval_keeps_task_session_active(self):
        session = self.store.record_event(
            self.session["session_id"], expected_revision=1,
            event_type="SessionActivated", payload={},
            idempotency_key="activate",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="IterationStarted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-start",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="OperationProposed", payload={"operation_id": "2" * 32},
            idempotency_key="operation-proposed",
        )["session"]
        session = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="IterationCompleted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-completed",
        )["session"]
        rejected = self.store.record_event(
            self.session["session_id"], expected_revision=session["revision"],
            event_type="ApprovalDecided",
            payload={"operation_id": "2" * 32, "decision": "rejected"},
            idempotency_key="approval-rejected",
        )["session"]

        self.assertEqual(rejected["status"], SessionStatus.ACTIVE.value)
        self.assertIsNone(rejected["active_operation_id"])
        self.assertNotIn("SessionRejected", [
            event["event_type"] for event in self.store.list_events(rejected["session_id"])
        ])

    def test_rejected_request_uses_distinct_terminal_session_event_idempotently(self):
        state = self._request_state("rejected")
        result = reconcile_terminal_request_session(self.store, state)

        self.assertEqual(result["status"], SessionStatus.REJECTED.value)
        self.assertIsNone(result["active_operation_id"])
        events = self.store.list_events(result["session_id"])
        self.assertEqual(events[-1]["event_type"], "SessionRejected")
        self.assertEqual(events[-1]["payload"]["reason"], "parent_request_rejected")

        repeated = reconcile_terminal_request_session(self.store, state)
        self.assertEqual(repeated, result)
        self.assertEqual(len(self.store.list_events(result["session_id"])), 2)

    def test_rejected_request_waits_for_unknown_operation_reconciliation(self):
        executing = self._make_executing()
        state = self._request_state("rejected")
        fenced = reconcile_terminal_request_session(self.store, state)

        self.assertEqual(fenced["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertEqual(fenced["active_operation_id"], executing["active_operation_id"])
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                fenced["session_id"],
                expected_revision=fenced["revision"],
                event_type="SessionRejected",
                payload={"reason": "premature"},
                idempotency_key="premature-session-rejection",
            )

        from agent.computer_use.operation_feedback import _verification_digest

        operation_id = executing["active_operation_id"]
        operation_digest = "d" * 64
        verification = {
            "verifier_id": "macos.operation_state.v1",
            "evidence_ref": "3" * 32,
            "verified_success_conditions": ["application_running"],
            "verified_at": utc_now().isoformat(),
        }
        verification["verification_digest"] = _verification_digest(
            operation_id=operation_id,
            operation_digest=operation_digest,
            verification=verification,
        )
        operation = {
            "operation_id": operation_id,
            "operation_digest": operation_digest,
            "request_id": self.request_id,
            "conversation_id": "c" * 32,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "status": "succeeded",
            "envelope": {"intent": {"success_conditions": ["application_running"]}},
            "action_ledger": [{
                "action_id": "4" * 32,
                "status": "succeeded",
                "evidence_id": "5" * 32,
                "outcome_verified": True,
            }],
            "terminal_verification": verification,
        }
        terminal = reconcile_terminal_operation_session(self.store, state, operation)
        self.assertEqual(terminal["status"], SessionStatus.REJECTED.value)
        self.assertIsNone(terminal["active_operation_id"])
        events = self.store.list_events(terminal["session_id"])
        self.assertEqual(events[-1]["event_type"], "SessionRejected")
        self.assertEqual(events[-2]["event_type"], "Reconciled")
        self.assertNotIn("feedback", events[-2]["payload"])

    def test_request_session_binding_rejects_custom_mapping_snapshots(self):
        class UntrustedDict(dict):
            def get(self, key, default=None):
                raise AssertionError("custom binding accessor executed")

        with self.assertRaises(SessionConflict):
            assert_request_session_binding(
                UntrustedDict(self._request_state("failed")),
                self.session,
            )
        with self.assertRaises(SessionConflict):
            assert_request_session_binding(
                self._request_state("failed"),
                UntrustedDict(self.session),
            )

    def test_terminal_request_reconciliation_rejects_custom_source_snapshots(self):
        from unittest.mock import patch

        class UntrustedDict(dict):
            def get(self, key, default=None):
                raise AssertionError("custom reconciliation accessor executed")

        with self.assertRaises(ValueError):
            reconcile_terminal_request_session(
                self.store,
                UntrustedDict(self._request_state("failed")),
            )

        with patch.object(
            self.store,
            "find_by_request",
            return_value=UntrustedDict(self.session),
        ), self.assertRaises(ValueError):
            reconcile_terminal_request_session(
                self.store,
                self._request_state("failed"),
            )

    def test_operation_reconciliation_rejects_custom_request_and_operation_snapshots(self):
        class UntrustedDict(dict):
            def get(self, key, default=None):
                raise AssertionError("custom snapshot accessor executed")

        executing = self._make_executing()
        state = self._request_state("awaiting_computer_use")
        operation = {
            "operation_id": executing["active_operation_id"],
            "request_id": self.request_id,
            "conversation_id": "c" * 32,
            "provider_id": "provider-local",
            "model_id": "model-local",
            "status": "succeeded",
            "terminal_verification": {"verified": True},
        }

        with self.assertRaises(ValueError):
            reconcile_terminal_operation_session(
                self.store,
                UntrustedDict(state),
                operation,
            )
        with self.assertRaises(ValueError):
            reconcile_terminal_operation_session(
                self.store,
                state,
                UntrustedDict(operation),
            )

        unchanged = self.store.get(self.session["session_id"])
        self.assertEqual(unchanged["status"], SessionStatus.EXECUTING.value)
        self.assertEqual(unchanged["active_operation_id"], executing["active_operation_id"])

    def test_terminal_operation_reconciliation_ledger_rejects_untrusted_entries(self):
        class EqualityBomb:
            def __eq__(self, _other):
                raise AssertionError("untrusted event identity comparison executed")

        malformed_ledgers = (
            [{"event_type": "OperationVerified", "payload": {
                "operation_id": "2" * 32,
            }}, {"event_type": "Reconciled", "payload": {
                "operation_id": EqualityBomb(),
            }}],
            [{"event_type": "Reconciled", "payload": {}}],
            [object()],
        )
        for ledger in malformed_ledgers:
            with (
                self.subTest(ledger_type=type(ledger).__name__),
                self.assertRaises(SessionConflict),
            ):
                _has_durable_terminal_operation_event(ledger, "2" * 32, "succeeded")

    def test_terminal_operation_reconciliation_rejects_mismatched_durable_outcome(self):
        operation_id = "2" * 32
        self.assertTrue(_has_durable_terminal_operation_event(
            [{"event_type": "Reconciled", "payload": {
                "operation_id": operation_id,
                "operation_status": "succeeded",
            }}],
            operation_id,
            "succeeded",
        ))
        with self.assertRaises(SessionConflict):
            _has_durable_terminal_operation_event(
                [{"event_type": "Reconciled", "payload": {
                    "operation_id": operation_id,
                    "operation_status": "failed",
                }}],
                operation_id,
                "succeeded",
            )

    def test_terminal_operation_reconciliation_rejects_forged_terminal_attestations(self):
        for status, verification_field in (
            ("succeeded", "terminal_verification"),
            ("failed", "terminal_failure_verification"),
        ):
            with self.subTest(status=status):
                operation = {
                    "operation_id": "2" * 32,
                    "operation_digest": "d" * 64,
                    "request_id": self.request_id,
                    "conversation_id": "c" * 32,
                    "provider_id": "provider-local",
                    "model_id": "model-local",
                    "status": status,
                    "envelope": {
                        "intent": {"success_conditions": ["application_running"]},
                    },
                    "action_ledger": [{
                        "action_id": "3" * 32,
                        "status": "succeeded",
                        "outcome_verified": True,
                        "evidence_id": "4" * 32,
                    }],
                    verification_field: {},
                }
                with self.assertRaises(SessionConflict):
                    reconcile_terminal_operation_session(
                        self.store, self._request_state("running"), operation,
                    )
                unchanged = self.store.get(self.session["session_id"])
                self.assertEqual(unchanged["revision"], self.session["revision"])
                self.assertEqual(unchanged["status"], SessionStatus.CREATED.value)

    def test_completed_request_without_completion_evidence_fails_session_closed(self):
        result = reconcile_terminal_request_session(
            self.store, self._request_state("completed"),
        )
        self.assertEqual(result["status"], SessionStatus.FAILED.value)
        event = self.store.list_events(result["session_id"])[-1]
        self.assertEqual(event["payload"]["reason"], "request_completed_without_session_completion_evidence")

    def test_terminal_request_reconciliation_rejects_provider_fingerprint_mismatch(self):
        state = self._request_state("cancelled")
        state["computer_use_provider_fingerprint"] = "c" * 64

        with self.assertRaises(SessionConflict):
            reconcile_terminal_request_session(self.store, state)

        unchanged = self.store.get(self.session["session_id"])
        self.assertEqual(unchanged["revision"], self.session["revision"])
        self.assertEqual(unchanged["status"], SessionStatus.CREATED.value)

    def test_terminal_request_reconciliation_rejects_provider_identity_mismatch(self):
        state = self._request_state("failed")
        state["computer_use_provider_id"] = "different-provider"

        with self.assertRaises(SessionConflict):
            reconcile_terminal_request_session(self.store, state)

        unchanged = self.store.get(self.session["session_id"])
        self.assertEqual(unchanged["revision"], self.session["revision"])
        self.assertEqual(unchanged["status"], SessionStatus.CREATED.value)

    def test_cancel_during_execution_requires_reconciliation_and_never_cancels_operation(self):
        executing = self._make_executing()
        result = reconcile_terminal_request_session(
            self.store, self._request_state("cancelled"),
        )
        self.assertEqual(result["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertEqual(result["cancellation_state"], "cancel_requested")
        self.assertEqual(result["active_operation_id"], executing["active_operation_id"])
        self.assertEqual(
            [event["event_type"] for event in self.store.list_events(result["session_id"])][-2:],
            ["SessionCancellationRequested", "ReconciliationRequired"],
        )

    def test_deadline_expiry_keeps_executing_operation_in_reconciliation(self):
        from datetime import datetime
        from unittest.mock import patch

        self._make_executing()
        future = datetime.fromisoformat(self.session["deadline_at"]) + timedelta(seconds=1)
        with patch("agent.computer_use.session_store.utc_now", return_value=future):
            self.store.expire_due_sessions()

        recovered = self.store.get(self.session["session_id"])
        self.assertEqual(recovered["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertIsNotNone(recovered["active_operation_id"])

    def test_failed_request_during_execution_preserves_unknown_side_effect(self):
        self._make_executing()
        result = reconcile_terminal_request_session(
            self.store, self._request_state("failed"),
        )
        self.assertEqual(result["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertIsNotNone(result["active_operation_id"])

    def test_existing_reconciliation_fence_is_preserved_for_terminal_request(self):
        self._make_executing()
        recovered = self.store.recover_interrupted()
        self.assertEqual(recovered["reconciliation_required"], 1)
        result = reconcile_terminal_request_session(
            self.store, self._request_state("cancelled"),
        )
        self.assertEqual(result["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertEqual(result["cancellation_state"], "cancel_requested")


if __name__ == "__main__":
    unittest.main()
