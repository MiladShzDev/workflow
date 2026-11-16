import base64
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone, tzinfo
from pathlib import Path

from agent.computer_use.session_domain import build_task_postcondition_manifest
from agent.computer_use.task_completion_evidence_store import TaskCompletionEvidenceStore
from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier


class TaskPostconditionVerifierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = TaskCompletionEvidenceStore(Path(self.temp.name))
        self.now = datetime(2026, 11, 14, 10, 0, 20, tzinfo=timezone.utc)
        self.task = "Open the editor and focus it"
        self.manifest = build_task_postcondition_manifest(
            self.task,
            [
                {"condition": "application_running", "application_id": "com.example.editor"},
                {"condition": "application_focused", "application_id": "com.example.editor"},
            ],
        )
        self.session = {
            "session_id": "a" * 32,
            "request_id": "request-task-1",
            "conversation_id": "conversation-task-1",
            "revision": 1,
            "task_postcondition_manifest": self.manifest,
        }
        self.verifier = TaskPostconditionVerifier(self.store, clock=lambda: self.now)

    def tearDown(self):
        self.temp.cleanup()

    def add_evidence(self, condition, *, observed=True, observed_at=None, application_id=None, source_adapter_id="macos.accessibility", schema_version=1):
        application_id = application_id or "com.example.editor"
        observed_at = observed_at or self.now.isoformat()
        payload = {
            "schema_version": schema_version,
            "application_id": application_id,
            "condition": condition,
            "observed": observed,
            "pid": 123,
            "process_instance_id": "123:1793872800000",
            "observed_at": observed_at,
            "source_adapter_id": source_adapter_id,
            "capability_id": "ui.accessibility",
            "capability_operation": "verify_application_state",
        }
        key = f"{condition}:{application_id}"
        record = self.store.store_observation(
            request_id=self.session["request_id"],
            session_id=self.session["session_id"],
            conversation_id=self.session["conversation_id"],
            task_sha256=self.manifest["task_sha256"],
            manifest_sha256=self.manifest["manifest_sha256"],
            application_id=application_id,
            condition=condition,
            verifier_id="macos.operation_state.v1",
            evidence_source="macos.accessibility",
            source_evidence_ref=f"local-{condition}",
            observed_at=observed_at,
            content=json.dumps(payload).encode(),
            idempotency_key="evidence-" + hashlib.sha256(
                f"{condition}:{application_id}:{observed}:{observed_at}".encode()
            ).hexdigest(),
        )
        return key, record["evidence_id"]

    def complete_evidence_set(self):
        return dict((
            self.add_evidence("application_running"),
            self.add_evidence("application_focused"),
        ))

    def test_all_manifest_postconditions_produce_backend_attestation_candidate(self):
        evidence_ids = self.complete_evidence_set()
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.assertEqual(result.status, "verified")
        self.assertEqual(result.reason, "all_task_postconditions_satisfied")
        self.assertEqual(len(result.evidence_ids), 2)
        self.assertEqual(
            result.attestation_candidate["manifest_sha256"],
            self.manifest["manifest_sha256"],
        )
        self.assertEqual(
            len(result.attestation_candidate["attestation_sha256"]), 64
        )

    def test_missing_manifest_evidence_fails_closed(self):
        key, evidence_id = self.add_evidence("application_running")
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids={key: evidence_id},
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_evidence_coverage_mismatch")
        self.assertIsNone(result.attestation_candidate)

    def test_false_postcondition_fails_closed(self):
        evidence_ids = self.complete_evidence_set()
        key, evidence_id = self.add_evidence("application_focused", observed=False)
        evidence_ids[key] = evidence_id
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.assertEqual(result.reason, "task_postcondition_not_satisfied")
        self.assertIsNone(result.attestation_candidate)

    def test_stale_observation_fails_closed(self):
        old = "2026-11-14T09:59:00+00:00"
        evidence_ids = dict((
            self.add_evidence("application_running", observed_at=old),
            self.add_evidence("application_focused", observed_at=old),
        ))
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.assertEqual(result.reason, "task_postcondition_evidence_stale")

    def test_wrong_request_identity_fails_closed(self):
        evidence_ids = self.complete_evidence_set()
        result = self.verifier.verify(
            session=self.session,
            request_id="different-request",
            evidence_ids=evidence_ids,
        )
        self.assertEqual(result.reason, "task_session_identity_mismatch")

    def test_manifest_digest_tampering_fails_closed(self):
        evidence_ids = self.complete_evidence_set()
        tampered = dict(self.session)
        tampered_manifest = dict(self.manifest)
        tampered_manifest["postconditions"] = []
        tampered["task_postcondition_manifest"] = tampered_manifest
        result = self.verifier.verify(
            session=tampered,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )
        self.assertEqual(result.reason, "task_postcondition_manifest_invalid")

    def test_provider_or_unknown_evidence_source_fails_closed(self):
        running_key, running_id = self.add_evidence(
            "application_running", source_adapter_id="provider.claim"
        )
        focused_key, focused_id = self.add_evidence("application_focused")
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids={running_key: running_id, focused_key: focused_id},
        )
        self.assertEqual(result.reason, "task_postcondition_evidence_identity_invalid")
        self.assertIsNone(result.attestation_candidate)

    def test_unknown_observation_schema_version_fails_closed(self):
        running_key, running_id = self.add_evidence(
            "application_running", schema_version=2
        )
        focused_key, focused_id = self.add_evidence("application_focused")
        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids={running_key: running_id, focused_key: focused_id},
        )
        self.assertEqual(
            result.reason, "task_postcondition_evidence_identity_invalid"
        )
        self.assertIsNone(result.attestation_candidate)

    def test_duplicate_json_keys_in_persisted_observation_fail_closed(self):
        running_key, running_id = self.add_evidence("application_running")
        focused_key, focused_id = self.add_evidence("application_focused")

        path = self.store.records_path / f"{running_id}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        content = base64.b64decode(record["content_base64"])
        content = content.replace(
            b'"observed": true',
            b'"observed": false, "observed": true',
            1,
        )
        self.assertNotEqual(content, base64.b64decode(record["content_base64"]))
        record["content_base64"] = base64.b64encode(content).decode("ascii")
        record["content_sha256"] = hashlib.sha256(content).hexdigest()
        path.write_text(json.dumps(record), encoding="utf-8")

        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids={running_key: running_id, focused_key: focused_id},
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_evidence_malformed")
        self.assertIsNone(result.attestation_candidate)

    def test_timezone_naive_observation_timestamp_fails_closed(self):
        running_key, running_id = self.add_evidence("application_running")
        focused_key, focused_id = self.add_evidence("application_focused")

        # Simulate a corrupted persisted record. The Store correctly refuses
        # to create a new record with a timezone-naive timestamp.
        path = self.store.records_path / f"{running_id}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["observed_at"] = "2026-11-14T10:00:20"
        path.write_text(json.dumps(record), encoding="utf-8")

        result = self.verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids={running_key: running_id, focused_key: focused_id},
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_postcondition_evidence_malformed")
        self.assertIsNone(result.attestation_candidate)

    def test_missing_session_revision_fails_closed(self):
        session = dict(self.session)
        session.pop("revision")
        result = self.verifier.verify(
            session=session,
            request_id=self.session["request_id"],
            evidence_ids=self.complete_evidence_set(),
        )
        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "task_session_revision_invalid")
        self.assertIsNone(result.attestation_candidate)

    def test_clock_exception_fails_closed(self):
        evidence_ids = self.complete_evidence_set()

        def broken_clock():
            raise RuntimeError("clock unavailable")

        verifier = TaskPostconditionVerifier(self.store, clock=broken_clock)
        result = verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )

        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "verifier_clock_invalid")
        self.assertIsNone(result.attestation_candidate)

    def test_clock_timezone_failure_fails_closed(self):
        evidence_ids = self.complete_evidence_set()

        class BrokenTimezone(tzinfo):
            def utcoffset(self, dt):
                raise RuntimeError("timezone unavailable")

        verifier = TaskPostconditionVerifier(
            self.store,
            clock=lambda: datetime(2026, 11, 14, 10, 0, 20, tzinfo=BrokenTimezone()),
        )
        result = verifier.verify(
            session=self.session,
            request_id=self.session["request_id"],
            evidence_ids=evidence_ids,
        )

        self.assertEqual(result.status, "unverified")
        self.assertEqual(result.reason, "verifier_clock_invalid")
        self.assertIsNone(result.attestation_candidate)

    def test_unverifiable_empty_manifest_never_completes(self):
        session = dict(self.session)
        session["task_postcondition_manifest"] = build_task_postcondition_manifest(self.task)
        result = self.verifier.verify(
            session=session,
            request_id=self.session["request_id"],
            evidence_ids={},
        )
        self.assertEqual(result.reason, "task_postconditions_unverifiable")
        self.assertIsNone(result.attestation_candidate)


if __name__ == "__main__":
    unittest.main()
