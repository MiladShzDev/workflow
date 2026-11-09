import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.approval_store import ApprovalConflict, ComputerUseApprovalStore
from agent.computer_use.operation_models import ComputerUseOperation


def make_operation(policy_version="policy-v1"):
    proposal = {
        "intent": {"goal": "Create one file", "success_conditions": ["File exists"]},
        "scope": {
            "application_targets": ["com.example.editor"], "allowed_paths": ["src/main.py"],
            "allowed_effects": ["create_file"], "allowed_action_types": ["TYPE_TEXT"],
            "max_action_count": 4, "deadline_seconds": 120,
        },
        "content_bindings": [],
        "visual_observation": {"local_capture_allowed": False, "remote_provider_disclosure_allowed": False},
    }
    return ComputerUseOperation.from_proposal(
        proposal, request_id="request-1", conversation_id="conversation-1",
        provider_id="provider-local", model_id="model.gguf",
        workspace_root_id="workspace-1", policy_version=policy_version,
    )


class ComputerUseOperationStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseApprovalStore(self.temp.name, ttl_seconds=60)
        self.operation = make_operation()

    def tearDown(self):
        self.temp.cleanup()

    def create(self, key="turn-1-operation-1"):
        return self.store.create_operation(self.operation, idempotency_key=key)

    def test_operation_namespace_isolated_and_durable_across_store_instances(self):
        record = self.create()
        path = Path(self.temp.name) / "operations" / f"{self.operation.operation_id}.json"
        self.assertTrue(path.is_file())
        self.assertFalse((Path(self.temp.name) / f"{self.operation.operation_id}.json").exists())
        reopened = ComputerUseApprovalStore(self.temp.name).get_operation(self.operation.operation_id)
        self.assertEqual(reopened["approval_id"], record["approval_id"])
        self.assertEqual(reopened["status"], "awaiting_user_approval")

    def test_idempotency_is_bound_to_exact_envelope(self):
        first = self.create("same-key")
        repeated_operation = make_operation()
        repeated = self.store.create_operation(repeated_operation, idempotency_key="same-key")
        self.assertEqual(first["operation_id"], repeated["operation_id"])
        changed = make_operation(policy_version="policy-v2")
        with self.assertRaises(ApprovalConflict):
            self.store.create_operation(changed, idempotency_key="same-key")

    def test_decision_requires_exact_approval_operation_digest_and_request_binding(self):
        record = self.create()
        approved = self.store.decide_operation(
            self.operation.operation_id, approval_id=record["approval_id"], decision="approved",
            expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1",
        )
        self.assertEqual(approved["status"], "approved")
        repeated = self.store.decide_operation(
            self.operation.operation_id, approval_id=record["approval_id"], decision="approved",
            expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1",
        )
        self.assertEqual(repeated["status"], "approved")
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                self.operation.operation_id, approval_id=record["approval_id"], decision="rejected",
                expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1",
            )

    def test_wrong_digest_or_identity_cannot_approve(self):
        record = self.create()
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                self.operation.operation_id, approval_id=record["approval_id"], decision="approved",
                expected_digest="0" * 64, request_id="request-1", conversation_id="conversation-1",
            )

    def test_decision_rejects_non_opaque_operation_id_before_lookup(self):
        with self.assertRaisesRegex(ValueError, "invalid operation_id"):
            self.store.decide_operation(
                "../outside", approval_id="a" * 32, decision="approved",
                expected_digest="0" * 64, request_id="request-1", conversation_id="conversation-1",
            )

    def test_expiry_prevents_late_approval(self):
        record = self.create()
        from agent.computer_use import approval_store as module
        future = module._now() + timedelta(minutes=2)
        with patch("agent.computer_use.approval_store._now", return_value=future):
            with self.assertRaises(ApprovalConflict):
                self.store.decide_operation(
                    self.operation.operation_id, approval_id=record["approval_id"], decision="approved",
                    expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1",
                )
        self.assertEqual(self.store.get_operation(self.operation.operation_id)["status"], "expired")

    def test_restart_recovers_inflight_operation_as_unknown(self):
        self.create("recovery")
        path = Path(self.temp.name) / "operations" / f"{self.operation.operation_id}.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["status"] = "executing"
        raw["decision_at"] = "2026-11-09T00:00:00+00:00"
        self.store._write_operation(raw)
        self.assertEqual(self.store.recover_interrupted_operations(), 1)
        recovered = self.store.get_operation(self.operation.operation_id)
        self.assertEqual(recovered["status"], "unknown")
        self.assertEqual(recovered["recovery_code"], "interrupted_by_restart")
        self.assertEqual(self.store.recover_interrupted_operations(), 0)

    def test_legacy_action_record_remains_separate(self):
        legacy = self.store.create(
            request_id="request-1", conversation_id="conversation-1", provider_id="provider-local",
            model_id="model.gguf", action="click", parameters={"x": 1, "y": 2},
            timeout_seconds=10, destructive=False, idempotency_key="legacy",
        )
        operation = self.create("new-operation")
        self.assertIsNotNone(self.store.get(legacy["proposal_id"]))
        self.assertIsNotNone(self.store.get_operation(operation["operation_id"]))
        self.assertNotEqual(legacy["proposal_id"], operation["operation_id"])


if __name__ == "__main__":
    unittest.main()
