from __future__ import annotations

import hashlib
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_admission import ProviderToolAdmissionService
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionError,
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.session_domain import (
    canonical_json,
    create_session_snapshot,
    new_session_id,
    utc_now,
)
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class ProviderToolRequestAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.request_manager = RequestStateManager(RequestStore(str(root / "requests")))
        self.session_store = ComputerUseSessionStore(root / "sessions")
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one bounded application",
                input_schema={
                    "type": "object",
                    "properties": {"application_id": {
                        "type": "string", "minLength": 1, "maxLength": 128,
                    }},
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        self.admission = ProviderToolAdmissionService(
            session_store=self.session_store,
            registry=self.registry,
        )
        self.request_id = "request-provider-tool-request-admission"
        self.conversation_id = "c" * 32
        self.provider_id = "provider_api"
        self.model_id = "model-v1"
        self.fingerprint = "a" * 64
        self.request_manager.create(
            self.request_id,
            self.provider_id,
            "Observe the target application",
            computer_use_enabled=True,
            conversation_id=self.conversation_id,
            computer_use_provider_id=self.provider_id,
            computer_use_model_id=self.model_id,
            computer_use_provider_fingerprint=self.fingerprint,
            computer_use_deadline_seconds=600,
        )
        self.request_manager.update_status(self.request_id, "queued")
        self.request_manager.update_status(self.request_id, "running")

        now = utc_now()
        snapshot = create_session_snapshot(
            session_id=new_session_id(),
            request_id=self.request_id,
            conversation_id=self.conversation_id,
            provider_id=self.provider_id,
            model_id=self.model_id,
            provider_fingerprint=self.fingerprint,
            policy_fingerprint="b" * 64,
            created_at=now,
            deadline_at=now + timedelta(minutes=5),
        )
        self.session = self.session_store.create(
            snapshot, idempotency_key="create-provider-tool-request-session",
        )
        self._record("SessionActivated", {}, "activate-session")
        self._record(
            "IterationStarted", {"iteration_id": "1" * 32}, "start-iteration",
        )
        self.session = self._record(
            "ProviderInteractionStarted",
            {"iteration_id": "1" * 32, "provider_interaction_id": "2" * 32},
            "start-provider-interaction",
        )
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id=self.provider_id,
            model_id=self.model_id,
            provider_fingerprint=self.fingerprint,
            adapter_id="api_tool_adapter",
            advertised_tool_names=("observe_application",),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        self.capabilities = SessionBoundProviderToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=self.session["revision"],
            provider_id=self.provider_id,
            model_id=self.model_id,
            provider_fingerprint=self.fingerprint,
            adapter_id="api_tool_adapter",
            negotiated=negotiated,
        )
        self.call = self._make_call()
        self.service = ProviderToolRequestAdmissionService(
            request_state_manager=self.request_manager,
            session_store=self.session_store,
            admission_service=self.admission,
        )

    def tearDown(self):
        self.temp.cleanup()

    def _record(self, event_type, payload, key):
        current = self.session_store.get(self.session["session_id"])
        return self.session_store.record_event(
            current["session_id"],
            expected_revision=current["revision"],
            event_type=event_type,
            payload=payload,
            idempotency_key=key,
        )["session"]

    def _make_call(self):
        session_id = self.session["session_id"]
        identity = (session_id, "1" * 32, "2" * 32, "3" * 32)
        return ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": session_id,
            "iteration_id": "1" * 32,
            "provider_interaction_id": "2" * 32,
            "tool_call_id": "3" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.example.app"},
            "idempotency_key": "tc:" + hashlib.sha256(canonical_json(identity)).hexdigest(),
        })

    def test_admission_requires_and_preserves_exact_active_request_binding(self):
        receipt = self.service.admit(call=self.call, capabilities=self.capabilities)

        self.assertEqual(receipt.session_id, self.session["session_id"])
        self.assertEqual(
            self.session_store.get(self.session["session_id"])["active_tool_call_id"],
            self.call.tool_call_id,
        )
        self.assertIs(
            self.request_manager.get(self.request_id).get("computer_use_execution_admitted"),
            None,
        )

    def test_terminal_request_rejects_before_session_admission(self):
        self.request_manager.update_status(self.request_id, "failed")

        with self.assertRaises(ProviderToolRequestAdmissionError):
            self.service.admit(call=self.call, capabilities=self.capabilities)

        current = self.session_store.get(self.session["session_id"])
        self.assertIsNone(current["active_tool_call_id"])
        self.assertEqual(current["tool_calls_used"], 0)

    def test_request_identity_drift_rejects_before_session_admission(self):
        state = self.request_manager.requests[self.request_id].copy()
        state["computer_use_provider_fingerprint"] = "f" * 64
        self.request_manager.store.save(self.request_id, state)
        self.request_manager.requests[self.request_id] = state

        with self.assertRaises(ProviderToolRequestAdmissionError):
            self.service.admit(call=self.call, capabilities=self.capabilities)

        self.assertEqual(
            self.session_store.get(self.session["session_id"])["tool_calls_used"],
            0,
        )

    def test_request_cancellation_state_is_not_an_admission_path(self):
        self.request_manager.update_status(self.request_id, "cancelled")

        with self.assertRaises(ProviderToolRequestAdmissionError):
            self.service.admit(call=self.call, capabilities=self.capabilities)

        self.assertEqual(
            self.session_store.get(self.session["session_id"])["tool_calls_used"],
            0,
        )


if __name__ == "__main__":
    unittest.main()
