import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.approval_store import ApprovalConflict, ComputerUseApprovalStore
from agent.computer_use.operation_models import (
    ComputerUseOperation,
    OperationValidationError,
)


def make_operation(policy_version="policy-v1"):
    proposal = {
        "intent": {"goal": "Create one file", "success_conditions": ["File exists"]},
        "scope": {
            "application_targets": ["com.example.editor"], "allowed_paths": ["src/main.py"],
            "allowed_effects": ["create_file"], "allowed_action_types": ["TYPE_TEXT"],
            "max_action_count": 4, "deadline_seconds": 120,
        },
        "action_plan": [{
            "action_type": "TYPE_TEXT",
            "target": {
                "kind": "semantic_element",
                "role": "AXTextField",
                "label": "Editor",
                "identifier": "editor",
            },
        }],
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
        with (
            patch("agent.computer_use.approval_store._now", return_value=future),
            self.assertRaises(ApprovalConflict),
        ):
            self.store.decide_operation(
                self.operation.operation_id, approval_id=record["approval_id"], decision="approved",
                expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1",
            )
        self.assertEqual(self.store.get_operation(self.operation.operation_id)["status"], "expired")

    def test_terminal_request_cancels_pending_and_approved_operations_only(self):
        self.create("terminal-pending")
        approved_operation = make_operation()
        approved = self.store.create_operation(
            approved_operation, idempotency_key="terminal-approved",
        )
        self.store.decide_operation(
            approved_operation.operation_id, approval_id=approved["approval_id"],
            decision="approved", expected_digest=approved["operation_digest"],
            request_id="request-1", conversation_id="conversation-1",
        )
        executing_operation = make_operation()
        executing = self.store.create_operation(
            executing_operation, idempotency_key="terminal-executing",
        )
        self.store.decide_operation(
            executing_operation.operation_id, approval_id=executing["approval_id"],
            decision="approved", expected_digest=executing["operation_digest"],
            request_id="request-1", conversation_id="conversation-1",
        )
        self.store.admit_operation_action(
            executing_operation.operation_id,
            approval_id=executing["approval_id"],
            expected_digest=executing["operation_digest"],
            request_id="request-1", conversation_id="conversation-1",
            action=self.action(), idempotency_key="terminal-executing-action",
        )

        self.assertEqual(self.store.cancel_unconsumed_operations_for_request("request-1"), 2)
        self.assertEqual(self.store.get_operation(self.operation.operation_id)["status"], "cancelled")
        self.assertEqual(self.store.get_operation(approved_operation.operation_id)["status"], "cancelled")
        self.assertEqual(self.store.get_operation(executing_operation.operation_id)["status"], "executing")

    def test_terminal_cancellation_fails_closed_on_corrupt_record_before_mutation(self):
        pending = self.create("pending-before-corruption")
        corrupt_path = self.store.operations_path / "zz-corrupt.json"
        corrupt_path.write_text("{", encoding="utf-8")

        with self.assertRaisesRegex(ApprovalConflict, "unreadable record"):
            self.store.cancel_unconsumed_operations_for_request("request-1")

        self.assertEqual(
            self.store.get_operation(pending["operation_id"])["status"],
            "awaiting_user_approval",
        )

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

    def approve(self):
        record = self.create("action-ledger")
        return self.store.decide_operation(self.operation.operation_id, approval_id=record["approval_id"], decision="approved", expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1")

    def action(self, **overrides):
        value = {"action_type": "TYPE_TEXT", "effect": "create_file", "target_binding_ref": "target-ref-1", "content_binding_ref": None, "parameters": {"text": "hello", "path": "src/main.py"}, "preconditions": ["target-is-current"], "postconditions": ["file-content-matches"]}
        value.update(overrides)
        return value

    def admit(self, action=None, key="action-1"):
        record = self.store.get_operation(self.operation.operation_id)
        return self.store.admit_operation_action(self.operation.operation_id, approval_id=record["approval_id"], expected_digest=record["operation_digest"], request_id="request-1", conversation_id="conversation-1", action=action or self.action(), idempotency_key=key)

    def test_action_admission_is_durable_and_idempotent(self):
        self.approve()
        first = self.admit()
        self.assertEqual(first["sequence"], 1)
        self.assertEqual(self.admit()["action_id"], first["action_id"])
        reopened = ComputerUseApprovalStore(self.temp.name).get_operation(self.operation.operation_id)
        self.assertEqual(reopened["action_ledger"][0]["action_digest"], first["action_digest"])

    def test_action_unknown_outcome_blocks_dependent_actions(self):
        self.approve()
        entry = self.admit()
        self.store.record_operation_action_outcome(self.operation.operation_id, action_id=entry["action_id"], expected_action_digest=entry["action_digest"], outcome="unknown", verified=False)
        self.assertEqual(self.store.get_operation(self.operation.operation_id)["status"], "unknown")
        with self.assertRaises(ApprovalConflict):
            self.admit(key="dependent")

    def test_next_action_requires_verified_previous_success(self):
        self.approve()
        first = self.admit()
        with self.assertRaises(ApprovalConflict):
            self.admit(key="next")
        self.store.record_operation_action_outcome(self.operation.operation_id, action_id=first["action_id"], expected_action_digest=first["action_digest"], outcome="succeeded", verified=True)
        self.assertEqual(self.admit(key="next")["sequence"], 2)

    def test_operation_success_requires_all_actions_and_exact_verified_success_conditions(self):
        self.approve()
        entry = self.admit()
        args = {
            "expected_digest": self.store.get_operation(self.operation.operation_id)["operation_digest"],
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "verifier_id": "computer-use.operation-postcondition.v1",
            "evidence_ref": "e" * 32,
            "verified_success_conditions": ["File exists"],
        }
        with self.assertRaises(ApprovalConflict):
            self.store.begin_operation_verification(
                self.operation.operation_id,
                expected_digest=args["expected_digest"],
                request_id="request-1",
                conversation_id="conversation-1",
            )
        self.store.record_operation_action_outcome(
            self.operation.operation_id,
            action_id=entry["action_id"],
            expected_action_digest=entry["action_digest"],
            outcome="succeeded",
            verified=True,
            evidence_id="e" * 32,
        )
        self.store.begin_operation_verification(
            self.operation.operation_id,
            expected_digest=args["expected_digest"],
            request_id="request-1",
            conversation_id="conversation-1",
        )
        incomplete = dict(args, verified_success_conditions=[])
        with self.assertRaises(ApprovalConflict):
            self.store.finalize_operation_success(self.operation.operation_id, **incomplete)
        completed = self.store.finalize_operation_success(self.operation.operation_id, **args)
        self.assertEqual(completed["status"], "succeeded")
        self.assertEqual(
            completed["terminal_verification"]["verified_success_conditions"],
            ["File exists"],
        )
        reopened = ComputerUseApprovalStore(self.temp.name).get_operation(self.operation.operation_id)
        self.assertEqual(reopened["status"], "succeeded")
        repeated = self.store.finalize_operation_success(self.operation.operation_id, **args)
        self.assertEqual(repeated["terminal_verification"], completed["terminal_verification"])

    def test_operation_success_cannot_finalize_without_any_action(self):
        self.approve()
        record = self.store.get_operation(self.operation.operation_id)
        with self.assertRaises(ApprovalConflict):
            self.store.finalize_operation_success(
                self.operation.operation_id,
                expected_digest=record["operation_digest"],
                request_id="request-1",
                conversation_id="conversation-1",
                verifier_id="computer-use.operation-postcondition.v1",
                evidence_ref="e" * 32,
                verified_success_conditions=["File exists"],
            )

    def test_operation_success_attestation_is_bound_and_terminal_is_immutable(self):
        self.approve()
        entry = self.admit()
        self.store.record_operation_action_outcome(
            self.operation.operation_id,
            action_id=entry["action_id"],
            expected_action_digest=entry["action_digest"],
            outcome="succeeded",
            verified=True,
            evidence_id="e" * 32,
        )
        record = self.store.get_operation(self.operation.operation_id)
        args = {
            "expected_digest": record["operation_digest"],
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "verifier_id": "computer-use.operation-postcondition.v1",
            "evidence_ref": "e" * 32,
            "verified_success_conditions": ["File exists"],
        }
        self.store.begin_operation_verification(
            self.operation.operation_id,
            expected_digest=args["expected_digest"],
            request_id="request-1",
            conversation_id="conversation-1",
        )
        self.store.finalize_operation_success(self.operation.operation_id, **args)
        with self.assertRaises(ApprovalConflict):
            self.store.finalize_operation_success(
                self.operation.operation_id, **dict(args, evidence_ref="f" * 32)
            )
        with self.assertRaises(ApprovalConflict):
            self.store.admit_operation_action(
                self.operation.operation_id, approval_id=record["approval_id"],
                expected_digest=record["operation_digest"], request_id="request-1",
                conversation_id="conversation-1", action=self.action(), idempotency_key="after-terminal",
            )

    def test_action_scope_and_idempotency_mismatch_are_rejected(self):
        self.approve()
        with self.assertRaises(ApprovalConflict):
            self.admit(self.action(effect="delete_file"))
        self.admit()
        with self.assertRaises(ApprovalConflict):
            self.admit(self.action(parameters={"path": "outside.txt"}))

    def test_restart_marks_admitted_action_unknown(self):
        self.approve()
        self.admit()
        self.assertEqual(self.store.recover_interrupted_operations(), 1)
        record = self.store.get_operation(self.operation.operation_id)
        self.assertEqual(record["action_ledger"][0]["status"], "unknown")
        with self.assertRaises(ApprovalConflict):
            self.admit(key="after-restart")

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


    def test_visual_consent_is_backend_created_bound_and_digest_committed(self):
        proposal = {
            "intent": {"goal": "Inspect one app", "success_conditions": ["Observation complete"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                "max_action_count": 1, "deadline_seconds": 120,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": True,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-1", conversation_id="conversation-1",
            provider_id="provider-local", model_id="llava:latest",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        pending = self.store.create_operation(operation, idempotency_key="visual-consent")
        approved = self.store.decide_operation(
            operation.operation_id, approval_id=pending["approval_id"], decision="approved",
            expected_digest=pending["operation_digest"], request_id="request-1",
            conversation_id="conversation-1", visual_capture_consent=True,
            visual_model_processing_consent=True,
        )
        consent = approved["envelope"]["visual_observation"]["desktop_consent"]
        model_consent = approved["envelope"]["visual_observation"]["local_model_consent"]
        self.assertNotEqual(approved["operation_digest"], pending["operation_digest"])
        self.assertEqual(consent["source"], "authenticated_desktop_decision")
        self.assertEqual(consent["approved_proposal_digest"], pending["operation_digest"])
        self.assertEqual(consent["purpose"], "Inspect one app")
        self.assertEqual(consent["operation_id"], operation.operation_id)
        self.assertEqual(consent["target_application_id"], "com.example.editor")
        self.assertEqual(consent["target_scope"], "unique_visible_application_window")
        self.assertEqual(consent["capture_mode"], "one_shot")
        self.assertEqual(consent["max_frames"], 1)
        self.assertEqual(consent["retention_seconds"], 30)
        self.assertEqual(model_consent["granted"], True)
        self.assertEqual(model_consent["provider_id"], "provider-local")
        self.assertEqual(model_consent["model_id"], "llava:latest")
        repeated = self.store.decide_operation(
            operation.operation_id, approval_id=pending["approval_id"], decision="approved",
            expected_digest=pending["operation_digest"], request_id="request-1",
            conversation_id="conversation-1", visual_capture_consent=True,
            visual_model_processing_consent=True,
        )
        self.assertEqual(repeated["operation_digest"], approved["operation_digest"])
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                operation.operation_id, approval_id=pending["approval_id"], decision="approved",
                expected_digest=pending["operation_digest"], request_id="request-1",
                conversation_id="conversation-1", visual_capture_consent=False,
            )

    def test_api_visual_consent_is_separate_and_bound_to_exact_provider_model(self):
        proposal = {
            "intent": {"goal": "Inspect one app", "success_conditions": ["Observation complete"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                "max_action_count": 1, "deadline_seconds": 120,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": True,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-api", conversation_id="c" * 32,
            provider_id="provider-api", model_id="gpt-4o-mini",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        pending = self.store.create_operation(operation, idempotency_key="api-visual-consent")
        approved = self.store.decide_operation(
            operation.operation_id, approval_id=pending["approval_id"], decision="approved",
            expected_digest=pending["operation_digest"], request_id="request-api",
            conversation_id="c" * 32, visual_capture_consent=True,
            visual_api_processing_consent=True,
            visual_api_destination_sha256="a" * 64,
        )
        visual = approved["envelope"]["visual_observation"]
        consent = visual["api_model_consent"]
        self.assertNotIn("local_model_consent", visual)
        self.assertEqual(consent["source"], "authenticated_desktop_decision")
        self.assertEqual(consent["approved_proposal_digest"], pending["operation_digest"])
        self.assertEqual(consent["provider_id"], "provider-api")
        self.assertEqual(consent["model_id"], "gpt-4o-mini")
        self.assertEqual(consent["destination"], "exact_api_provider_model")
        self.assertEqual(consent["destination_sha256"], "a" * 64)
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                operation.operation_id, approval_id=pending["approval_id"], decision="approved",
                expected_digest=pending["operation_digest"], request_id="request-api",
                conversation_id="c" * 32, visual_capture_consent=False,
                visual_api_processing_consent=True,
                visual_api_destination_sha256="a" * 64,
            )
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                operation.operation_id, approval_id=pending["approval_id"], decision="approved",
                expected_digest=pending["operation_digest"], request_id="request-api",
                conversation_id="c" * 32, visual_capture_consent=True,
                visual_api_processing_consent=True,
                visual_api_destination_sha256="b" * 64,
            )

    def test_local_ocr_consent_is_distinct_and_bound_to_operation(self):
        proposal = {
            "intent": {"goal": "Read visible text", "success_conditions": ["Text observed"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                "max_action_count": 1, "deadline_seconds": 120,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": True,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-local-ocr", conversation_id="c" * 32,
            provider_id="provider-local", model_id="model-local",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        pending = self.store.create_operation(operation, idempotency_key="local-ocr-consent")
        approved = self.store.decide_operation(
            operation.operation_id, approval_id=pending["approval_id"], decision="approved",
            expected_digest=pending["operation_digest"], request_id="request-local-ocr",
            conversation_id="c" * 32, visual_capture_consent=True,
            visual_local_ocr_consent=True,
        )
        visual = approved["envelope"]["visual_observation"]
        consent = visual["local_ocr_consent"]
        self.assertEqual(consent["source"], "authenticated_desktop_decision")
        self.assertEqual(consent["operation_id"], operation.operation_id)
        self.assertEqual(consent["request_id"], "request-local-ocr")
        self.assertEqual(consent["conversation_id"], "c" * 32)
        self.assertEqual(consent["approved_proposal_digest"], pending["operation_digest"])
        self.assertEqual(consent["provider_id"], "provider-local")
        self.assertEqual(consent["model_id"], "model-local")
        self.assertEqual(consent["destination"], "local_ocr")
        self.assertNotIn("local_model_consent", visual)
        self.assertNotIn("api_model_consent", visual)

    def test_local_ocr_consent_requires_visual_capture_consent(self):
        proposal = {
            "intent": {"goal": "Read visible text", "success_conditions": ["Text observed"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                "max_action_count": 1, "deadline_seconds": 120,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": True,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-local-ocr", conversation_id="c" * 32,
            provider_id="provider-local", model_id="model-local",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        pending = self.store.create_operation(operation, idempotency_key="local-ocr-without-capture")
        with self.assertRaises(ApprovalConflict):
            self.store.decide_operation(
                operation.operation_id, approval_id=pending["approval_id"], decision="approved",
                expected_digest=pending["operation_digest"], request_id="request-local-ocr",
                conversation_id="c" * 32, visual_capture_consent=False,
                visual_local_ocr_consent=True,
            )

    def test_visual_hint_without_explicit_desktop_consent_never_creates_consent_record(self):
        proposal = {
            "intent": {"goal": "Inspect one app", "success_conditions": ["Observation complete"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                "max_action_count": 1, "deadline_seconds": 120,
            },
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": True,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-1", conversation_id="conversation-1",
            provider_id="provider-local", model_id="model.gguf",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        pending = self.store.create_operation(operation, idempotency_key="visual-no-consent")
        approved = self.store.decide_operation(
            operation.operation_id, approval_id=pending["approval_id"], decision="approved",
            expected_digest=pending["operation_digest"], request_id="request-1",
            conversation_id="conversation-1", visual_capture_consent=False,
        )
        self.assertEqual(approved["operation_digest"], pending["operation_digest"])
        self.assertNotIn("desktop_consent", approved["envelope"]["visual_observation"])

    def test_visual_consent_rejects_missing_capture_consent_and_multi_application_scope(self):
        cases = (
            (False, ["com.example.editor"]),
            (True, ["com.example.editor", "com.example.browser"]),
        )
        for index, (hint, targets) in enumerate(cases):
            proposal = {
                "intent": {"goal": "Inspect apps", "success_conditions": ["Observation complete"]},
                "scope": {
                    "application_targets": targets, "allowed_paths": [],
                    "allowed_effects": ["application.focus"], "allowed_action_types": ["FOCUS_APPLICATION"],
                    "max_action_count": 1, "deadline_seconds": 120,
                },
                "action_plan": [{
                    "action_type": "FOCUS_APPLICATION",
                    "target": {"kind": "application", "application_id": targets[0]},
                }],
                "content_bindings": [],
                "visual_observation": {
                    "local_capture_allowed": hint,
                    "remote_provider_disclosure_allowed": False,
                },
            }
            if len(targets) != 1:
                with self.assertRaisesRegex(OperationValidationError, "exactly one application"):
                    ComputerUseOperation.from_proposal(
                        proposal, request_id="request-1", conversation_id="conversation-1",
                        provider_id="provider-local", model_id="model.gguf",
                        workspace_root_id="workspace-1", policy_version="policy-v1",
                    )
                continue

            operation = ComputerUseOperation.from_proposal(
                proposal, request_id="request-1", conversation_id="conversation-1",
                provider_id="provider-local", model_id="model.gguf",
                workspace_root_id="workspace-1", policy_version="policy-v1",
            )
            pending = self.store.create_operation(operation, idempotency_key=f"visual-invalid-{index}")
            with self.assertRaises(ApprovalConflict):
                self.store.decide_operation(
                    operation.operation_id, approval_id=pending["approval_id"], decision="approved",
                    expected_digest=pending["operation_digest"], request_id="request-1",
                    conversation_id="conversation-1", visual_capture_consent=True,
                )


if __name__ == "__main__":
    unittest.main()
