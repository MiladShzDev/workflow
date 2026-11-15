import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.computer_use.session_domain import (
    SessionConflict,
    build_task_postcondition_manifest,
    create_session_snapshot,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.task_completion_attestation_store import (
    TaskCompletionAttestationConflict,
    TaskCompletionAttestationStore,
)
from agent.computer_use.task_completion_evidence_store import TaskCompletionEvidenceStore
from agent.computer_use.task_completion_finalizer import TaskCompletionFinalizer
from agent.computer_use.task_postcondition_evidence_capture import TaskPostconditionEvidenceCapture
from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier


class FakeTaskCompletionCaptureAdapter:
    def capture_task_postcondition(self, *, request_id, application_id, condition):
        observed_at = datetime.now(timezone.utc).isoformat()
        return {
            "schema_version": 1,
            "application_id": application_id,
            "condition": condition,
            "observed": True,
            "pid": 456,
            "process_instance_id": "456:1793872800000",
            "observed_at": observed_at,
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }


class TaskCompletionFinalizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.now = datetime.now(timezone.utc)
        self.sessions = ComputerUseSessionStore(self.root / "sessions")
        self.evidence = TaskCompletionEvidenceStore(self.root / "evidence")
        self.attestations = TaskCompletionAttestationStore(self.root / "attestations")
        self.manifest = build_task_postcondition_manifest(
            "Open the editor",
            [{"condition": "application_running", "application_id": "com.example.editor"}],
        )
        self.session = self.sessions.create(
            create_session_snapshot(
                session_id="a" * 32,
                request_id="request-task-finalize",
                conversation_id="conversation-task-finalize",
                provider_id="provider-local",
                model_id="model-local",
                provider_fingerprint="b" * 64,
                policy_fingerprint="c" * 64,
                created_at=self.now,
                deadline_at=self.now + timedelta(minutes=10),
                task_postcondition_manifest=self.manifest,
            ),
            idempotency_key="create-task-finalize",
        )
        self.session = self.sessions.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type="SessionActivated",
            payload={},
            idempotency_key="activate-task-finalize",
        )["session"]
        self.verifier = TaskPostconditionVerifier(
            self.evidence,
            clock=lambda: datetime.now(timezone.utc),
        )
        self.request_state = {
            "request_id": self.session["request_id"],
            "conversation_id": self.session["conversation_id"],
            "provider": self.session["provider_id"],
            "computer_use_provider_id": self.session["provider_id"],
            "computer_use_model_id": self.session["model_id"],
            "computer_use_provider_fingerprint": self.session["provider_fingerprint"],
            "computer_use_enabled": True,
            "status": "awaiting_computer_use",
        }
        self.capture = TaskPostconditionEvidenceCapture(
            adapter=FakeTaskCompletionCaptureAdapter(),
            evidence_store=self.evidence,
        )
        def completion_guard(request_id, operation):
            if (
                request_id != self.request_state["request_id"]
                or self.request_state["status"] not in {"running", "awaiting_computer_use"}
                or self.request_state.get("computer_use_execution_admitted") is True
            ):
                return False, {"completion_rejected": "parent_request_not_active"}
            return True, operation()

        self.request_state_getter = lambda request_id: (
            self.request_state if request_id == self.request_state["request_id"] else None
        )
        self.completion_guard = completion_guard
        self.finalizer = TaskCompletionFinalizer(
            session_store=self.sessions,
            verifier=self.verifier,
            attestation_store=self.attestations,
            request_state_getter=self.request_state_getter,
            request_completion_guard=self.completion_guard,
            evidence_capture=self.capture,
        )

    def tearDown(self):
        self.temp.cleanup()

    def add_evidence(self):
        observed_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "schema_version": 1,
            "application_id": "com.example.editor",
            "condition": "application_running",
            "observed": True,
            "pid": 123,
            "process_instance_id": "123:1793872800000",
            "observed_at": observed_at,
            "source_adapter_id": "macos.accessibility",
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }
        record = self.evidence.store_observation(
            request_id=self.session["request_id"],
            session_id=self.session["session_id"],
            conversation_id=self.session["conversation_id"],
            task_sha256=self.manifest["task_sha256"],
            manifest_sha256=self.manifest["manifest_sha256"],
            application_id="com.example.editor",
            condition="application_running",
            verifier_id="macos.operation_state.v1",
            evidence_source="macos.accessibility",
            source_evidence_ref="local-observation-1",
            observed_at=observed_at,
            content=json.dumps(payload).encode(),
            idempotency_key="task-finalizer-evidence-1",
        )
        return {"application_running:com.example.editor": record["evidence_id"]}

    def test_terminal_parent_request_cannot_be_completed_by_finalizer(self):
        self.request_state["status"] = "completed"
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
            evidence_ids=self.add_evidence(),
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "parent_request_not_active")
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )
        self.assertEqual(
            list(self.attestations.records_path.glob("*.json")),
            [],
        )

    def test_request_session_identity_drift_fails_before_observation_capture(self):
        mismatches = {
            "conversation_id": "different-conversation",
            "provider": "different-provider",
            "computer_use_provider_id": "different-provider",
            "computer_use_model_id": "different-model",
            "computer_use_provider_fingerprint": "d" * 64,
        }
        for field, value in mismatches.items():
            with self.subTest(field=field):
                original = self.request_state[field]
                self.request_state[field] = value
                result = self.finalizer.prepare(
                    session_id=self.session["session_id"],
                    request_id=self.session["request_id"],
                )
                self.assertEqual(result.status, "unverified")
                self.assertEqual(result.reason, "task_session_identity_mismatch")
                self.request_state[field] = original
        self.assertEqual(list(self.evidence.records_path.glob("*.json")), [])
        self.assertEqual(list(self.attestations.records_path.glob("*.json")), [])

    def test_request_session_identity_drift_after_preparation_blocks_commit(self):
        prepared = self.finalizer.prepare(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(prepared.status, "prepared")
        self.request_state["computer_use_model_id"] = "different-model"
        result = self.finalizer.commit(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_session_identity_mismatch")
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )

    def test_session_revision_drift_during_capture_does_not_persist_attestation(self):
        class MutatingCapture:
            def capture(inner, *, session, request_id):
                result = self.capture.capture(session=session, request_id=request_id)
                self.sessions.record_event(
                    session["session_id"],
                    expected_revision=session["revision"],
                    event_type="IterationStarted",
                    payload={"iteration_id": "c" * 32},
                    idempotency_key="session-drift-during-capture",
                    increment_iteration=True,
                )
                return result

        self.finalizer._evidence_capture = MutatingCapture()
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_session_changed_during_verification")
        self.assertEqual(list(self.attestations.records_path.glob("*.json")), [])

    def test_active_iteration_blocks_completion_before_observation_capture(self):
        self.sessions.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": "b" * 32},
            idempotency_key="active-task-finalizer-iteration",
            increment_iteration=True,
        )
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_session_not_ready_for_completion")
        self.assertEqual(list(self.evidence.records_path.glob("*.json")), [])

    def test_finalizer_captures_native_observations_when_evidence_ids_are_omitted(self):
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.session["status"], "completed")
        self.assertEqual(len(list(self.evidence.records_path.glob("*.json"))), 1)

    def test_finalizer_persists_attestation_before_session_completion(self):
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
            evidence_ids=self.add_evidence(),
        )
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.session["status"], "completed")
        self.assertIsNotNone(result.attestation_id)
        events = self.sessions.list_events(self.session["session_id"])
        self.assertEqual(events[-1]["event_type"], "SessionCompleted")
        persisted = self.attestations.read_for_session(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
            conversation_id=self.session["conversation_id"],
            task_sha256=self.manifest["task_sha256"],
            manifest_sha256=self.manifest["manifest_sha256"],
        )
        self.assertEqual(persisted["attestation_id"], result.attestation_id)

    def test_completed_session_replays_after_store_restart_with_durable_attestation(self):
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
            evidence_ids=self.add_evidence(),
        )
        self.assertEqual(result.status, "completed")
        restarted = ComputerUseSessionStore(self.root / "sessions")
        restarted.bind_completion_attestation_store(
            self.attestations,
            request_state_getter=self.request_state_getter,
            request_completion_guard=self.completion_guard,
        )
        recovered = restarted.get(self.session["session_id"])
        self.assertEqual(recovered["status"], "completed")
        self.assertEqual(recovered["revision"], result.session["revision"])

    def test_generic_event_api_cannot_complete_session(self):
        with self.assertRaises(SessionConflict):
            self.sessions.record_event(
                self.session["session_id"],
                expected_revision=self.session["revision"],
                event_type="SessionCompleted",
                payload={"attestation_sha256": "d" * 64},
                idempotency_key="untrusted-completion",
            )
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )

    def test_session_store_rechecks_parent_request_before_terminal_event(self):
        evidence_ids = self.add_evidence()
        verification = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        record = self.attestations.persist(verification.attestation_candidate)
        self.request_state["status"] = "completed"
        with self.assertRaisesRegex(SessionConflict, "Parent Request is not active"):
            self.sessions.record_completed_event(
                self.session["session_id"],
                expected_revision=self.session["revision"],
                attestation_sha256=record["attestation_id"],
                idempotency_key=f"task-completed:{record['attestation_id']}",
            )
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )

    def test_session_store_rechecks_immutable_request_binding_at_commit(self):
        verification = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=self.add_evidence(),
        )
        record = self.attestations.persist(verification.attestation_candidate)
        self.request_state["computer_use_provider_id"] = "different-provider"
        with self.assertRaisesRegex(
            SessionConflict,
            "Parent Request and Session identity do not match",
        ):
            self.sessions.record_completed_event(
                self.session["session_id"],
                expected_revision=self.session["revision"],
                attestation_sha256=record["attestation_id"],
                idempotency_key=f"task-completed:{record['attestation_id']}",
            )
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )

    def test_missing_evidence_fails_closed_without_session_mutation(self):
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
            evidence_ids={},
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_evidence_coverage_mismatch")
        self.assertEqual(
            self.sessions.get(self.session["session_id"])["status"],
            "active",
        )

    def test_attestation_cannot_be_reused_after_session_revision_changes(self):
        evidence_ids = self.add_evidence()
        verification = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.attestations.persist(verification.attestation_candidate)
        iteration_id = "d" * 32
        started = self.sessions.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type="IterationStarted",
            payload={"iteration_id": iteration_id},
            idempotency_key="attestation-revision-iteration-start",
            increment_iteration=True,
        )["session"]
        self.sessions.record_event(
            self.session["session_id"],
            expected_revision=started["revision"],
            event_type="IterationCompleted",
            payload={"iteration_id": iteration_id},
            idempotency_key="attestation-revision-iteration-complete",
        )
        result = self.finalizer.prepare(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_session_changed_since_attestation")

    def test_persisted_attestation_recovers_crash_before_session_event(self):
        evidence_ids = self.add_evidence()
        verification = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.attestations.persist(verification.attestation_candidate)
        result = self.finalizer.finalize(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.session["status"], "completed")

    def test_attestation_store_rejects_conflicting_second_attestation(self):
        evidence_ids = self.add_evidence()
        verification = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        candidate = dict(verification.attestation_candidate)
        self.attestations.persist(candidate)
        conflicting = dict(candidate)
        conflicting["verified_at"] = (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat()
        import hashlib
        body = {key: value for key, value in conflicting.items() if key != "attestation_sha256"}
        conflicting["attestation_sha256"] = hashlib.sha256(json.dumps(
            body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode()).hexdigest()
        with self.assertRaises(TaskCompletionAttestationConflict):
            self.attestations.persist(conflicting)


    def test_prepare_fails_closed_when_attestation_read_raises(self):
        def unavailable(**kwargs):
            raise OSError("attestation storage unavailable")

        self.attestations.read_for_session = unavailable
        result = self.finalizer.prepare(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_completion_attestation_unavailable")
        self.assertEqual(self.sessions.get(self.session["session_id"])["status"], "active")
        self.assertEqual(list(self.attestations.records_path.glob("*.json")), [])

    def test_prepare_fails_closed_when_attestation_persist_raises(self):
        def unavailable(candidate):
            raise OSError("attestation storage unavailable")

        self.attestations.persist = unavailable
        result = self.finalizer.prepare(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_completion_attestation_persistence_failed")
        self.assertEqual(self.sessions.get(self.session["session_id"])["status"], "active")
        self.assertEqual(list(self.attestations.records_path.glob("*.json")), [])

    def test_commit_fails_closed_when_attestation_read_raises(self):
        prepared = self.finalizer.prepare(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(prepared.status, "prepared")

        def unavailable(**kwargs):
            raise OSError("attestation storage unavailable")

        self.attestations.read_for_session = unavailable
        result = self.finalizer.commit(
            session_id=self.session["session_id"],
            request_id=self.session["request_id"],
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_completion_attestation_unavailable")
        self.assertEqual(self.sessions.get(self.session["session_id"])["status"], "active")


if __name__ == "__main__":
    unittest.main()
