import tempfile
import unittest
from datetime import timedelta
from unittest.mock import patch
from pathlib import Path

from agent.computer_use.approval_store import (
    ApprovalConflict,
    ComputerUseApprovalStore,
)


class ComputerUseApprovalStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseApprovalStore(self.temp.name, ttl_seconds=60)

    def tearDown(self):
        self.temp.cleanup()

    def _create(self, **overrides):
        values = {
            "request_id": "request-1",
            "conversation_id": "a" * 32,
            "provider_id": "provider-local",
            "model_id": "model.gguf",
            "action": "click",
            "parameters": {"x": 10, "y": 20},
            "timeout_seconds": 30,
            "destructive": False,
            "idempotency_key": "turn-1-action-1",
        }
        values.update(overrides)
        return self.store.create(**values)

    def test_create_persists_pending_action_and_digest(self):
        created = self._create()
        restored = ComputerUseApprovalStore(self.temp.name).get(created["proposal_id"])
        self.assertEqual(restored["status"], "pending_approval")
        self.assertEqual(restored["digest"], created["digest"])
        self.assertEqual(restored["parameters"], {"x": 10, "y": 20})

    def test_same_idempotency_key_and_digest_returns_same_proposal(self):
        first = self._create()
        second = self._create()
        self.assertEqual(first["proposal_id"], second["proposal_id"])

    def test_idempotency_key_cannot_be_reused_for_changed_action(self):
        self._create()
        with self.assertRaises(ApprovalConflict):
            self._create(parameters={"x": 11, "y": 20})

    def test_reject_active_duplicate_prevents_repeated_launch_proposal(self):
        first = self._create(
            action="launch_application",
            parameters={"application": "TextEdit"},
            reject_active_duplicate=True,
        )
        with self.assertRaisesRegex(ApprovalConflict, "already has an active or completed"):
            self._create(
                action="launch_application",
                parameters={"application": "TextEdit"},
                idempotency_key="turn-1-action-2",
                reject_active_duplicate=True,
            )
        # A rejected proposal is a terminal user decision and may be retried
        # with a new idempotency key; pending/approved/completed proposals may not.
        self.store.decide(
            first["proposal_id"],
            decision="rejected",
            expected_digest=first["digest"],
        )
        retried = self._create(
            action="launch_application",
            parameters={"application": "TextEdit"},
            idempotency_key="turn-1-action-3",
            reject_active_duplicate=True,
        )
        self.assertNotEqual(first["proposal_id"], retried["proposal_id"])

    def test_expired_launch_proposal_does_not_block_a_new_attempt(self):
        first = self._create(
            action="launch_application",
            parameters={"application": "TextEdit"},
            reject_active_duplicate=True,
        )
        from agent.computer_use import approval_store as module
        future = module._now() + timedelta(minutes=2)
        with patch("agent.computer_use.approval_store._now", return_value=future):
            retried = self._create(
                action="launch_application",
                parameters={"application": "TextEdit"},
                idempotency_key="retry-after-expiry",
                reject_active_duplicate=True,
            )
        self.assertNotEqual(first["proposal_id"], retried["proposal_id"])
        self.assertEqual(
            self.store.get(first["proposal_id"])["status"],
            "expired",
        )

    def test_approval_is_bound_to_exact_digest_and_idempotent(self):
        proposal = self._create()
        approved = self.store.decide(
            proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"]
        )
        retried = self.store.decide(
            proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"]
        )
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(retried["status"], "approved")

    def test_changed_digest_is_rejected(self):
        proposal = self._create()
        with self.assertRaises(ApprovalConflict):
            self.store.decide(proposal["proposal_id"], decision="approved", expected_digest="0" * 64)

    def test_conflicting_second_decision_is_rejected(self):
        proposal = self._create()
        self.store.decide(proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"])
        with self.assertRaises(ApprovalConflict):
            self.store.decide(proposal["proposal_id"], decision="rejected", expected_digest=proposal["digest"])

    def test_rejected_action_does_not_approve_next_action(self):
        first = self._create(idempotency_key="first")
        second = self._create(idempotency_key="second", parameters={"x": 50, "y": 60})
        self.store.decide(first["proposal_id"], decision="rejected", expected_digest=first["digest"])
        self.assertEqual(self.store.get(second["proposal_id"])["status"], "pending_approval")

    def test_non_json_values_are_rejected(self):
        with self.assertRaises((TypeError, ValueError)):
            self._create(parameters={"bad": object()})

    def test_expired_proposal_is_persisted_as_expired_and_cannot_be_approved(self):
        proposal = self._create()
        from agent.computer_use import approval_store as module
        future = module._now() + timedelta(minutes=10)
        with patch("agent.computer_use.approval_store._now", return_value=future):
            with self.assertRaises(ApprovalConflict):
                self.store.decide(proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"])
        restored = ComputerUseApprovalStore(self.temp.name).get(proposal["proposal_id"])
        self.assertEqual(restored["status"], "expired")

    def test_oversized_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            self._create(parameters={"text": "x" * (16 * 1024)})

    def test_public_record_hides_idempotency_key(self):
        proposal = self._create()
        self.assertNotIn("idempotency_key", proposal)


    def test_request_cancellation_invalidates_unconsumed_proposals(self):
        pending = self._create(idempotency_key="pending")
        approved = self._create(idempotency_key="approved")
        rejected = self._create(idempotency_key="rejected")
        other_request = self._create(request_id="request-2", idempotency_key="other")

        self.store.decide(approved["proposal_id"], decision="approved", expected_digest=approved["digest"])
        self.store.decide(rejected["proposal_id"], decision="rejected", expected_digest=rejected["digest"])

        self.assertEqual(self.store.cancel_unconsumed_for_request("request-1"), 2)
        self.assertEqual(self.store.get(pending["proposal_id"])["status"], "cancelled")
        self.assertEqual(self.store.get(approved["proposal_id"])["status"], "cancelled")
        self.assertEqual(self.store.get(rejected["proposal_id"])["status"], "rejected")
        self.assertEqual(self.store.get(other_request["proposal_id"])["status"], "pending_approval")

    def test_request_cancellation_is_idempotent(self):
        proposal = self._create()
        self.assertEqual(self.store.cancel_unconsumed_for_request("request-1"), 1)
        self.assertEqual(self.store.cancel_unconsumed_for_request("request-1"), 0)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "cancelled")

    def test_request_cancellation_rejects_invalid_identity(self):
        with self.assertRaises(ValueError):
            self.store.cancel_unconsumed_for_request(" ")


    def test_request_cancellation_fails_closed_on_corrupt_record_before_mutation(self):
        pending = self._create(idempotency_key="pending-before-corruption")
        (Path(self.temp.name) / "zz-corrupt.json").write_text("{", encoding="utf-8")

        with self.assertRaisesRegex(ApprovalConflict, "unreadable record"):
            self.store.cancel_unconsumed_for_request("request-1")

        self.assertEqual(self.store.get(pending["proposal_id"])["status"], "pending_approval")

    def test_execution_result_data_is_persisted_and_bound_to_execution(self):
        proposal = self._create()
        self.store.decide(
            proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"]
        )
        claim = self.store.claim_for_execution(
            proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-local",
            model_id="model.gguf",
        )
        result_data = {"message": "captured", "mime_type": "image/png"}
        finished = self.store.finish_execution(
            proposal["proposal_id"],
            execution_id=claim["execution_id"],
            outcome="succeeded",
            result_code="action_succeeded",
            result_data=result_data,
        )
        restored_store = ComputerUseApprovalStore(self.temp.name)
        restored = restored_store.get(proposal["proposal_id"])
        execution_status = restored_store.get_execution_status(proposal["proposal_id"])
        self.assertEqual(finished["execution_result_data"], result_data)
        self.assertEqual(restored["execution_result_data"], result_data)
        self.assertNotIn("execution_id", finished)
        self.assertNotIn("execution_id", restored)
        self.assertEqual(execution_status["execution_id"], claim["execution_id"])
        self.assertEqual(execution_status["execution_result_data"], result_data)
        self.assertEqual(restored["execution_result_code"], "action_succeeded")

    def test_execution_result_data_rejects_non_object_and_oversized_payload(self):
        proposal = self._create()
        self.store.decide(
            proposal["proposal_id"], decision="approved", expected_digest=proposal["digest"]
        )
        claim = self.store.claim_for_execution(
            proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-local",
            model_id="model.gguf",
        )
        with self.assertRaises(ValueError):
            self.store.finish_execution(
                proposal["proposal_id"], execution_id=claim["execution_id"],
                outcome="succeeded", result_data=["not", "an", "object"],
            )
        with self.assertRaises(ValueError):
            self.store.finish_execution(
                proposal["proposal_id"], execution_id=claim["execution_id"],
                outcome="succeeded", result_data={"payload": "x" * (9 * 1024 * 1024)},
            )


if __name__ == "__main__":
    unittest.main()
