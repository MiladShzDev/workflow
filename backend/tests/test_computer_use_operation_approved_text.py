import hashlib
import json
import tempfile
import unittest

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.operation_approved_text import (
    ApprovedOperationTextError,
    OperationApprovedTextResolver,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.payload_store import ComputerUsePayloadStore


def _digest(envelope):
    value = {"contract_version": "1.0", "policy_version": "policy-v1", "operation": envelope}
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _context(store, text="Hello", *, compound=False):
    payload = store.stage(
        data=text.encode("utf-8"), direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
        media_type="text/plain", source="desktop-user-input",
        destination="local-operation-approval", request_id="request-1",
        sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
    )
    proposal = {
        "intent": {
            "goal": "Enter approved text",
            "success_conditions": (
                ["application_running", "application_focused", "text_entered"]
                if compound else ["text_entered"]
            ),
        },
        "scope": {
            "application_targets": ["com.example.editor"], "allowed_paths": [],
            "allowed_effects": (
                ["application.launch", "application.focus", "ui.type_text"]
                if compound else ["ui.type_text"]
            ),
            "allowed_action_types": (
                ["LAUNCH_APPLICATION", "FOCUS_APPLICATION", "TYPE_TEXT"]
                if compound else ["TYPE_TEXT"]
            ),
            "max_action_count": 3 if compound else 1, "deadline_seconds": 60,
        },
        "action_plan": [
            *(
                [
                    {"action_type": "LAUNCH_APPLICATION", "target": {
                        "kind": "application", "application_id": "com.example.editor",
                    }},
                    {"action_type": "FOCUS_APPLICATION", "target": {
                        "kind": "application", "application_id": "com.example.editor",
                    }},
                ] if compound else []
            ),
            {"action_type": "TYPE_TEXT", "target": {
                "kind": "semantic_element", "role": "AXTextField",
                "label": "Editor", "identifier": "editor",
            }},
        ],
        "content_bindings": [{
            "content_id": payload.payload_ref, "media_type": payload.media_type,
            "encoding": "utf-8", "byte_length": payload.byte_length,
            "sha256": payload.sha256, "binding_mode": "exact",
        }],
        "visual_observation": {
            "local_capture_allowed": False, "remote_provider_disclosure_allowed": False,
        },
    }
    operation = ComputerUseOperation.from_proposal(
        proposal, request_id="request-1", conversation_id="c" * 32,
        provider_id="local", model_id="local-model",
        workspace_root_id="workspace-1", policy_version="policy-v1",
    )
    record = {
        "operation_id": operation.operation_id, "approval_id": "a" * 32,
        "operation_digest": operation.operation_digest, "policy_version": operation.policy_version,
        "request_id": operation.request_id, "conversation_id": operation.conversation_id,
        "status": "executing", "envelope": operation.to_dict(),
        "action_ledger": [{
            "action_id": "b" * 32, "action_type": "TYPE_TEXT", "status": "admitted",
        }],
    }
    state = {
        "request_id": "request-1", "status": "awaiting_computer_use",
        "computer_use_enabled": True, "computer_use_operation_id": operation.operation_id,
        "computer_use_operation_action_id": "b" * 32,
        "computer_use_execution_admitted": True,
    }
    return record, state


class OperationApprovedTextResolverTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUsePayloadStore(self.temp.name, max_payload_bytes=128)
        self.resolver = OperationApprovedTextResolver(self.store)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def resolve(self, record, state):
        return self.resolver(
            operation_record=record, request_state=state,
            conversation_id="c" * 32, request_id="request-1",
        )

    def test_resolves_exact_digest_bound_request_owned_text(self):
        record, state = _context(self.store, "Approved ✓")
        self.assertEqual(self.resolve(record, state), "Approved ✓")

    def test_resolves_text_binding_for_a_compound_operation(self):
        record, state = _context(self.store, "Approved ✓", compound=True)
        self.assertEqual(self.resolve(record, state), "Approved ✓")

    def test_rejects_approved_operation_before_action_execution_admission(self):
        record, state = _context(self.store)
        record["status"] = "approved"
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_unapproved_operation(self):
        record, state = _context(self.store)
        record["status"] = "pending"
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_operation_digest_mismatch(self):
        record, state = _context(self.store)
        record["operation_digest"] = "0" * 64
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_missing_request_action_fence(self):
        record, state = _context(self.store)
        state["computer_use_enabled"] = False
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_multiple_content_bindings(self):
        record, state = _context(self.store)
        envelope = dict(record["envelope"])
        envelope["content_bindings"] = envelope["content_bindings"] * 2
        record["envelope"] = envelope
        record["operation_digest"] = _digest(envelope)
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_payload_metadata_not_matching_approved_binding(self):
        record, state = _context(self.store)
        envelope = dict(record["envelope"])
        binding = dict(envelope["content_bindings"][0])
        binding["sha256"] = "0" * 64
        envelope["content_bindings"] = [binding]
        record["envelope"] = envelope
        record["operation_digest"] = _digest(envelope)
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)

    def test_rejects_egress_payload(self):
        payload = self.store.stage(
            data=b"Hello", direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
            media_type="text/plain", source="agent", destination="desktop",
            request_id="request-1", sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
        )
        proposal = {
            "intent": {"goal": "Enter approved text", "success_conditions": ["text_entered"]},
            "scope": {
                "application_targets": ["com.example.editor"], "allowed_paths": [],
                "allowed_effects": ["ui.type_text"], "allowed_action_types": ["TYPE_TEXT"],
                "max_action_count": 1, "deadline_seconds": 60,
            },
            "action_plan": [{
                "action_type": "TYPE_TEXT",
                "target": {
                    "kind": "semantic_element", "role": "AXTextField",
                    "label": "Editor", "identifier": "editor",
                },
            }],
            "content_bindings": [{
                "content_id": payload.payload_ref, "media_type": "text/plain",
                "encoding": "utf-8", "byte_length": 5, "sha256": payload.sha256,
                "binding_mode": "exact",
            }],
            "visual_observation": {
                "local_capture_allowed": False, "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal, request_id="request-1", conversation_id="c" * 32,
            provider_id="local", model_id="local-model",
            workspace_root_id="workspace-1", policy_version="policy-v1",
        )
        record = {
            "operation_id": operation.operation_id, "approval_id": "a" * 32,
            "operation_digest": operation.operation_digest, "policy_version": operation.policy_version,
            "request_id": operation.request_id, "conversation_id": operation.conversation_id,
            "status": "approved", "envelope": operation.to_dict(),
            "action_ledger": [{
                "action_id": "b" * 32, "action_type": "TYPE_TEXT", "status": "admitted",
            }],
        }
        state = {
            "request_id": "request-1", "status": "awaiting_computer_use",
            "computer_use_enabled": True, "computer_use_operation_id": operation.operation_id,
            "computer_use_operation_action_id": "b" * 32,
            "computer_use_execution_admitted": True,
        }
        with self.assertRaises(ApprovedOperationTextError):
            self.resolve(record, state)
