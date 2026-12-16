import tempfile
import unittest
from datetime import timedelta
from unittest.mock import patch

from agent.computer_use.approval_store import ApprovalConflict, ComputerUseApprovalStore


class ComputerUseApprovalExecutionClaimTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseApprovalStore(self.temp.name, ttl_seconds=60)
        self.proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="click",
            parameters={"x": 10, "y": 20},
            timeout_seconds=15,
            destructive=False,
            idempotency_key="request-1-action-1",
        )
        self.store.decide(
            self.proposal["proposal_id"],
            decision="approved",
            expected_digest=self.proposal["digest"],
        )

    def tearDown(self):
        self.temp.cleanup()

    def _claim(self, **overrides):
        identity = {
            "expected_digest": self.proposal["digest"],
            "request_id": "request-1",
            "conversation_id": "a" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
        }
        identity.update(overrides)
        return self.store.claim_for_execution(self.proposal["proposal_id"], **identity)

    def test_approved_proposal_can_be_claimed_only_once(self):
        claim = self._claim()
        self.assertEqual(claim["status"], "executing")
        self.assertEqual(len(claim["execution_id"]), 32)
        self.assertNotIn("execution_id", self.store.get(self.proposal["proposal_id"]))
        with self.assertRaises(ApprovalConflict):
            self._claim()

    def test_claim_rechecks_digest_and_all_bound_identities(self):
        mismatches = (
            {"expected_digest": "0" * 64},
            {"request_id": "another-request"},
            {"conversation_id": "b" * 32},
            {"provider_id": "another-provider"},
            {"model_id": "another-model"},
        )
        for mismatch in mismatches:
            with self.subTest(mismatch=mismatch):
                with self.assertRaises(ApprovalConflict):
                    self._claim(**mismatch)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")

    def test_claim_requires_approval(self):
        pending = self.store.create(
            request_id="request-2",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="click",
            parameters={"x": 1, "y": 2},
            timeout_seconds=15,
            destructive=False,
            idempotency_key="request-2-action-1",
        )
        with self.assertRaises(ApprovalConflict):
            self.store.claim_for_execution(
                pending["proposal_id"],
                expected_digest=pending["digest"],
                request_id="request-2",
                conversation_id="a" * 32,
                provider_id="provider-1",
                model_id="model-1",
            )

    def test_finish_requires_matching_claim_and_is_idempotent(self):
        claim = self._claim()
        with self.assertRaises(ApprovalConflict):
            self.store.finish_execution(
                self.proposal["proposal_id"],
                execution_id="0" * 32,
                outcome="succeeded",
            )
        first = self.store.finish_execution(
            self.proposal["proposal_id"],
            execution_id=claim["execution_id"],
            outcome="succeeded",
            result_code="action_completed",
        )
        retry = self.store.finish_execution(
            self.proposal["proposal_id"],
            execution_id=claim["execution_id"],
            outcome="succeeded",
            result_code="action_completed",
        )
        self.assertEqual(first["status"], "succeeded")
        self.assertEqual(retry["status"], "succeeded")
        with self.assertRaises(ApprovalConflict):
            self.store.finish_execution(
                self.proposal["proposal_id"],
                execution_id=claim["execution_id"],
                outcome="failed",
            )

    def test_restart_recovery_marks_execution_unknown_without_replay(self):
        self._claim()
        restored = ComputerUseApprovalStore(self.temp.name)
        self.assertEqual(restored.recover_interrupted_executions(), 1)
        record = restored.get(self.proposal["proposal_id"])
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(record["execution_result_code"], "interrupted_by_restart")
        self.assertEqual(restored.recover_interrupted_executions(), 0)
        with self.assertRaises(ApprovalConflict):
            restored.claim_for_execution(
                self.proposal["proposal_id"],
                expected_digest=self.proposal["digest"],
                request_id="request-1",
                conversation_id="a" * 32,
                provider_id="provider-1",
                model_id="model-1",
            )

    def test_approved_proposal_expires_before_claim(self):
        from agent.computer_use import approval_store as module

        future = module._now() + timedelta(minutes=10)
        with patch("agent.computer_use.approval_store._now", return_value=future):
            with self.assertRaises(ApprovalConflict):
                self._claim()
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "expired")


if __name__ == "__main__":
    unittest.main()
