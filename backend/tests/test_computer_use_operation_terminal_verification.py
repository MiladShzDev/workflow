from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from agent.computer_use.approval_store import ApprovalConflict, ComputerUseApprovalStore
from agent.computer_use.operation_evidence_store import OperationEvidenceStore
from agent.computer_use.operation_terminal_verification import (
    OperationStateVerificationAttestation,
    OperationTerminalVerificationRequest,
    OperationTerminalVerificationStatus,
    OperationTerminalVerificationUseCase,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.outcome_verification import ActionOutcomeAttestation
from agent.computer_use.session_domain import (
    build_policy_fingerprint,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.macos_adapter import MacOSComputerAdapter


class _CapabilityRegistry:
    def __init__(self):
        self.content = {}

    def resolve(self, capability_id, *, operation, target_kind, read_only=True):
        if (
            capability_id != "ui.accessibility"
            or operation != "verify_application_state"
            or target_kind != "application"
            or read_only is not True
        ):
            return None
        return SimpleNamespace(adapter_id="macos.accessibility")

    def read_evidence(self, *, request_id, content_ref):
        item = self.content.get(content_ref)
        if item is None or item[0] != request_id:
            return None
        return item[1]


class _Verifier:
    def __init__(self, registry, *, failed_conditions=()):
        self.registry = registry
        self.failed_conditions = tuple(failed_conditions)
        self.calls = 0

    def verify_operation_state(self, request):
        self.calls += 1
        observed_at = datetime.now(timezone.utc).isoformat()
        matched = tuple(
            item for item in request.success_conditions
            if item not in self.failed_conditions
        )
        content = json.dumps(
            {
                "operation_id": request.operation_id,
                "operation_digest": request.operation_digest,
                "conditions": list(request.success_conditions),
                "matched": list(matched),
                "failed": list(self.failed_conditions),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        evidence_ref = "operation-source-evidence"
        self.registry.content[evidence_ref] = (request.request_id, content)
        return OperationStateVerificationAttestation(
            operation_id=request.operation_id,
            operation_digest=request.operation_digest,
            request_id=request.request_id,
            conversation_id=request.conversation_id,
            verifier_id="macos.operation_state.v1",
            source_adapter_id="macos.accessibility",
            capability_id="ui.accessibility",
            capability_operation="verify_application_state",
            target_kind="application",
            target_id="application-state:v1:" + hashlib.sha256(b"Calculator").hexdigest(),
            evidence_ref=evidence_ref,
            evidence_sha256=hashlib.sha256(content).hexdigest(),
            observed_at=observed_at,
            completeness="complete",
            trust_class="local_source_untrusted_content",
            success_conditions=request.success_conditions,
            matched_conditions=matched,
            failed_conditions=self.failed_conditions,
        )


def _proposal():
    return {
        "intent": {
            "goal": "Open Calculator and verify its state",
            "success_conditions": ["application_running", "application_focused"],
        },
        "scope": {
            "application_targets": ["Calculator"],
            "allowed_paths": [],
            "allowed_effects": ["application.launch"],
            "allowed_action_types": ["LAUNCH_APPLICATION"],
            "max_action_count": 4,
            "deadline_seconds": 120,
        },
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }


class _ProcessManager:
    def __init__(self):
        self.calls = []

    def run(self, executable, arguments, cwd, timeout):
        self.calls.append((executable, arguments, timeout))
        return SimpleNamespace(
            cancelled=False, timed_out=False, success=True, stdout="42|true\n"
        )


class MacOSOperationStateVerifierTests(unittest.TestCase):
    def test_macos_adapter_independently_checks_and_persists_all_conditions(self):
        process_manager = _ProcessManager()
        adapter = MacOSComputerAdapter(process_manager=process_manager)
        operation = ComputerUseOperation.from_proposal(
            _proposal(),
            request_id="request-1",
            conversation_id="conversation-1",
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        from agent.computer_use.operation_terminal_verification import (
            OperationStateVerificationRequest,
        )
        request = OperationStateVerificationRequest(
            operation_id=operation.operation_id,
            operation_digest=operation.operation_digest,
            request_id="request-1",
            conversation_id="conversation-1",
            operation_envelope=operation.to_dict(),
            success_conditions=("application_running", "application_focused"),
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            attestation = adapter.verify_operation_state(request)
        self.assertIsNotNone(attestation)
        self.assertEqual(attestation.matched_conditions, request.success_conditions)
        self.assertEqual(len(process_manager.calls), 2)
        evidence = adapter.capability_registry.read_evidence(
            request_id="request-1",
            content_ref=attestation.evidence_ref,
        )
        self.assertEqual(hashlib.sha256(evidence).hexdigest(), attestation.evidence_sha256)
        decoded = json.loads(evidence)
        self.assertEqual(
            [item["condition"] for item in decoded["conditions"]],
            ["application_running", "application_focused"],
        )

    def test_macos_adapter_fails_closed_for_unsupported_success_condition(self):
        process_manager = _ProcessManager()
        adapter = MacOSComputerAdapter(process_manager=process_manager)
        from agent.computer_use.operation_terminal_verification import (
            OperationStateVerificationRequest,
        )
        request = OperationStateVerificationRequest(
            operation_id="a" * 32,
            operation_digest="b" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
            operation_envelope={"scope": {"application_targets": ["Calculator"]}},
            success_conditions=("file_content_matches",),
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            self.assertIsNone(adapter.verify_operation_state(request))
        self.assertEqual(process_manager.calls, [])


class OperationTerminalVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.approval_store = ComputerUseApprovalStore(self.temp.name)
        self.evidence_store = OperationEvidenceStore(self.temp.name + "/operation_evidence")
        self.session_store = ComputerUseSessionStore(self.temp.name + "/sessions")
        self.registry = _CapabilityRegistry()
        self.verifier = _Verifier(self.registry)
        self.operation = ComputerUseOperation.from_proposal(
            _proposal(),
            request_id="request-1",
            conversation_id="conversation-1",
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        self.record = self.approval_store.create_operation(
            self.operation, idempotency_key="operation-key"
        )
        self.record = self.approval_store.decide_operation(
            self.operation.operation_id,
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="conversation-1",
        )
        self.action = self.approval_store.admit_operation_action(
            self.operation.operation_id,
            approval_id=self.record["approval_id"],
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="conversation-1",
            action={
                "action_type": "LAUNCH_APPLICATION",
                "effect": "application.launch",
                "target_binding_ref": "target-binding-1",
                "content_binding_ref": None,
                "parameters": {"application": "Calculator"},
                "preconditions": ["application-not-running"],
                "postconditions": ["application_running"],
            },
            idempotency_key="action-key",
        )
        content = b'{"application":"Calculator","running":true}'
        now = datetime.now(timezone.utc)
        attestation = ActionOutcomeAttestation(
            request_id="request-1",
            execution_id=self.action["action_id"],
            action="launch_application",
            target_kind="application",
            target_id="Calculator",
            parameters_sha256=hashlib.sha256(
                json.dumps(
                    {"application": "Calculator"},
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                ).encode("utf-8")
            ).hexdigest(),
            source_adapter_id="macos.accessibility",
            capability_id="ui.accessibility",
            operation="verify_application_state",
            evidence_ref="action-source-evidence",
            evidence_sha256=hashlib.sha256(content).hexdigest(),
            observed_at=(now - timedelta(seconds=1)).isoformat(),
            completeness="complete",
            trust_class="local_source_untrusted_content",
            postcondition_id="application_running",
            postcondition_matched=True,
        )
        action_evidence = self.evidence_store.store_action_evidence(
            operation_id=self.operation.operation_id,
            operation_digest=self.operation.operation_digest,
            request_id="request-1",
            conversation_id="conversation-1",
            action_id=self.action["action_id"],
            action_digest=self.action["action_digest"],
            attestation=attestation,
            dispatched_at=(now - timedelta(seconds=2)).isoformat(),
            content=content,
        )
        self.approval_store.record_operation_action_outcome(
            self.operation.operation_id,
            action_id=self.action["action_id"],
            expected_action_digest=self.action["action_digest"],
            outcome="succeeded",
            verified=True,
            evidence_id=action_evidence["evidence_id"],
        )
        self.request_state = {
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": self.operation.operation_id,
            "provider": "provider-local",
            "computer_use_provider_id": "provider-local",
            "computer_use_model_id": "model-local",
            "computer_use_provider_fingerprint": "a" * 64,
        }
        self.release_calls = 0

    def _scope_guard(self, request_id, operation_id, callback):
        if (
            self.request_state.get("status") != "awaiting_computer_use"
            or self.request_state.get("computer_use_enabled") is not True
            or self.request_state.get("computer_use_operation_id") != operation_id
        ):
            return False, {"operation_rejected": "operation_scope_not_active"}
        return True, callback()

    def _reconciliation_guard(self, request_id, operation_id, callback):
        state = dict(self.request_state)
        if state.get("status") == "awaiting_computer_use":
            allowed = (
                state.get("computer_use_enabled") is True
                and state.get("computer_use_operation_id") in {None, operation_id}
                and state.get("computer_use_execution_admitted") is not True
            )
        elif state.get("status") in {
            "completed", "failed", "cancelled", "intelligence_proposed",
            "planning_review_required", "clarify", "rejected",
        }:
            allowed = (
                state.get("computer_use_enabled") is True
                and state.get("computer_use_operation_id") in {None, operation_id}
            )
        else:
            allowed = False
        if not allowed:
            return False, {"reconciliation_rejected": "request_not_reconcilable"}
        return True, callback(state)

    def _release_scope(self, request_id, operation_id):
        self.release_calls += 1
        if self.request_state.get("computer_use_operation_id") != operation_id:
            return False
        self.request_state["computer_use_operation_id"] = None
        return True

    def _use_case(self, *, session_store=None):
        return OperationTerminalVerificationUseCase(
            approval_store=self.approval_store,
            evidence_store=self.evidence_store,
            verifier=self.verifier,
            capability_registry=self.registry,
            request_state_getter=lambda request_id: dict(self.request_state),
            conversation_id_for_request=lambda request_id: "conversation-1",
            request_scope_release=self._release_scope,
            request_scope_guard=self._scope_guard,
            request_reconciliation_guard=self._reconciliation_guard,
            session_store=session_store,
        )

    def _make_reconciliation_session(
        self, *, cancelled=False, provider_id="provider-local",
        policy_fingerprint=None,
    ):
        now = utc_now()
        snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id="request-1",
            conversation_id="conversation-1",
            provider_id=provider_id,
            model_id="model-local",
            provider_fingerprint="a" * 64,
            policy_fingerprint=policy_fingerprint or build_policy_fingerprint(),
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
            workspace_id=None,
        )
        session = self.session_store.create(snapshot, idempotency_key="task-session")
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="SessionActivated", payload={}, idempotency_key="activate",
        )["session"]
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="IterationStarted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-start",
        )["session"]
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="OperationProposed", payload={"operation_id": self.operation.operation_id},
            idempotency_key="operation-proposed",
        )["session"]
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="IterationCompleted", payload={"iteration_id": "1" * 32},
            idempotency_key="iteration-completed",
        )["session"]
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="ApprovalDecided",
            payload={"operation_id": self.operation.operation_id, "decision": "approved"},
            idempotency_key="approval",
        )["session"]
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="OperationExecuting",
            payload={"operation_id": self.operation.operation_id},
            idempotency_key="operation-executing",
        )["session"]
        if cancelled:
            session = self.session_store.record_event(
                session["session_id"], expected_revision=session["revision"],
                event_type="SessionCancellationRequested",
                payload={"reason": "parent_request_cancelled"},
                idempotency_key="cancel-requested",
            )["session"]
        return self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="ReconciliationRequired",
            payload={"operation_id": self.operation.operation_id, "reason": "request_terminal"},
            idempotency_key="reconciliation-required",
        )["session"]

    def _mark_operation_unknown_after_action_reconciliation(self):
        record = self.approval_store._read_operation(self.operation.operation_id)
        record["status"] = "unknown"
        record["recovery_code"] = "operation_terminal_verification_required"
        self.approval_store._write_operation(record)

    def _request(self):
        return OperationTerminalVerificationRequest(
            operation_id=self.operation.operation_id,
            expected_operation_digest=self.operation.operation_digest,
            request_id="request-1",
            conversation_id="conversation-1",
        )

    def test_restart_recovery_preserves_verifiable_operation_terminal_state(self):
        self._make_reconciliation_session(cancelled=True)
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })

        self.assertEqual(self.approval_store.recover_interrupted_operations(), 1)
        recovered = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(recovered["status"], "unknown")
        self.assertEqual(recovered["recovery_code"], "terminal_verification_unknown")
        self.assertTrue(all(
            entry["status"] == "succeeded" and entry["outcome_verified"] is True
            for entry in recovered["action_ledger"]
        ))

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(
            self.approval_store.get_operation(self.operation.operation_id)["status"],
            "succeeded",
        )
        self.assertEqual(
            self.session_store.find_by_request("request-1")["status"],
            "cancelled",
        )
        self.assertEqual(self.verifier.calls, 1)

    def test_reconciled_unknown_operation_finalizes_and_cancels_terminal_session(self):
        self._make_reconciliation_session(cancelled=True)
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        operation = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(operation["status"], "succeeded")
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "cancelled")
        events = self.session_store.list_events(session["session_id"])
        self.assertEqual(
            [event["event_type"] for event in events][-2:],
            ["Reconciled", "SessionCancelled"],
        )
        self.assertEqual(self.verifier.calls, 1)

    def test_terminal_request_after_session_resumed_from_operation_feedback_is_reconciled(self):
        self._make_reconciliation_session()
        first = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())
        self.assertEqual(first.status, OperationTerminalVerificationStatus.SUCCEEDED)
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "feedback")
        session_events = self.session_store.list_events(session["session_id"])
        feedback = session_events[-1]["payload"]["feedback"]
        operation = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(feedback["operation_status"], "succeeded")
        self.assertEqual(
            feedback["verified_conditions"],
            ["application_running", "application_focused"],
        )
        self.assertIn(
            operation["terminal_verification"]["evidence_ref"],
            feedback["evidence_refs"],
        )
        session = self.session_store.record_event(
            session["session_id"], expected_revision=session["revision"],
            event_type="SessionActivated", payload={}, idempotency_key="resume-after-feedback",
        )["session"]
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })

        replay = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(replay.status, OperationTerminalVerificationStatus.SUCCEEDED)
        final_session = self.session_store.find_by_request("request-1")
        self.assertEqual(final_session["status"], "cancelled")
        self.assertEqual(
            [event["event_type"] for event in self.session_store.list_events(final_session["session_id"])][-2:],
            ["SessionCancellationRequested", "SessionCancelled"],
        )

    def test_cancellation_winning_after_operation_commit_suppresses_session_feedback(self):
        self._make_reconciliation_session()
        original_finalize = self.approval_store.finalize_operation_success

        def finalize_then_cancel(*args, **kwargs):
            result = original_finalize(*args, **kwargs)
            self.request_state["status"] = "cancelled"
            return result

        self.approval_store.finalize_operation_success = finalize_then_cancel
        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "cancelled")
        events = self.session_store.list_events(session["session_id"])
        reconciled = next(
            event for event in events
            if event["event_type"] == "Reconciled"
            and event["payload"].get("operation_id") == self.operation.operation_id
        )
        self.assertNotIn("feedback", reconciled["payload"])
        self.assertEqual(
            [event["event_type"] for event in events][-2:],
            ["SessionCancellationRequested", "SessionCancelled"],
        )

    def test_verified_operation_failure_reconciles_session_to_feedback(self):
        self._make_reconciliation_session()
        self.verifier.failed_conditions = ("application_focused",)

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.FAILED)
        operation = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(operation["status"], "failed")
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "feedback")
        self.assertIsNone(session["active_operation_id"])
        events = self.session_store.list_events(session["session_id"])
        self.assertEqual(events[-1]["event_type"], "Reconciled")
        self.assertEqual(events[-1]["payload"]["operation_status"], "failed")
        feedback = events[-1]["payload"]["feedback"]
        self.assertEqual(feedback["operation_id"], self.operation.operation_id)
        self.assertEqual(feedback["operation_status"], "failed")
        self.assertEqual(feedback["failure_kind"], "postcondition_mismatch")
        self.assertEqual(feedback["failed_conditions"], ["application_focused"])
        self.assertIn(
            operation["terminal_failure_verification"]["evidence_ref"],
            feedback["evidence_refs"],
        )

    def test_terminal_operation_replay_repairs_session_after_cross_store_crash(self):
        self._make_reconciliation_session(cancelled=True)

        # Simulate a crash after the Operation terminal write but before its
        # independent Session event is appended.
        first = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(first.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(
            self.session_store.find_by_request("request-1")["status"],
            "reconciliation_required",
        )
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })

        replay = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(replay.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(replay.result_code, "terminal_operation_replay")
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "cancelled")
        events = self.session_store.list_events(session["session_id"])
        self.assertEqual(
            [event["event_type"] for event in events][-2:],
            ["Reconciled", "SessionCancelled"],
        )
        self.assertEqual(self.verifier.calls, 1)

    def test_terminal_verifier_unknown_can_be_retried_without_replaying_action(self):
        self._make_reconciliation_session(cancelled=True)
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })
        original = self.verifier.verify_operation_state
        self.verifier.verify_operation_state = lambda request: None

        first = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())
        self.assertEqual(first.status, OperationTerminalVerificationStatus.UNKNOWN)
        self.assertEqual(
            self.approval_store.get_operation(self.operation.operation_id)["recovery_code"],
            "terminal_verification_unknown",
        )
        self.assertEqual(
            self.session_store.find_by_request("request-1")["status"],
            "reconciliation_required",
        )

        self.verifier.verify_operation_state = original
        second = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())
        self.assertEqual(second.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(
            self.session_store.find_by_request("request-1")["status"],
            "cancelled",
        )
        self.assertEqual(self.verifier.calls, 1)

    def test_read_only_terminal_recovery_is_allowed_after_operation_deadline(self):
        self._make_reconciliation_session(cancelled=True)
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })
        record = self.approval_store.get_operation(self.operation.operation_id)
        operation_deadline = datetime.fromisoformat(record["created_at"]) + timedelta(
            seconds=record["envelope"]["scope"]["deadline_seconds"]
        )
        with patch(
            "agent.computer_use.approval_store._now",
            return_value=operation_deadline + timedelta(seconds=1),
        ):
            result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(
            self.approval_store.get_operation(self.operation.operation_id)["status"],
            "succeeded",
        )
        self.assertEqual(
            self.session_store.find_by_request("request-1")["status"],
            "cancelled",
        )

    def test_unknown_operation_recovery_uses_session_after_active_request_scope_release(self):
        self._make_reconciliation_session()
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state["computer_use_operation_id"] = None

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        session = self.session_store.find_by_request("request-1")
        self.assertEqual(session["status"], "feedback")
        self.assertIsNone(session["active_operation_id"])
        self.assertEqual(self.verifier.calls, 1)

    def test_unknown_operation_recovery_rejects_session_binding_mismatch(self):
        self._make_reconciliation_session(provider_id="different-provider")
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state.update({
            "status": "cancelled",
            "computer_use_operation_id": None,
        })

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "durable_session_operation_binding_mismatch")
        self.assertEqual(self.verifier.calls, 0)

    def test_unknown_operation_recovery_rejects_provider_fingerprint_mismatch(self):
        self._make_reconciliation_session()
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state["computer_use_provider_fingerprint"] = "c" * 64

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "durable_session_operation_binding_mismatch")
        self.assertEqual(self.verifier.calls, 0)
        self.assertEqual(
            self.approval_store.get_operation(self.operation.operation_id)["status"],
            "unknown",
        )

    def test_unknown_operation_recovery_rejects_request_provider_id_mismatch(self):
        self._make_reconciliation_session()
        self._mark_operation_unknown_after_action_reconciliation()
        self.request_state["computer_use_provider_id"] = "different-provider"

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "durable_session_operation_binding_mismatch")
        self.assertEqual(self.verifier.calls, 0)

    def test_unknown_operation_recovery_rejects_session_policy_drift(self):
        self._make_reconciliation_session(policy_fingerprint="b" * 64)
        self._mark_operation_unknown_after_action_reconciliation()

        result = self._use_case(session_store=self.session_store).verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "durable_session_operation_binding_mismatch")
        self.assertEqual(self.verifier.calls, 0)

    def test_verified_operation_evidence_atomically_finalizes_and_releases_scope(self):
        result = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(result.result_code, "operation_terminal_verified")
        record = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(record["status"], "succeeded")
        self.assertEqual(
            record["terminal_verification"]["verified_success_conditions"],
            ["application_running", "application_focused"],
        )
        evidence = self.evidence_store.get_metadata(
            operation_id=self.operation.operation_id,
            evidence_id=record["terminal_verification"]["evidence_ref"],
        )
        self.assertEqual(evidence["scope"], "operation")
        self.assertEqual(
            evidence["success_conditions"],
            ["application_running", "application_focused"],
        )
        self.assertIsNone(self.request_state["computer_use_operation_id"])
        replay = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(replay.status, OperationTerminalVerificationStatus.SUCCEEDED)
        self.assertEqual(replay.result_code, "terminal_operation_replay")
        self.assertEqual(self.verifier.calls, 1)

    def test_verified_condition_miss_finalizes_failed_without_claiming_success(self):
        self.verifier.failed_conditions = ("application_focused",)
        result = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(result.status, OperationTerminalVerificationStatus.FAILED)
        failed_record = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(failed_record["status"], "failed")
        self.assertEqual(
            failed_record["terminal_failure_verification"]["failed_conditions"],
            ["application_focused"],
        )
        failure_evidence = self.evidence_store.get_metadata(
            operation_id=self.operation.operation_id,
            evidence_id=failed_record["terminal_failure_verification"]["evidence_ref"],
        )
        self.assertEqual(failure_evidence["scope"], "operation")
        with self.assertRaises(ApprovalConflict):
            self.approval_store.finish_operation_verification(
                self.operation.operation_id,
                expected_digest=self.operation.operation_digest,
                request_id="request-1",
                conversation_id="conversation-1",
                outcome="failed",
                evidence_ref="f" * 32,
                failed_conditions=["application_focused"],
            )
        self.assertIsNone(self.request_state["computer_use_operation_id"])

    def test_unavailable_verifier_persists_unknown_and_releases_scope(self):
        self.verifier.verify_operation_state = lambda request: None
        result = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(result.status, OperationTerminalVerificationStatus.UNKNOWN)
        record = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(record["recovery_code"], "terminal_verification_unknown")
        self.assertIsNone(self.request_state["computer_use_operation_id"])

    def test_request_cancellation_during_read_only_verification_prevents_success_commit(self):
        original_verify = self.verifier.verify_operation_state

        def verify_then_cancel(request):
            attestation = original_verify(request)
            self.request_state["status"] = "cancelled"
            return attestation

        self.verifier.verify_operation_state = verify_then_cancel
        result = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(result.status, OperationTerminalVerificationStatus.UNKNOWN)
        record = self.approval_store.get_operation(self.operation.operation_id)
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(record["recovery_code"], "terminal_verification_unknown")
        self.assertIsNone(self.request_state["computer_use_operation_id"])

    def test_wrong_operation_digest_is_rejected_before_verification(self):
        request = OperationTerminalVerificationRequest(
            operation_id=self.operation.operation_id,
            expected_operation_digest="0" * 64,
            request_id="request-1",
            conversation_id="conversation-1",
        )
        result = self._use_case().verify_and_finalize(request)
        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(self.verifier.calls, 0)

    def test_terminal_request_rejects_string_subclass_identity_at_construction(self):
        class UntrustedString(str):
            pass

        with self.assertRaisesRegex(ValueError, "exact non-empty built-in string"):
            OperationTerminalVerificationRequest(
                operation_id=UntrustedString(self.operation.operation_id),
                expected_operation_digest=self.operation.operation_digest,
                request_id="request-1",
                conversation_id="conversation-1",
            )
        self.assertEqual(self.verifier.calls, 0)

    def test_terminal_verifier_rejects_custom_operation_mapping_before_field_access(self):
        class UntrustedOperation(dict):
            def get(self, key, default=None):
                raise AssertionError("custom Operation accessor must not execute")

        self.approval_store.get_operation = lambda operation_id: UntrustedOperation()
        result = self._use_case().verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "operation_record_invalid")
        self.assertEqual(self.verifier.calls, 0)
        self.assertEqual(
            self.request_state["computer_use_operation_id"],
            self.operation.operation_id,
        )

    def test_terminal_verifier_rejects_custom_action_ledger_container(self):
        class UntrustedLedger(list):
            pass

        operation = self.approval_store.get_operation(self.operation.operation_id)
        operation["action_ledger"] = UntrustedLedger(operation["action_ledger"])
        self.approval_store.get_operation = lambda operation_id: operation
        result = self._use_case().verify_and_finalize(self._request())

        self.assertEqual(result.status, OperationTerminalVerificationStatus.CONFLICT)
        self.assertEqual(result.result_code, "operation_has_no_admitted_actions")
        self.assertEqual(self.verifier.calls, 0)
        self.assertEqual(
            self.request_state["computer_use_operation_id"],
            self.operation.operation_id,
        )

    def test_feedback_handoff_with_custom_event_ledger_does_not_release_request_scope(self):
        class UntrustedLedger(list):
            pass

        session = {
            "session_id": "session-1",
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "provider_id": "provider-local",
            "model_id": "model-local",
            "provider_fingerprint": "a" * 64,
            "status": "feedback",
            "cancellation_state": "not_cancelled",
            "active_operation_id": None,
            "active_iteration_id": None,
            "active_provider_interaction_id": None,
            "active_tool_call_id": None,
        }

        class SessionStore:
            def find_by_request(self, request_id):
                return session

            def list_events(self, session_id):
                return UntrustedLedger([])

            def record_event(self, *args, **kwargs):
                raise AssertionError("Feedback handoff proof must not mutate the Session")

        use_case = self._use_case(session_store=SessionStore())
        released = use_case._release_terminal_scope(self._request())

        self.assertFalse(released)
        self.assertEqual(self.release_calls, 0)
        self.assertEqual(
            self.request_state["computer_use_operation_id"],
            self.operation.operation_id,
        )

    def _terminal_operation_for_handoff_release(self):
        result = self._use_case().verify_and_finalize(self._request())
        self.assertEqual(result.status, OperationTerminalVerificationStatus.SUCCEEDED)
        operation = self.approval_store.get_operation(self.operation.operation_id)
        self.request_state["computer_use_operation_id"] = self.operation.operation_id
        self.release_calls = 0
        return operation

    def _feedback_handoff_session(self):
        return {
            "session_id": "c" * 32,
            "request_id": "request-1",
            "conversation_id": "conversation-1",
            "provider_id": "provider-local",
            "model_id": "model-local",
            "provider_fingerprint": "a" * 64,
            "policy_fingerprint": build_policy_fingerprint(),
            "status": "feedback",
            "cancellation_state": "not_cancelled",
            "active_operation_id": None,
            "active_iteration_id": None,
            "active_provider_interaction_id": None,
            "active_tool_call_id": None,
        }

    def test_feedback_handoff_release_requires_canonical_operation_feedback(self):
        from agent.computer_use.operation_feedback import build_operation_feedback

        operation = self._terminal_operation_for_handoff_release()
        session = self._feedback_handoff_session()
        feedback = build_operation_feedback(session, operation)

        class SessionStore:
            def find_by_request(inner_self, request_id):
                return session

            def list_events(inner_self, session_id):
                return [{
                    "event_type": "OperationVerified",
                    "payload": {
                        "operation_id": operation["operation_id"],
                        "operation_status": operation["status"],
                        "feedback": feedback,
                    },
                }]

            def record_event(inner_self, *args, **kwargs):
                raise AssertionError("Feedback handoff proof must not mutate the Session")

        use_case = self._use_case(session_store=SessionStore())
        self.assertTrue(use_case._release_terminal_scope(self._request(), operation))
        self.assertEqual(self.release_calls, 0)
        self.assertEqual(
            self.request_state["computer_use_operation_id"],
            self.operation.operation_id,
        )

    def test_feedback_handoff_release_rejects_empty_or_wrong_outcome_proof(self):
        operation = self._terminal_operation_for_handoff_release()
        session = self._feedback_handoff_session()

        class SessionStore:
            def __init__(inner_self, payload):
                inner_self.payload = payload

            def find_by_request(inner_self, request_id):
                return session

            def list_events(inner_self, session_id):
                return [{
                    "event_type": "OperationVerified",
                    "payload": inner_self.payload,
                }]

            def record_event(inner_self, *args, **kwargs):
                raise AssertionError("Feedback handoff proof must not mutate the Session")

        forged_payloads = (
            {
                "operation_id": operation["operation_id"],
                "operation_status": operation["status"],
                "feedback": {},
            },
            {
                "operation_id": operation["operation_id"],
                "operation_status": "failed",
                "feedback": {},
            },
        )
        for payload in forged_payloads:
            with self.subTest(operation_status=payload["operation_status"]):
                use_case = self._use_case(session_store=SessionStore(payload))
                self.assertFalse(use_case._release_terminal_scope(self._request(), operation))
                self.assertEqual(self.release_calls, 0)
                self.assertEqual(
                    self.request_state["computer_use_operation_id"],
                    self.operation.operation_id,
                )

    def test_disabled_computer_use_request_cannot_release_terminal_operation_scope(self):
        self.request_state["computer_use_enabled"] = False
        use_case = self._use_case()
        self.assertFalse(use_case._release_terminal_scope(self._request()))
        self.assertEqual(self.release_calls, 0)
        self.assertEqual(
            self.request_state["computer_use_operation_id"],
            self.operation.operation_id,
        )

    def test_verifying_transition_closes_further_action_admission(self):
        self.approval_store.begin_operation_verification(
            self.operation.operation_id,
            expected_digest=self.operation.operation_digest,
            request_id="request-1",
            conversation_id="conversation-1",
        )
        with self.assertRaises(ApprovalConflict):
            self.approval_store.admit_operation_action(
                self.operation.operation_id,
                approval_id=self.record["approval_id"],
                expected_digest=self.operation.operation_digest,
                request_id="request-1",
                conversation_id="conversation-1",
                action={
                    "action_type": "LAUNCH_APPLICATION",
                    "effect": "application.launch",
                    "target_binding_ref": "target-binding-2",
                    "content_binding_ref": None,
                    "parameters": {"application": "Calculator"},
                    "preconditions": ["application-not-running"],
                    "postconditions": ["application_running"],
                },
                idempotency_key="late-action",
            )


if __name__ == "__main__":
    unittest.main()
