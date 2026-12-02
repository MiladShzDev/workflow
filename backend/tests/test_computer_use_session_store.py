import tempfile
import unittest
from unittest.mock import patch
from datetime import timedelta
from pathlib import Path
from typing import ClassVar

from agent.computer_use.session_domain import (
    SessionConflict,
    SessionStatus,
    build_provider_fingerprint,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore


class ComputerUseSessionStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = ComputerUseSessionStore(self.root)
        self.created_at = utc_now()
        self.request_id = "request-session-1"
        self.conversation_id = "c" * 32
        self.provider_id = "provider-local"
        self.model_id = "model-local"

    def tearDown(self):
        self.temp.cleanup()

    def make_snapshot(self, **overrides):
        values = {
            "session_id": new_session_id(),
            "request_id": self.request_id,
            "conversation_id": self.conversation_id,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
            "provider_fingerprint": "a" * 64,
            "policy_fingerprint": "b" * 64,
            "created_at": self.created_at,
            "deadline_at": self.created_at + timedelta(minutes=10),
            "workspace_id": None,
        }
        values.update(overrides)
        return create_session_snapshot(**values)

    def create(self):
        return self.store.create(self.make_snapshot(), idempotency_key="create-session-1")

    def test_snapshot_rejects_control_characters_in_workspace_identity(self):
        with self.assertRaisesRegex(ValueError, "workspace_id is invalid"):
            self.make_snapshot(workspace_id="workspace\nforged")

    def test_snapshot_with_duplicate_json_keys_is_repaired_from_event_ledger(self):
        session = self.create()
        snapshot = self.store._snapshot_path(session["session_id"])
        raw = snapshot.read_text(encoding="utf-8")
        self.assertIn('"revision":1', raw)
        snapshot.write_text(
            raw.replace('"revision":1', '"revision":1,"revision":1', 1),
            encoding="utf-8",
        )

        restored = self.store.get(session["session_id"])

        self.assertEqual(restored, session)
        repaired = snapshot.read_text(encoding="utf-8")
        self.assertNotIn('"revision":1,"revision":1', repaired)

    def test_event_ledger_rejects_crlf_record_separators(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        raw = ledger.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        ledger.write_bytes(raw[:-1] + b"\r\n")

        with self.assertRaisesRegex(ValueError, "invalid record size or separator"):
            self.store.get(session["session_id"])

    def test_event_ledger_rejects_duplicate_json_object_keys(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        raw = ledger.read_text(encoding="utf-8")
        self.assertIn('"revision":1', raw)
        ledger.write_text(
            raw.replace('"revision":1', '"revision":1,"revision":1', 1),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            self.store.get(session["session_id"])

    def test_event_ledger_rejects_deeply_nested_json_without_recursion_error(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        raw = ledger.read_text(encoding="utf-8")
        nested = "[" * 1100 + "0" + "]" * 1100
        payload_prefix = '"payload":{"request_id":'
        self.assertIn(payload_prefix, raw)
        ledger.write_text(
            raw.replace(
                payload_prefix,
                '"payload":{"nested":' + nested + ',"request_id":',
                1,
            ),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            self.store.get(session["session_id"])

    def test_snapshot_with_deeply_nested_json_is_repaired_from_event_ledger(self):
        session = self.create()
        snapshot = self.store._snapshot_path(session["session_id"])
        raw = snapshot.read_text(encoding="utf-8")
        nested = "[" * 1100 + "0" + "]" * 1100
        snapshot.write_text(
            raw.replace(
                '"status":"created"',
                '"status":"created","unexpected":' + nested,
                1,
            ),
            encoding="utf-8",
        )

        self.assertEqual(self.store.get(session["session_id"]), session)
        self.assertNotIn('"unexpected"', snapshot.read_text(encoding="utf-8"))

    def test_event_ledger_nesting_scan_ignores_brackets_inside_json_strings(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        raw = ledger.read_text(encoding="utf-8")
        self.assertIn('"payload":{"request_id":', raw)
        ledger.write_text(
            raw.replace(
                '"payload":{"request_id":',
                '"payload":{"note":"[]{}","request_id":',
                1,
            ),
            encoding="utf-8",
        )

        self.assertEqual(self.store.get(session["session_id"]), session)

    def test_bounded_reader_rejects_fifo_without_blocking(self):
        import os
        target = self.root / "fifo-session-file"
        os.mkfifo(target)

        with self.assertRaisesRegex(ValueError, "regular file"):
            self.store._read_bounded_regular_file(
                target, max_bytes=128, label="test Session file",
            )

    def test_event_ledger_fifo_is_rejected_before_append(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        ledger.unlink()
        import os
        os.mkfifo(ledger)

        with self.assertRaisesRegex(ValueError, "regular file"):
            self.store._append_event({
                "session_id": session["session_id"],
                "event_type": "test",
            })

    def test_lock_fifo_is_rejected_without_blocking(self):
        self.store.lock_path.unlink(missing_ok=True)
        import os
        os.mkfifo(self.store.lock_path)

        with self.assertRaisesRegex(ValueError, "regular file"):
            self.store.get(new_session_id())

    def test_event_append_rejects_ledger_that_would_exceed_total_bound(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        with ledger.open("ab") as stream:
            stream.truncate(
                self.store.MAX_EVENTS_PER_SESSION * self.store.MAX_EVENT_BYTES
            )

        with self.assertRaisesRegex(ValueError, "storage bound"):
            self.store._append_event({
                "session_id": session["session_id"],
                "event_type": "test",
            })

    def test_event_ledger_symlink_is_rejected_without_following_target(self):
        session = self.create()
        ledger = self.store._events_path(session["session_id"])
        target = self.root / "external-ledger.jsonl"
        target.write_bytes(ledger.read_bytes())
        ledger.unlink()
        ledger.symlink_to(target)

        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.get(session["session_id"])

    def test_snapshot_symlink_is_rejected_without_following_target(self):
        session = self.create()
        snapshot = self.store._snapshot_path(session["session_id"])
        target = self.root / "external-snapshot.json"
        target.write_bytes(snapshot.read_bytes())
        snapshot.unlink()
        snapshot.symlink_to(target)

        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.get(session["session_id"])

    def test_bounded_file_reader_rejects_oversized_regular_file(self):
        target = self.root / "oversized-session-file"
        target.write_bytes(b"too large")

        with self.assertRaisesRegex(ValueError, "storage bound"):
            self.store._read_bounded_regular_file(
                target, max_bytes=3, label="test Session file",
            )

    def test_event_directory_replacement_with_symlink_fails_closed(self):
        session = self.create()
        original = self.root / "events-original"
        external = self.root / "external-events"
        self.store.events_path.rename(original)
        external.mkdir()
        ledger_name = f"{session['session_id']}.jsonl"
        external_ledger = external / ledger_name
        external_ledger.write_bytes((original / ledger_name).read_bytes())
        self.store.events_path.symlink_to(external, target_is_directory=True)

        before = external_ledger.read_bytes()
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.get(session["session_id"])
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store._append_event({
                "session_id": session["session_id"],
                "event_type": "test",
            })
        self.assertEqual(external_ledger.read_bytes(), before)

    def test_snapshot_directory_replacement_with_symlink_fails_closed(self):
        session = self.create()
        original = self.root / "sessions-original"
        external = self.root / "external-sessions"
        self.store.sessions_path.rename(original)
        external.mkdir()
        snapshot_name = f"{session['session_id']}.json"
        external_snapshot = external / snapshot_name
        external_snapshot.write_bytes((original / snapshot_name).read_bytes())
        self.store.sessions_path.symlink_to(external, target_is_directory=True)

        before = external_snapshot.read_bytes()
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.get(session["session_id"])
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store._write_snapshot(session)
        self.assertEqual(external_snapshot.read_bytes(), before)

    def test_snapshot_directory_replacement_with_another_directory_fails_closed(self):
        session = self.create()
        original = self.root / "sessions-original"
        self.store.sessions_path.rename(original)
        self.store.sessions_path.mkdir(mode=0o700)

        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.store.get(session["session_id"])

    def test_request_lookup_and_create_fail_closed_when_snapshot_directory_is_symlink(self):
        session = self.create()
        original = self.root / "sessions-original"
        self.store.sessions_path.rename(original)
        external = self.root / "external-sessions"
        external.mkdir()
        external_snapshot = external / f"{session['session_id']}.json"
        external_snapshot.write_bytes(
            (original / f"{session['session_id']}.json").read_bytes()
        )
        self.store.sessions_path.symlink_to(external, target_is_directory=True)
        before = external_snapshot.read_bytes()

        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.find_by_request(session["request_id"])
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.create(
                self.make_snapshot(request_id="request-after-directory-swap"),
                idempotency_key="create-after-directory-swap",
            )

        self.assertEqual(external_snapshot.read_bytes(), before)

    def test_session_sweeps_fail_closed_when_event_directory_is_symlink(self):
        session = self.create()
        original = self.root / "events-original"
        self.store.events_path.rename(original)
        external = self.root / "external-events"
        external.mkdir()
        external_ledger = external / f"{session['session_id']}.jsonl"
        external_ledger.write_bytes(
            (original / f"{session['session_id']}.jsonl").read_bytes()
        )
        self.store.events_path.symlink_to(external, target_is_directory=True)
        before = external_ledger.read_bytes()

        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.expire_due_sessions()
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.store.recover_interrupted()

        self.assertEqual(external_ledger.read_bytes(), before)

    def test_create_rejects_symlinked_session_file_entry(self):
        snapshot = self.make_snapshot()
        external = self.root / "external-session.json"
        external.write_text("external", encoding="utf-8")
        self.store._snapshot_path(snapshot["session_id"]).symlink_to(external)

        with self.assertRaisesRegex(ValueError, "regular file"):
            self.store.create(snapshot, idempotency_key="create-symlinked-entry")

        self.assertEqual(external.read_text(encoding="utf-8"), "external")

    def test_create_persists_independent_identity_and_initial_event(self):
        session = self.create()
        self.assertEqual(session["revision"], 1)
        self.assertEqual(session["status"], SessionStatus.CREATED.value)
        self.assertNotEqual(session["session_id"], session["request_id"])
        events = self.store.list_events(session["session_id"])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "SessionCreated")
        reopened = ComputerUseSessionStore(self.root)
        self.assertEqual(reopened.get(session["session_id"]), session)

    def test_legacy_session_without_task_manifest_remains_recoverable(self):
        snapshot = self.make_snapshot()
        snapshot.pop("task_postcondition_manifest")
        session = self.store.create(snapshot, idempotency_key="legacy-session-create")
        reopened = ComputerUseSessionStore(self.root)
        restored = reopened.get(session["session_id"])
        self.assertEqual(restored, session)
        self.assertNotIn("task_postcondition_manifest", restored)

    def test_task_postcondition_manifest_is_immutable_for_request_session_binding(self):
        self.create()
        from agent.computer_use.session_domain import build_task_postcondition_manifest
        conflicting = self.make_snapshot(
            task_postcondition_manifest=build_task_postcondition_manifest(
                "different task",
                [{"condition": "application_running", "application_id": "Calculator"}],
            ),
        )
        with self.assertRaises(SessionConflict):
            self.store.create(conflicting, idempotency_key="conflicting-task-manifest")

    def test_session_completion_rejects_unverified_evidence_references(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=session["revision"],
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate-before-unverified-completion",
        )["session"]
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                session["session_id"],
                expected_revision=active["revision"],
                event_type="SessionCompleted",
                payload={"completion_evidence_refs": ["provider-claimed-ref"]},
                idempotency_key="reject-provider-claimed-completion",
            )

    def test_event_transition_uses_compare_and_swap_revision(self):
        session = self.create()
        changed = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={"source": "test"},
            idempotency_key="activate-1",
        )["session"]
        self.assertEqual(changed["status"], SessionStatus.ACTIVE.value)
        self.assertEqual(changed["revision"], 2)
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                session["session_id"],
                expected_revision=1,
                event_type="ProviderInteractionStarted",
                payload={},
                idempotency_key="stale-event",
            )

    def test_event_idempotency_returns_existing_result_without_duplicate_append(self):
        session = self.create()
        first = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={"source": "test"},
            idempotency_key="activate-once",
        )
        repeated = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={"source": "test"},
            idempotency_key="activate-once",
        )
        self.assertEqual(repeated["session"], first["session"])
        self.assertEqual(len(self.store.list_events(session["session_id"])), 2)
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                session["session_id"],
                expected_revision=1,
                event_type="SessionActivated",
                payload={"source": "different"},
                idempotency_key="activate-once",
            )

    def test_illegal_state_transition_is_rejected(self):
        session = self.create()
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                session["session_id"],
                expected_revision=1,
                event_type="OperationExecuting",
                payload={"operation_id": "opaque"},
                idempotency_key="execute-without-approval",
            )
        self.assertEqual(self.store.get(session["session_id"])["revision"], 1)

    def test_iteration_start_rejects_non_hex_opaque_id_without_persisting_event(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=session["revision"],
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate-before-invalid-iteration",
        )["session"]

        with self.assertRaisesRegex(ValueError, "valid iteration_id"):
            self.store.record_event(
                session["session_id"],
                expected_revision=active["revision"],
                event_type="IterationStarted",
                payload={"iteration_id": "g" * 32},
                idempotency_key="invalid-iteration-id",
            )

        unchanged = self.store.get(session["session_id"])
        self.assertEqual(unchanged["revision"], active["revision"])
        self.assertIsNone(unchanged["active_iteration_id"])
        self.assertEqual(len(self.store.list_events(session["session_id"])), 2)

    def test_restart_moves_interrupted_execution_to_reconciliation_without_replay(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate",
        )["session"]
        iteration = self.store.record_event(
            session["session_id"],
            expected_revision=active["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-started",
        )["session"]
        proposed = self.store.record_event(
            session["session_id"],
            expected_revision=iteration["revision"],
            event_type="OperationProposed",
            payload={"operation_id": "2" * 32},
            idempotency_key="operation-proposed",
        )["session"]
        iteration_done = self.store.record_event(
            session["session_id"],
            expected_revision=proposed["revision"],
            event_type="IterationCompleted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-completed",
        )["session"]
        approved = self.store.record_event(
            session["session_id"],
            expected_revision=iteration_done["revision"],
            event_type="ApprovalDecided",
            payload={"operation_id": "2" * 32, "decision": "approved"},
            idempotency_key="approval-decided",
        )["session"]
        executing = self.store.record_event(
            session["session_id"],
            expected_revision=approved["revision"],
            event_type="OperationExecuting",
            payload={"operation_id": "2" * 32},
            idempotency_key="operation-executing",
        )["session"]
        self.assertEqual(executing["status"], SessionStatus.EXECUTING.value)

        recovered_store = ComputerUseSessionStore(self.root)
        result = recovered_store.recover_interrupted()
        recovered = recovered_store.get(session["session_id"])
        self.assertEqual(result["reconciliation_required"], 1)
        self.assertEqual(recovered["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        self.assertEqual(recovered["revision"], executing["revision"] + 1)
        self.assertEqual(
            [event["event_type"] for event in recovered_store.list_events(session["session_id"])],
            [
                "SessionCreated", "SessionActivated", "IterationStarted", "OperationProposed",
                "IterationCompleted", "ApprovalDecided", "OperationExecuting", "ReconciliationRequired",
            ],
        )

    def test_resource_budgets_are_consumed_by_admitted_tool_calls_and_operations(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate",
        )["session"]
        iteration = self.store.record_event(
            session["session_id"],
            expected_revision=active["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-started",
        )["session"]
        interaction = self.store.record_event(
            session["session_id"],
            expected_revision=iteration["revision"],
            event_type="ProviderInteractionStarted",
            payload={
                "iteration_id": "1" * 32,
                "provider_interaction_id": "4" * 32,
            },
            idempotency_key="provider-interaction-started",
        )["session"]
        tool_call = self.store.record_event(
            session["session_id"],
            expected_revision=interaction["revision"],
            event_type="ToolCallAdmitted",
            payload={
                "iteration_id": "1" * 32,
                "provider_interaction_id": "4" * 32,
                "tool_call_id": "3" * 32,
            },
            idempotency_key="tool-call-1",
        )["session"]
        self.assertEqual(tool_call["tool_calls_used"], 1)
        completed_tool_call = self.store.record_event(
            session["session_id"],
            expected_revision=tool_call["revision"],
            event_type="ToolCallCompleted",
            payload={
                "iteration_id": "1" * 32,
                "provider_interaction_id": "4" * 32,
                "tool_call_id": "3" * 32,
            },
            idempotency_key="tool-call-completed",
        )["session"]
        proposed = self.store.record_event(
            session["session_id"],
            expected_revision=completed_tool_call["revision"],
            event_type="OperationProposed",
            payload={"operation_id": "2" * 32},
            idempotency_key="operation-proposed-1",
        )["session"]
        self.assertEqual(proposed["operations_used"], 1)
        self.assertEqual(proposed["status"], SessionStatus.WAITING_APPROVAL.value)

    def test_cancellation_intent_blocks_new_work_but_allows_reconciliation(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate",
        )["session"]
        iteration = self.store.record_event(
            session["session_id"],
            expected_revision=active["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-started",
        )["session"]
        proposed = self.store.record_event(
            session["session_id"],
            expected_revision=iteration["revision"],
            event_type="OperationProposed",
            payload={"operation_id": "2" * 32},
            idempotency_key="operation-proposed",
        )["session"]
        iteration_done = self.store.record_event(
            session["session_id"],
            expected_revision=proposed["revision"],
            event_type="IterationCompleted",
            payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-completed",
        )["session"]
        approved = self.store.record_event(
            session["session_id"],
            expected_revision=iteration_done["revision"],
            event_type="ApprovalDecided",
            payload={"operation_id": "2" * 32, "decision": "approved"},
            idempotency_key="approval-decided",
        )["session"]
        executing = self.store.record_event(
            session["session_id"],
            expected_revision=approved["revision"],
            event_type="OperationExecuting",
            payload={"operation_id": "2" * 32},
            idempotency_key="operation-executing",
        )["session"]
        requested = self.store.record_event(
            session["session_id"],
            expected_revision=executing["revision"],
            event_type="SessionCancellationRequested",
            payload={"reason": "user_cancelled"},
            idempotency_key="cancel-requested",
        )["session"]
        self.assertEqual(requested["cancellation_state"], "cancel_requested")
        with self.assertRaises(SessionConflict):
            self.store.record_event(
                session["session_id"],
                expected_revision=requested["revision"],
                event_type="OperationVerified",
                payload={},
                idempotency_key="must-not-verify-after-cancel",
            )
        reconciliation = self.store.record_event(
            session["session_id"],
            expected_revision=requested["revision"],
            event_type="ReconciliationRequired",
            payload={"operation_id": "2" * 32, "reason": "cancel_during_execution"},
            idempotency_key="reconciliation-required",
        )["session"]
        self.assertEqual(reconciliation["status"], SessionStatus.RECONCILIATION_REQUIRED.value)
        reconciled = self.store.record_event(
            session["session_id"],
            expected_revision=reconciliation["revision"],
            event_type="Reconciled",
            payload={"operation_id": "2" * 32, "outcome": "no_replay"},
            idempotency_key="reconciled",
        )["session"]
        cancelled = self.store.record_event(
            session["session_id"],
            expected_revision=reconciled["revision"],
            event_type="SessionCancelled",
            payload={"reason": "user_cancelled"},
            idempotency_key="cancelled",
        )["session"]
        self.assertEqual(cancelled["status"], SessionStatus.CANCELLED.value)
        self.assertEqual(cancelled["cancellation_state"], "cancelled")

    def test_interrupted_recovery_rejects_one_unreadable_session_and_continues(self):
        sessions = []
        for suffix in ("recovery-corrupt", "recovery-valid"):
            snapshot = self.make_snapshot(
                session_id=new_session_id(),
                request_id=f"request-{suffix}",
            )
            session = self.store.create(
                snapshot,
                idempotency_key=f"create-{suffix}",
            )
            active = self.store.record_event(
                session["session_id"],
                expected_revision=session["revision"],
                event_type="SessionActivated",
                payload={},
                idempotency_key=f"activate-{suffix}",
            )["session"]
            self.store.record_event(
                session["session_id"],
                expected_revision=active["revision"],
                event_type="IterationStarted",
                payload={"iteration_id": "1" * 32},
                idempotency_key=f"iteration-started-{suffix}",
            )
            sessions.append(session["session_id"])

        session_ids = sorted(sessions)
        rejected_session_id, recoverable_session_id = session_ids
        original_get = self.store.get

        def get_with_one_unreadable_candidate(session_id):
            if session_id == rejected_session_id:
                raise ValueError("corrupt Session recovery candidate")
            return original_get(session_id)

        with patch.object(self.store, "get", side_effect=get_with_one_unreadable_candidate):
            result = self.store.recover_interrupted()

        self.assertEqual(result["rejected"], 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(
            original_get(rejected_session_id)["status"],
            SessionStatus.ACTIVE.value,
        )
        self.assertEqual(
            original_get(recoverable_session_id)["status"],
            SessionStatus.FAILED.value,
        )

    def test_restart_finishes_cancellation_for_idle_session(self):
        session = self.create()
        active = self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate",
        )["session"]
        self.store.record_event(
            session["session_id"],
            expected_revision=active["revision"],
            event_type="SessionCancellationRequested",
            payload={"reason": "user_cancelled"},
            idempotency_key="cancel-requested",
        )
        recovered = ComputerUseSessionStore(self.root)
        recovered.recover_interrupted()
        result = recovered.get(session["session_id"])
        self.assertEqual(result["status"], SessionStatus.CANCELLED.value)
        self.assertEqual(result["cancellation_state"], "cancelled")

    def test_event_ledger_repairs_snapshot_after_interrupted_snapshot_write(self):
        session = self.create()
        self.store.record_event(
            session["session_id"],
            expected_revision=1,
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate",
        )
        (self.root / "sessions" / f"{session['session_id']}.json").unlink()
        reopened = ComputerUseSessionStore(self.root)
        restored = reopened.get(session["session_id"])
        self.assertEqual(restored["revision"], 2)
        self.assertEqual(restored["status"], SessionStatus.ACTIVE.value)
        self.assertTrue((self.root / "sessions" / f"{session['session_id']}.json").is_file())

    def test_one_request_cannot_be_bound_to_a_different_session_identity(self):
        self.create()
        conflicting = self.make_snapshot(model_id="other-model")
        with self.assertRaises(SessionConflict):
            self.store.create(conflicting, idempotency_key="create-session-2")

    def test_expiry_sweep_persists_terminal_state_after_session_deadline(self):
        old_created = utc_now() - timedelta(minutes=16)
        snapshot = self.make_snapshot(
            session_id=new_session_id(),
            request_id="request-expired-session",
            created_at=old_created,
            deadline_at=old_created + timedelta(minutes=15),
        )
        session = self.store.create(snapshot, idempotency_key="create-expired-session")
        self.assertEqual(self.store.expire_due_sessions(), 1)
        expired = self.store.get(session["session_id"])
        self.assertEqual(expired["status"], SessionStatus.EXPIRED.value)
        self.assertEqual(expired["revision"], 2)

    def test_local_provider_fingerprint_rejects_non_loopback_destination(self):
        class Provider:
            id = "local"
            provider_type = type("ProviderTypeValue", (), {"value": "local"})()
            endpoint = "http://192.0.2.10:11434"
            capabilities = ("text",)
            configuration: ClassVar[dict[str, str]] = {}
            enabled = True

        with self.assertRaises(ValueError):
            build_provider_fingerprint(Provider(), "model")

    def test_api_provider_fingerprint_requires_https_and_binds_model(self):
        class Provider:
            id = "api"
            provider_type = type("ProviderTypeValue", (), {"value": "api"})()
            endpoint = "http://api.example.test/v1"
            capabilities = ("text",)
            configuration: ClassVar[dict[str, str]] = {"protocol": "openai-chat-completions"}
            enabled = True

        with self.assertRaises(ValueError):
            build_provider_fingerprint(Provider(), "model")

        Provider.endpoint = "https://api.example.test/v1/chat/completions"
        first = build_provider_fingerprint(Provider(), "model-a")
        second = build_provider_fingerprint(Provider(), "model-b")
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
