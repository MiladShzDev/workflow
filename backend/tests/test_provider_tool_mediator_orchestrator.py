from __future__ import annotations

import hashlib
import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from agent.computer_use.provider_tool_adapter import (
    ProviderToolAdapterError,
    SessionBoundMediatorToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_intent import (
    ProviderToolIntent,
    ProviderToolIntentError,
)
from agent.computer_use.provider_tool_mediator_orchestrator import (
    ProviderToolMediatorOrchestrationError,
    ProviderToolMediatorProjection,
    _parse_intent,
)
from agent.computer_use.provider_tool_registry import ProviderToolDefinition
from agent.computer_use.session_domain import canonical_json


class ProviderToolMediatorOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            protocol="openai_chat_completions",
            config_revision="revision-1",
        )

    def _openai_response(self, content: str):
        return {
            "choices": [{
                "finish_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": content,
                    "refusal": None,
                    "tool_calls": [],
                },
            }],
        }

    def test_parser_accepts_exactly_one_canonical_intent(self):
        raw = (
            '{"schema_version":"1.0","intent":{"tool_name":"observe_application",'
            '"tool_schema_version":"1.0","arguments":{"application_id":"com.apple.TextEdit"}}}'
        )
        name, version, arguments = _parse_intent(self.profile, self._openai_response(raw))
        self.assertEqual(name, "observe_application")
        self.assertEqual(version, "1.0")
        self.assertEqual(arguments, {"application_id": "com.apple.TextEdit"})

    def test_parser_rejects_duplicate_keys_and_extra_envelope_fields(self):
        duplicate = (
            '{"schema_version":"1.0","intent":{"tool_name":"observe_application",'
            '"tool_name":"propose_operation","tool_schema_version":"1.0","arguments":{}}}'
        )
        extra = (
            '{"schema_version":"1.0","intent":{"tool_name":"observe_application",'
            '"tool_schema_version":"1.0","arguments":{}},"extra":true}'
        )
        for raw in (duplicate, extra):
            with self.subTest(raw=raw), self.assertRaises(ProviderToolMediatorOrchestrationError):
                _parse_intent(self.profile, self._openai_response(raw))

    def test_parser_rejects_multiple_choices_partial_and_oversized_output(self):
        valid = self._openai_response('{"schema_version":"1.0","intent":{}}')
        multiple = {"choices": valid["choices"] * 2}
        partial = {
            "choices": [{
                "finish_reason": "length",
                "message": {"role": "assistant", "content": "{}", "tool_calls": []},
            }],
        }
        oversized = self._openai_response(" " * 8_193)
        for response in (multiple, partial, oversized):
            with self.subTest(response=response), self.assertRaises(ProviderToolMediatorOrchestrationError):
                _parse_intent(self.profile, response)

    def test_projection_is_digest_bound_and_bounded(self):
        encoded = canonical_json({"task": "focus TextEdit", "tools": []})
        projection = ProviderToolMediatorProjection(
            encoded=encoded,
            sha256=hashlib.sha256(encoded).hexdigest(),
            allowed_tool_names=("observe_application",),
        )
        self.assertEqual(projection.sha256, hashlib.sha256(projection.encoded).hexdigest())
        with self.assertRaises(ProviderToolMediatorOrchestrationError):
            ProviderToolMediatorProjection(
                encoded=b"x" * 8_193,
                sha256=hashlib.sha256(b"x" * 8_193).hexdigest(),
                allowed_tool_names=("observe_application",),
            )

    def test_mediator_intent_factory_binds_primary_and_mediator_identities(self):
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        definition = ProviderToolDefinition.from_trusted(
            name="observe_application",
            description="Observe the Task-authorized application",
            input_schema={
                "type": "object",
                "properties": {"application_id": {"type": "string", "maxLength": 256}},
                "required": ["application_id"],
                "additionalProperties": False,
            },
        )
        call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:" + hashlib.sha256(canonical_json((
                "a" * 32, "b" * 32, "c" * 32, "d" * 32,
            ))).hexdigest(),
        })
        intent = ProviderToolIntent.from_mediator_call(
            call=call,
            session=session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            tool_definition=definition,
            mediator_profile=self.profile,
        )
        self.assertEqual(intent.origin, "mediator")
        self.assertEqual(intent.primary_provider_id, "provider-primary")
        self.assertEqual(intent.mediator_provider_id, "provider-mediator")
        self.assertEqual(intent.mediator_config_revision, "revision-1")

    def test_mediator_capability_lease_is_bound_to_primary_session_revision(self):
        lease = SessionBoundMediatorToolCapabilities(
            session_id="a" * 32,
            session_revision=7,
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="1" * 64,
            advertised_tool_names=("observe_application",),
        )
        session = {
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "status": "active",
            "cancellation_state": "not_cancelled",
            "deadline_at": (datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
        }
        lease.assert_current_session(session)
        session["revision"] = 8
        with self.assertRaises(ProviderToolAdapterError):
            lease.assert_current_session(session)

    def test_mediator_intent_factory_rejects_primary_impersonation(self):
        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="1" * 64,
            config_revision="revision-1",
        )
        session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        definition = ProviderToolDefinition.from_trusted(
            name="observe_application",
            description="Observe",
            input_schema={
                "type": "object",
                "properties": {"application_id": {"type": "string"}},
                "required": ["application_id"],
                "additionalProperties": False,
            },
        )
        call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0", "session_id": "a" * 32,
            "iteration_id": "b" * 32, "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32, "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:" + hashlib.sha256(canonical_json((
                "a" * 32, "b" * 32, "c" * 32, "d" * 32,
            ))).hexdigest(),
        })
        with self.assertRaises(ProviderToolIntentError):
            ProviderToolIntent.from_mediator_call(
                call=call, session=session, task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64, tool_definition=definition,
                mediator_profile=profile,
            )


if __name__ == "__main__":
    unittest.main()
