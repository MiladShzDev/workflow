from __future__ import annotations

import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from agent.computer_use.operation_evidence_store import (
    OperationEvidenceConflict,
    OperationEvidenceStore,
)
from agent.computer_use.outcome_verification import ActionOutcomeAttestation


class OperationEvidenceStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = OperationEvidenceStore(self.temp.name)
        self.content = b'{"application":"Calculator","running":true}'
        self.dispatched_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.attestation = ActionOutcomeAttestation(
            request_id="request-1",
            execution_id="b" * 32,
            action="launch_application",
            target_kind="application",
            target_id="Calculator",
            parameters_sha256="a" * 64,
            source_adapter_id="macos.accessibility",
            capability_id="ui.accessibility",
            operation="verify_application_state",
            evidence_ref="evidence-source-1",
            evidence_sha256=hashlib.sha256(self.content).hexdigest(),
            observed_at=datetime.now(timezone.utc).isoformat(),
            completeness="complete",
            trust_class="local_source_untrusted_content",
            postcondition_id="application_running",
            postcondition_matched=True,
        )

    def test_action_evidence_survives_store_recreation_and_is_identity_bound(self):
        saved = self.store.store_action_evidence(
            operation_id="a" * 32,
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            action_id="b" * 32,
            action_digest="d" * 64,
            attestation=self.attestation,
            dispatched_at=self.dispatched_at,
            content=self.content,
        )
        reopened = OperationEvidenceStore(self.temp.name)
        restored = reopened.read_action_evidence(
            operation_id="a" * 32,
            evidence_id=saved["evidence_id"],
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            action_id="b" * 32,
            action_digest="d" * 64,
        )
        self.assertEqual(restored, self.content)
        metadata = reopened.get_metadata(
            operation_id="a" * 32,
            evidence_id=saved["evidence_id"],
        )
        self.assertEqual(metadata["action"], "launch_application")
        self.assertEqual(metadata["parameters_sha256"], "a" * 64)
        self.assertIs(metadata["postcondition_matched"], True)
        self.assertEqual(metadata["dispatched_at"], self.dispatched_at)

    def test_action_evidence_rejects_operation_or_action_identity_mismatch(self):
        saved = self.store.store_action_evidence(
            operation_id="a" * 32,
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            action_id="b" * 32,
            action_digest="d" * 64,
            attestation=self.attestation,
            dispatched_at=self.dispatched_at,
            content=self.content,
        )
        with self.assertRaises(OperationEvidenceConflict):
            self.store.read_action_evidence(
                operation_id="a" * 32,
                evidence_id=saved["evidence_id"],
                operation_digest="e" * 64,
                request_id="request-1",
                conversation_id="conversation-1",
                action_id="b" * 32,
                action_digest="d" * 64,
            )

    def test_operation_evidence_binds_exact_success_condition_set(self):
        saved = self.store.store_operation_evidence(
            operation_id="a" * 32,
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            verifier_id="macos.operation_state.v1",
            source_adapter_id="macos.accessibility",
            capability_id="ui.accessibility",
            capability_operation="verify_application_state",
            target_kind="application",
            target_id="Calculator",
            source_evidence_ref="operation-source-1",
            observed_at=datetime.now(timezone.utc).isoformat(),
            completeness="complete",
            trust_class="local_source_untrusted_content",
            content_type="application/json",
            success_conditions=["application_running"],
            content=self.content,
        )
        restored = self.store.read_operation_evidence(
            operation_id="a" * 32,
            evidence_id=saved["evidence_id"],
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            success_conditions=["application_running"],
        )
        self.assertEqual(restored, self.content)
        with self.assertRaises(OperationEvidenceConflict):
            self.store.read_operation_evidence(
                operation_id="a" * 32,
                evidence_id=saved["evidence_id"],
                operation_digest="c" * 64,
                request_id="request-1",
                conversation_id="conversation-1",
                success_conditions=["application_focused"],
            )

    def test_modified_durable_bytes_fail_read_time_digest_verification(self):
        saved = self.store.store_action_evidence(
            operation_id="a" * 32,
            operation_digest="c" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            action_id="b" * 32,
            action_digest="d" * 64,
            attestation=self.attestation,
            dispatched_at=self.dispatched_at,
            content=self.content,
        )
        record_path = (
            self.store.operations_path
            / ("a" * 32)
            / (saved["evidence_id"] + ".json")
        )
        import json
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["content_base64"] = "e30="
        record_path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(OperationEvidenceConflict):
            self.store.read_action_evidence(
                operation_id="a" * 32,
                evidence_id=saved["evidence_id"],
                operation_digest="c" * 64,
                request_id="request-1",
                conversation_id="conversation-1",
                action_id="b" * 32,
                action_digest="d" * 64,
            )

    def test_incomplete_or_untrusted_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.store_action_evidence(
                operation_id="a" * 32,
                operation_digest="c" * 64,
                request_id="request-1",
                conversation_id="conversation-1",
                action_id="b" * 32,
                action_digest="d" * 64,
                attestation=ActionOutcomeAttestation(
                    request_id=self.attestation.request_id,
                    execution_id=self.attestation.execution_id,
                    action=self.attestation.action,
                    target_kind=self.attestation.target_kind,
                    target_id=self.attestation.target_id,
                    parameters_sha256=self.attestation.parameters_sha256,
                    source_adapter_id=self.attestation.source_adapter_id,
                    capability_id=self.attestation.capability_id,
                    operation=self.attestation.operation,
                    evidence_ref=self.attestation.evidence_ref,
                    evidence_sha256=self.attestation.evidence_sha256,
                    observed_at=self.attestation.observed_at,
                    completeness="partial",
                    trust_class=self.attestation.trust_class,
                    postcondition_id=self.attestation.postcondition_id,
                    postcondition_matched=True,
                ),
                dispatched_at=self.dispatched_at,
                content=self.content,
            )


if __name__ == "__main__":
    unittest.main()
