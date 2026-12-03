import json
import multiprocessing
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.workspace_operation_store import (
    WorkspaceOperationError,
    WorkspaceOperationStore,
)


def _claim_workspace_operation_in_process(storage_path, operation_id, digest, barrier, results):
    store = WorkspaceOperationStore(Path(storage_path))
    barrier.wait(timeout=10)
    try:
        store.claim_for_execution(
            operation_id, expected_digest=digest, request_id="request-1",
            session_id="b" * 32, conversation_id="c" * 32,
            workspace_id="d" * 32, policy_fingerprint="a" * 64,
        )
        results.put("claimed")
    except WorkspaceOperationError:
        results.put("rejected")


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

    def test_digest_verification_rejects_non_object_envelopes(self):
        self.assertFalse(WorkspaceOperationStore.verify_digest([], "a" * 64))

    def test_persisted_record_rejects_non_string_approval_id(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-invalid-approval-id",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["approval_id"] = 123
        path.write_text(json.dumps(persisted), encoding="utf-8")
        with self.assertRaises(WorkspaceOperationError):
            self.store.get(record["operation_id"])

    def test_persisted_record_rejects_boolean_outer_schema_version(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-bool-schema",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["schema_version"] = True
        path.write_text(json.dumps(persisted), encoding="utf-8")
        with self.assertRaises(WorkspaceOperationError):
            self.store.get(record["operation_id"])

    def test_persisted_record_rejects_boolean_envelope_schema_version(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-bool-envelope-schema",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["envelope"]["schema_version"] = True
        persisted["operation_digest"] = WorkspaceOperationStore._digest(
            persisted["envelope"],
        )
        path.write_text(json.dumps(persisted), encoding="utf-8")
        with self.assertRaises(WorkspaceOperationError):
            self.store.get(record["operation_id"])

    def test_persisted_record_rejects_non_object_envelope(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-invalid-envelope",
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["envelope"] = []
        path.write_text(json.dumps(persisted), encoding="utf-8")
        with self.assertRaises(WorkspaceOperationError):
            self.store.get(record["operation_id"])

    def test_each_workspace_action_accepts_only_its_canonical_parameters(self):
        actions = (
            ("create_file", {"path": "new.py", "content": "print('ok')"}),
            ("write_file", {"path": "new.py", "content": "print('ok')", "expected_prior_sha256": "a" * 64}),
            ("delete_file", {"path": "old.py"}),
            ("move_file", {"source": "old.py", "destination": "new.py"}),
            ("create_directory", {"path": "new_dir"}),
        )
        for name, parameters in actions:
            with self.subTest(action=name):
                envelope, _ = WorkspaceOperationStore.build_envelope(
                    proposal={"intent": "Apply bounded change", "deadline_seconds": 60,
                              "actions": [{"name": name, "parameters": parameters}]},
                    request_id="request-1", session_id="b" * 32, conversation_id="c" * 32,
                    provider_id="provider", model_id="model", workspace_id="d" * 32,
                    policy_fingerprint="a" * 64,
                )
                self.assertEqual(envelope["actions"][0]["parameters"], parameters)

    def test_action_specific_missing_extra_and_malformed_parameters_are_rejected(self):
        invalid_actions = (
            ("create_file", {"path": "new.py"}),
            ("write_file", {"path": "new.py", "content": "x", "unexpected": True}),
            ("delete_file", {"path": "old.py", "content": "not allowed"}),
            ("move_file", {"source": "old.py"}),
            ("create_directory", {"path": "new_dir", "source": "old.py"}),
            ("create_file", {"path": "new.py", "content": 123}),
            ("write_file", {"path": "new.py", "content": "x", "expected_prior_sha256": "A" * 64}),
        )
        for name, parameters in invalid_actions:
            with self.subTest(action=name, parameters=parameters), self.assertRaises(WorkspaceOperationError):
                WorkspaceOperationStore.build_envelope(
                    proposal={"intent": "Reject malformed parameters", "deadline_seconds": 60,
                              "actions": [{"name": name, "parameters": parameters}]},
                    request_id="request-1", session_id="b" * 32, conversation_id="c" * 32,
                    provider_id="provider", model_id="model", workspace_id="d" * 32,
                    policy_fingerprint="a" * 64,
                )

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
        persisted_path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(persisted_path.read_text(encoding="utf-8"))
        persisted["execution_lease_expires_at"] = (
            datetime.now(UTC) - timedelta(seconds=1)
        ).isoformat()
        persisted_path.write_text(json.dumps(persisted), encoding="utf-8")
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
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        with self.assertRaises(WorkspaceOperationError):
            self.store.finish_execution(
                record["operation_id"], expected_digest="0" * 64,
                execution_lease_id=claimed["execution_lease_id"],
                result_code="workspace_action_succeeded",
            )
        finished = self.store.finish_execution(
            record["operation_id"], expected_digest=self.digest,
            execution_lease_id=claimed["execution_lease_id"],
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
        persisted.pop("execution_lease_id")
        persisted.pop("execution_lease_expires_at")
        path.write_text(json.dumps(persisted), encoding="utf-8")
        restored = self.store.get(record["operation_id"])
        self.assertEqual(restored["status"], "awaiting_user_approval")
        self.assertIsNone(restored["execution_claimed_at"])
        self.assertIsNone(restored["execution_finished_at"])
        self.assertIsNone(restored["execution_result_code"])


    def test_execution_owner_can_mark_unknown_with_live_lease(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-owner-unknown",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        unknown = self.store.mark_execution_outcome_unknown(
            record["operation_id"], expected_digest=self.digest,
            execution_lease_id=claimed["execution_lease_id"],
        )
        self.assertEqual(unknown["status"], "outcome_unknown")
        self.assertNotIn("execution_lease_id", unknown)

    def test_legacy_executing_record_without_lease_is_recovered_as_unknown(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-legacy-executing",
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
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted.pop("execution_lease_id")
        persisted.pop("execution_lease_expires_at")
        path.write_text(json.dumps(persisted), encoding="utf-8")
        self.assertEqual(self.store.recover_interrupted_executions(), 1)
        self.assertEqual(
            self.store.get(record["operation_id"])["status"], "outcome_unknown",
        )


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


    def test_concurrent_processes_cannot_claim_the_same_approved_operation(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-multiprocess",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        context = multiprocessing.get_context("spawn")
        barrier = context.Barrier(2)
        results = context.Queue()
        workers = [
            context.Process(
                target=_claim_workspace_operation_in_process,
                args=(
                    self.temp.name, record["operation_id"], self.digest,
                    barrier, results,
                ),
            )
            for _ in range(2)
        ]
        for worker in workers:
            worker.start()
        outcomes = [results.get(timeout=15) for _ in workers]
        for worker in workers:
            worker.join(timeout=15)
        self.assertTrue(all(worker.exitcode == 0 for worker in workers))
        self.assertEqual(sorted(outcomes), ["claimed", "rejected"])


    def test_active_execution_lease_is_not_recovered(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-active-lease",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        self.assertEqual(len(claimed["execution_lease_id"]), 64)
        public_record = self.store.get(record["operation_id"])
        self.assertNotIn("execution_lease_id", public_record)
        listed = self.store.list_for_conversation("c" * 32)
        self.assertNotIn("execution_lease_id", listed[0])
        self.assertEqual(self.store.recover_interrupted_executions(), 0)
        self.assertEqual(public_record["status"], "executing")

    def test_expired_lease_is_recovered_and_stale_worker_cannot_finish(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-expired-lease",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=self.digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=self.digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="a" * 64,
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["execution_lease_expires_at"] = (
            datetime.now(UTC) - timedelta(seconds=1)
        ).isoformat()
        path.write_text(json.dumps(persisted), encoding="utf-8")
        self.assertEqual(self.store.recover_interrupted_executions(), 1)
        with self.assertRaises(WorkspaceOperationError):
            self.store.finish_execution(
                record["operation_id"], expected_digest=self.digest,
                execution_lease_id=claimed["execution_lease_id"],
                result_code="workspace_action_succeeded",
            )


    def test_recovery_isolates_corrupt_record_and_recovers_other_expired_claims(self):
        record = self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-isolated-recovery",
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
        valid_path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(valid_path.read_text(encoding="utf-8"))
        persisted["execution_lease_expires_at"] = (
            datetime.now(UTC) - timedelta(seconds=1)
        ).isoformat()
        valid_path.write_text(json.dumps(persisted), encoding="utf-8")

        corrupt_path = Path(self.temp.name) / f"{'0' * 32}.json"
        corrupt_bytes = b"{not valid json"
        corrupt_path.write_bytes(corrupt_bytes)

        self.assertEqual(self.store.recover_interrupted_executions(), 1)
        self.assertEqual(self.store.get(record["operation_id"])["status"], "outcome_unknown")
        self.assertEqual(corrupt_path.read_bytes(), corrupt_bytes)

    def test_recovery_continues_after_one_candidate_persistence_failure(self):
        operation_ids = []
        for index in range(2):
            envelope, digest = WorkspaceOperationStore.build_envelope(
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
            record = self.store.create(
                envelope=envelope,
                digest=digest,
                idempotency_key=f"tool-recovery-write-failure-{index}",
            )
            self.store.decide(
                record["operation_id"],
                approval_id=record["approval_id"],
                expected_digest=self.digest,
                request_id="request-1",
                conversation_id="c" * 32,
                decision="approved",
            )
            self.store.claim_for_execution(
                record["operation_id"],
                expected_digest=self.digest,
                request_id="request-1",
                session_id="b" * 32,
                conversation_id="c" * 32,
                workspace_id="d" * 32,
                policy_fingerprint="a" * 64,
            )
            path = Path(self.temp.name) / f"{record['operation_id']}.json"
            persisted = json.loads(path.read_text(encoding="utf-8"))
            persisted["execution_lease_expires_at"] = (
                datetime.now(UTC) - timedelta(seconds=1)
            ).isoformat()
            path.write_text(json.dumps(persisted), encoding="utf-8")
            operation_ids.append(record["operation_id"])

        original_write = self.store._write
        write_attempts = 0

        def fail_first_persistence(record):
            nonlocal write_attempts
            write_attempts += 1
            if write_attempts == 1:
                raise OSError("simulated recovery persistence failure")
            original_write(record)

        with patch.object(self.store, "_write", side_effect=fail_first_persistence):
            self.assertEqual(self.store.recover_interrupted_executions(), 1)

        statuses = [
            self.store.get(operation_id)["status"]
            for operation_id in operation_ids
        ]
        self.assertCountEqual(statuses, ["executing", "outcome_unknown"])
        self.assertEqual(self.store.recover_interrupted_executions(), 1)
        self.assertTrue(all(
            self.store.get(operation_id)["status"] == "outcome_unknown"
            for operation_id in operation_ids
        ))

    def _build_test_operation(self, *, target="tests/test_workspace.py", deadline=60):
        return WorkspaceOperationStore.build_test_envelope(
            target=target,
            target_sha256="b" * 64,
            deadline_seconds=deadline,
            request_id="request-1",
            session_id="b" * 32,
            conversation_id="c" * 32,
            provider_id="provider",
            model_id="model",
            workspace_id="d" * 32,
            policy_fingerprint="e" * 64,
        )

    def test_test_operation_digest_binds_fixed_profile_target_hash_and_deadline(self):
        envelope, digest = self._build_test_operation()
        self.assertEqual(envelope["operation_kind"], "workspace_tests")
        self.assertEqual(envelope["test_plan"], {
            "profile": "python_pytest",
            "target": "tests/test_workspace.py",
            "target_sha256": "b" * 64,
        })
        self.assertEqual(envelope["actions"], [])
        self.assertTrue(WorkspaceOperationStore.verify_digest(envelope, digest))
        changed = dict(envelope)
        changed["test_plan"] = dict(envelope["test_plan"], target_sha256="c" * 64)
        self.assertFalse(WorkspaceOperationStore.verify_digest(changed, digest))

    def test_test_operation_rejects_non_test_paths_and_unbounded_deadlines(self):
        for target in ("../test_escape.py", "/tmp/test_escape.py", "tests/conftest.py",
                       "tests/not_a_test.py", "--option/test_escape.py", "tests\\test_escape.py"):
            with self.subTest(target=target), self.assertRaises(WorkspaceOperationError):
                self._build_test_operation(target=target)
        with self.assertRaises(WorkspaceOperationError):
            self._build_test_operation(deadline=301)

    def test_test_execution_lease_never_outlives_approved_operation_expiry(self):
        envelope, digest = self._build_test_operation(deadline=60)
        record = self.store.create(
            envelope=envelope, digest=digest, idempotency_key="test-operation-lease",
        )
        approved = self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="e" * 64,
        )
        lease_expiry = datetime.fromisoformat(claimed["execution_lease_expires_at"])
        operation_expiry = datetime.fromisoformat(approved["expires_at"])
        self.assertLessEqual(lease_expiry, operation_expiry)

    def test_test_operation_accepts_only_test_terminal_result_codes(self):
        envelope, digest = self._build_test_operation()
        record = self.store.create(
            envelope=envelope, digest=digest, idempotency_key="test-operation-result",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        claimed = self.store.claim_for_execution(
            record["operation_id"], expected_digest=digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="e" * 64,
        )
        with self.assertRaises(WorkspaceOperationError):
            self.store.finish_execution(
                record["operation_id"], expected_digest=digest,
                execution_lease_id=claimed["execution_lease_id"],
                result_code="workspace_action_succeeded",
            )
        finished = self.store.finish_execution(
            record["operation_id"], expected_digest=digest,
            execution_lease_id=claimed["execution_lease_id"],
            result_code="workspace_tests_succeeded",
        )
        self.assertEqual(finished["status"], "succeeded")

    def test_interrupted_test_operation_recovers_with_test_unknown_result_code(self):
        envelope, digest = self._build_test_operation()
        record = self.store.create(
            envelope=envelope, digest=digest, idempotency_key="test-operation-recovery",
        )
        self.store.decide(
            record["operation_id"], approval_id=record["approval_id"],
            expected_digest=digest, request_id="request-1",
            conversation_id="c" * 32, decision="approved",
        )
        self.store.claim_for_execution(
            record["operation_id"], expected_digest=digest,
            request_id="request-1", session_id="b" * 32,
            conversation_id="c" * 32, workspace_id="d" * 32,
            policy_fingerprint="e" * 64,
        )
        path = Path(self.temp.name) / f"{record['operation_id']}.json"
        persisted = json.loads(path.read_text(encoding="utf-8"))
        persisted["execution_lease_expires_at"] = (
            datetime.now(UTC) - timedelta(seconds=1)
        ).isoformat()
        path.write_text(json.dumps(persisted), encoding="utf-8")
        self.assertEqual(self.store.recover_interrupted_executions(), 1)
        recovered = self.store.get(record["operation_id"])
        self.assertEqual(recovered["status"], "outcome_unknown")
        self.assertEqual(
            recovered["execution_result_code"], "workspace_tests_outcome_unknown",
        )

    def test_ledger_transactions_create_a_regular_cross_process_lock_file(self):
        self.store.create(
            envelope=self.envelope, digest=self.digest, idempotency_key="tool-lock-file",
        )
        lock_path = Path(self.temp.name) / ".workspace-operation-store.lock"
        self.assertTrue(lock_path.is_file())
        self.assertFalse(lock_path.is_symlink())


if __name__ == "__main__":
    unittest.main()
