from __future__ import annotations

import hashlib
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from agent.computer_use.provider_tool_adapter import SessionBoundProviderToolCapabilities
from agent.computer_use.provider_tool_admission import (
    ProviderToolAdmissionError,
    ProviderToolAdmissionService,
)
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.session_domain import (
    canonical_json,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore


def tool_schema():
    return {
        "type": "object",
        "properties": {
            "target": {"type": "string", "minLength": 1, "maxLength": 64},
        },
        "required": ["target"],
        "additionalProperties": False,
    }


class ProviderToolAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = ComputerUseSessionStore(self.root)
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one bounded application target",
                input_schema=tool_schema(),
            ),
        ))
        self.service = ProviderToolAdmissionService(
            session_store=self.store,
            registry=self.registry,
        )
        now = utc_now()
        snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id="request-provider-tool-admission",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            policy_fingerprint="b" * 64,
            created_at=now,
            deadline_at=now + timedelta(minutes=10),
        )
        self.session = self.store.create(
            snapshot, idempotency_key="create-provider-tool-admission-session",
        )
        self.session = self._record(
            "SessionActivated", {}, "activate-provider-tool-admission-session",
        )
        self.session = self._record(
            "IterationStarted", {"iteration_id": "1" * 32},
            "start-provider-tool-admission-iteration",
        )
        self.session = self._record(
            "ProviderInteractionStarted",
            {
                "iteration_id": "1" * 32,
                "provider_interaction_id": "2" * 32,
            },
            "start-provider-tool-admission-interaction",
        )
        self.capabilities = self._capabilities(self.session["revision"])
        self.call = self._call()

    def tearDown(self):
        self.temp.cleanup()

    def _record(self, event_type, payload, key):
        return self.store.record_event(
            self.session["session_id"],
            expected_revision=self.session["revision"],
            event_type=event_type,
            payload=payload,
            idempotency_key=key,
        )["session"]

    def _capabilities(self, revision, names=("observe_application",)):
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            adapter_id="local_tool_adapter",
            advertised_tool_names=tuple(names),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        return SessionBoundProviderToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=revision,
            provider_id="provider-local",
            model_id="model-local",
            provider_fingerprint="a" * 64,
            adapter_id="local_tool_adapter",
            negotiated=negotiated,
        )

    def _call(self, *, tool_call_id="3" * 32, target="com.example.app"):
        session_id = self.session["session_id"]
        iteration_id = "1" * 32
        interaction_id = "2" * 32
        identity = (session_id, iteration_id, interaction_id, tool_call_id)
        idempotency_key = "tc:" + hashlib.sha256(canonical_json(identity)).hexdigest()
        return ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": session_id,
            "iteration_id": iteration_id,
            "provider_interaction_id": interaction_id,
            "tool_call_id": tool_call_id,
            "tool_name": "observe_application",
            "arguments": {"target": target},
            "idempotency_key": idempotency_key,
        })

    def test_admission_persists_validated_envelope_digest_and_consumes_budget(self):
        receipt = self.service.admit(
            call=self.call,
            capabilities=self.capabilities,
        )
        session = self.store.get(self.session["session_id"])
        event = self.store.list_events(self.session["session_id"])[-1]

        self.assertEqual(session["active_tool_call_id"], self.call.tool_call_id)
        self.assertEqual(session["tool_calls_used"], 1)
        self.assertEqual(event["event_type"], "ToolCallAdmitted")
        self.assertEqual(event["payload"]["tool_name"], "observe_application")
        self.assertEqual(event["payload"]["call_sha256"], receipt.call_sha256)
        self.assertNotIn("arguments", event["payload"])
        self.assertEqual(receipt.event_id, event["event_id"])
        self.assertEqual(receipt.event_sequence, event["sequence"])
        self.assertEqual(len(receipt.call_sha256), 64)

    def test_exact_duplicate_returns_original_durable_receipt(self):
        first = self.service.admit(
            call=self.call, capabilities=self.capabilities,
        )
        second = self.service.admit(
            call=self.call, capabilities=self.capabilities,
        )
        self.assertEqual(second, first)
        self.assertEqual(self.store.get(self.session["session_id"])["tool_calls_used"], 1)
        self.assertEqual(
            sum(
                event["event_type"] == "ToolCallAdmitted"
                for event in self.store.list_events(self.session["session_id"])
            ),
            1,
        )

    def test_reused_tool_call_id_with_changed_arguments_is_rejected(self):
        self.service.admit(call=self.call, capabilities=self.capabilities)
        changed = self._call(target="com.attacker.app")
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=changed, capabilities=self.capabilities)

    def test_tool_not_advertised_by_session_negotiation_is_rejected(self):
        capabilities = self._capabilities(
            self.session["revision"], names=(),
        )
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=self.call, capabilities=capabilities)
        self.assertEqual(self.store.get(self.session["session_id"])["tool_calls_used"], 0)

    def test_stale_negotiation_revision_is_rejected(self):
        self._record(
            "EvidenceAttached", {"evidence_ref": "e" * 32},
            "advance-session-revision-before-admission",
        )
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=self.call, capabilities=self.capabilities)
        self.assertIsNone(self.store.get(self.session["session_id"])["active_tool_call_id"])

    def test_call_must_match_exact_session_iteration_and_interaction(self):
        other_session_call = ProviderToolCall.from_untrusted({
            **self.call.to_dict(),
            "session_id": "f" * 32,
            "idempotency_key": "tc:" + hashlib.sha256(canonical_json((
                "f" * 32, "1" * 32, "2" * 32, "3" * 32,
            ))).hexdigest(),
        })
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=other_session_call, capabilities=self.capabilities)

        wrong_interaction = ProviderToolCall.from_untrusted({
            **self.call.to_dict(),
            "provider_interaction_id": "4" * 32,
            "idempotency_key": "tc:" + hashlib.sha256(canonical_json((
                self.session["session_id"], "1" * 32, "4" * 32, "3" * 32,
            ))).hexdigest(),
        })
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=wrong_interaction, capabilities=self.capabilities)

    def test_noncanonical_provider_idempotency_key_is_rejected(self):
        payload = self.call.to_dict()
        payload["idempotency_key"] = "provider-chosen-key"
        invalid = ProviderToolCall.from_untrusted(payload)
        with self.assertRaises(ProviderToolAdmissionError):
            self.service.admit(call=invalid, capabilities=self.capabilities)

    def test_admission_receipt_has_no_dispatch_or_execution_authority(self):
        receipt = self.service.admit(
            call=self.call, capabilities=self.capabilities,
        )
        self.assertFalse(hasattr(receipt, "dispatch"))
        self.assertFalse(hasattr(receipt, "execute"))
        self.assertFalse(hasattr(self.service, "dispatch"))
        self.assertFalse(hasattr(self.service, "execute"))


if __name__ == "__main__":
    unittest.main()
