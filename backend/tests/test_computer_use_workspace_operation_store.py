import json
import tempfile
import unittest
from pathlib import Path

from agent.computer_use.workspace_operation_store import (
    WorkspaceOperationError,
    WorkspaceOperationStore,
)


class WorkspaceOperationStoreContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = WorkspaceOperationStore(Path(self.temp.name))
        self.envelope, self.digest = WorkspaceOperationStore.build_envelope(
            proposal={
                "intent": "Create a source file",
                "deadline_seconds": 60,
                "actions": [{
                    "name": "create_file",
                    "parameters": {"path": "src/new.py", "content": "print('ok')"},
                }],
            },
            request_id="request-1",
            session_id="b" * 32,
            conversation_id="c" * 32,
            provider_id="provider",
            model_id="model",
            workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_proposal_is_digest_bound_and_starts_pending(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-1",
        )
        self.assertEqual(record["status"], "awaiting_user_approval")
        self.assertTrue(WorkspaceOperationStore.verify_digest(record["envelope"], self.digest))

    def test_shell_action_and_path_traversal_are_rejected(self):
        proposals = (
            {
                "intent": "shell", "deadline_seconds": 30,
                "actions": [{"name": "command", "parameters": {"command": "echo unsafe"}}],
            },
            {
                "intent": "escape", "deadline_seconds": 30,
                "actions": [{"name": "write_file", "parameters": {"path": "../outside", "content": "x"}}],
            },
        )
        for proposal in proposals:
            with self.subTest(proposal=proposal), self.assertRaises(WorkspaceOperationError):
                WorkspaceOperationStore.build_envelope(
                    proposal=proposal, request_id="request-1", session_id="b" * 32,
                    conversation_id="c" * 32, provider_id="provider", model_id="model",
                    workspace_id="d" * 32, policy_fingerprint="a" * 64,
                )

    def test_separate_approval_requires_exact_digest_and_binding(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-1",
        )
        approved = self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        self.assertEqual(approved["status"], "approved")
        with self.assertRaises(WorkspaceOperationError):
            self.store.decide(
                record["operation_id"], approval_id=record["approval_id"],
                expected_digest="e" * 64, request_id="request-1",
                conversation_id="c" * 32, decision="approved",
            )


    def test_approved_operation_can_be_claimed_only_once(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-claim",
        )
        approved = self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        self.assertEqual(approved["status"], "approved")
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        self.assertEqual(claimed["status"], "executing")
        with self.assertRaises(WorkspaceOperationError):
            self.store.claim_for_execution(
                record["operation_id"], expected_digest=self.digest,
                request_id="request-1", session_id="b" * 32,
                conversation_id="c" * 32, workspace_id="d" * 32,
                policy_fingerprint="a" * 64,
            )

    def test_policy_or_identity_drift_rejects_claim(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-stale",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        with self.assertRaises(WorkspaceOperationError):
            self.store.claim_for_execution(
                record["operation_id"], expected_digest=self.digest,
                request_id="request-1", session_id="b" * 32,
                conversation_id="c" * 32, workspace_id="d" * 32,
                policy_fingerprint="f" * 64,
            )

    def test_interrupted_claim_becomes_unknown_and_is_never_replayed(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-recovery",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        recovered = self.store.recover_interrupted_executions()
        self.assertEqual(recovered, 1)
        current = self.store.get(record["operation_id"])
        self.assertEqual(current["status"], "outcome_unknown")
        with self.assertRaises(WorkspaceOperationError):
            self.store.claim_for_execution(
                record["operation_id"], expected_digest=self.digest,
                request_id="request-1", session_id="b" * 32,
                conversation_id="c" * 32, workspace_id="d" * 32,
                policy_fingerprint="a" * 64,
            )

    def test_known_result_requires_exact_active_claim_and_digest(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-result",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        with self.assertRaises(WorkspaceOperationError):
            self.store.finish_execution(
                record["operation_id"], expected_digest="0" * 64,
                result_code="workspace_action_succeeded",
            )
        finished = self.store.finish_execution(
            record["operation_id"], expected_digest=self.digest,
            result_code="workspace_action_succeeded",
        )
        self.assertEqual(finished["status"], "succeeded")


    def test_legacy_approval_record_remains_readable_after_execution_metadata_extension(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-legacy",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted.pop("execution_claimed_at")
        persisted.pop("execution_finished_at")
        persisted.pop("execution_result_code")
        path.write_text(json.dumps(persisted), encoding="utf-8")
        restored = self.store.get(record["operation_id"])
        self.assertEqual(restored["status"], "awaiting_user_approval")
        self.assertIsNone(restored["execution_claimed_at"])
        self.assertIsNone(restored["execution_finished_at"])
        self.assertIsNone(restored["execution_result_code"])


    def test_persisted_terminal_state_requires_matching_result_evidence(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-corrupt-state",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["status"] = "succeeded"
        persisted["execution_claimed_at"] = "2026-12-02T00:00:00+00:00"
        persisted["execution_finished_at"] = "2026-12-02T00:00:01+00:00"
        persisted["execution_result_code"] = "workspace_action_outcome_unknown"
        path.write_text(json.dumps(persisted), encoding="utf-8")
        with self.assertRaises(WorkspaceOperationError):
            self.store.get(record["operation_id"])


if __name__ == "__main__":
    unittest.main()
