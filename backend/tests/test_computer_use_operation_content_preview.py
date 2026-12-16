import hashlib
import tempfile
import unittest

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
from agent.computer_use.operation_content_preview import (
    OperationContentPreviewError,
    OperationContentPreviewResolver,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.payload_store import ComputerUsePayloadStore


def _context(store, text="Hello", *, compound=False):
    payload = store.stage(
        data=text.encode("utf-8"),
        direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
        media_type="text/plain",
        source="desktop",
        destination="local-operation-approval",
        request_id="request-1",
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
            "application_targets": ["com.example.editor"],
            "allowed_paths": [],
            "allowed_effects": (
                ["application.launch", "application.focus", "ui.type_text"]
                if compound else ["ui.type_text"]
            ),
            "allowed_action_types": (
                ["LAUNCH_APPLICATION", "FOCUS_APPLICATION", "TYPE_TEXT"]
                if compound else ["TYPE_TEXT"]
            ),
            "max_action_count": 3 if compound else 1,
            "deadline_seconds": 60,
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
            "content_id": payload.payload_ref,
            "media_type": payload.media_type,
            "encoding": "utf-8",
            "byte_length": payload.byte_length,
            "sha256": payload.sha256,
            "binding_mode": "exact",
        }],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }
    operation = ComputerUseOperation.from_proposal(
        proposal,
        request_id="request-1",
        conversation_id="c" * 32,
        provider_id="local",
        model_id="local-model",
        workspace_root_id="workspace-1",
        policy_version="policy-v1",
    )
    record = {
        "operation_id": operation.operation_id,
        "approval_id": "a" * 32,
        "operation_digest": operation.operation_digest,
        "policy_version": operation.policy_version,
        "request_id": operation.request_id,
        "conversation_id": operation.conversation_id,
        "status": "awaiting_user_approval",
        "envelope": operation.to_dict(),
    }
    state = {
        "request_id": "request-1",
        "status": "awaiting_computer_use",
        "computer_use_enabled": True,
        "computer_use_operation_id": operation.operation_id,
    }
    return record, state, payload


class OperationContentPreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ComputerUsePayloadStore(self.temp.name)
        self.addCleanup(self.store.close)
        self.resolver = OperationContentPreviewResolver(self.store)

    def test_returns_exact_text_for_pending_operation(self):
        record, state, payload = _context(self.store, "Approved ✓")
        preview = self.resolver.resolve(
            operation_record=record,
            request_state=state,
            conversation_id="c" * 32,
        )
        self.assertEqual(preview.text, "Approved ✓")
        self.assertEqual(preview.content_id, payload.payload_ref)
        self.assertEqual(preview.sha256, payload.sha256)
        self.assertEqual(preview.byte_length, payload.byte_length)

    def test_previews_exact_text_for_a_compound_operation(self):
        record, state, payload = _context(self.store, "Approved ✓", compound=True)
        preview = self.resolver.resolve(
            operation_record=record,
            request_state=state,
            conversation_id="c" * 32,
        )
        self.assertEqual(preview.text, "Approved ✓")
        self.assertEqual(preview.content_id, payload.payload_ref)

    def test_rejects_operation_after_user_decision(self):
        record, state, _ = _context(self.store)
        record["status"] = "approved"
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )

    def test_rejects_wrong_conversation_and_inactive_request(self):
        record, state, _ = _context(self.store)
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="d" * 32,
            )
        state["computer_use_operation_id"] = "0" * 32
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )

    def test_rejects_digest_tampering(self):
        record, state, _ = _context(self.store)
        record["envelope"]["intent"]["goal"] = "tampered"
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )

    def test_rejects_multiple_or_non_exact_bindings(self):
        record, state, _ = _context(self.store)
        record["envelope"]["content_bindings"].append(
            dict(record["envelope"]["content_bindings"][0])
        )
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )

    def test_rejects_restricted_payload(self):
        restricted = self.store.stage(
            data=b"secret",
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type="text/plain",
            source="desktop",
            destination="local-operation-approval",
            request_id="request-1",
            sensitivity=ComputerUseDataSensitivity.RESTRICTED,
        )
        record, state, _ = _context(self.store)
        binding = record["envelope"]["content_bindings"][0]
        binding.update({
            "content_id": restricted.payload_ref,
            "byte_length": restricted.byte_length,
            "sha256": restricted.sha256,
        })
        envelope = record["envelope"]
        digest_input = {
            "contract_version": "1.0",
            "policy_version": record["policy_version"],
            "operation": envelope,
        }
        import json
        record["operation_digest"] = hashlib.sha256(
            json.dumps(digest_input, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        ).hexdigest()
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )

    def test_rejects_oversized_text_binding(self):
        record, state, _ = _context(self.store)
        binding = record["envelope"]["content_bindings"][0]
        binding["byte_length"] = 41
        with self.assertRaises(OperationContentPreviewError):
            self.resolver.resolve(
                operation_record=record,
                request_state=state,
                conversation_id="c" * 32,
            )


if __name__ == "__main__":
    unittest.main()
