from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_adapter import (
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.provider_tool_response_adapter import (
    ProviderToolResponseContext,
)
from agent.computer_use.provider_tool_response_ingress import (
    ProviderToolResponseIngress,
    ProviderToolResponseIngressError,
)


class _ResponseAdapter:
    adapter_id = "openai_chat_completions_v1"

    def __init__(self, call: ProviderToolCall):
        self.call = call

    def parse_tool_calls(self, *, response, context):
        return (self.call,)


class _Admission(ProviderToolRequestAdmissionService):
    def __init__(self):
        self.calls = []

    def admit(self, *, call, capabilities):
        self.calls.append((call, capabilities))
        return "durable-admission-receipt"


class ProviderToolResponseIngressProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.session = {
            "request_id": "request-1",
            "session_id": "a" * 32,
            "revision": 7,
            "provider_id": "provider-primary",
            "model_id": "model-primary",
            "provider_fingerprint": "1" * 64,
            "status": "active",
            "cancellation_state": "not_cancelled",
            "deadline_at": "2099-01-01T00:00:00+00:00",
            "active_iteration_id": "b" * 32,
            "active_provider_interaction_id": "c" * 32,
            "active_tool_call_id": None,
            "task_postcondition_manifest": {"task_sha256": "2" * 64},
        }
        self.call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:test",
        })
        self.capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=7,
            provider_id="provider-primary",
            model_id="model-primary",
            provider_fingerprint="1" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=NegotiatedProviderToolCapabilities(
                provider_id="provider-primary",
                model_id="model-primary",
                provider_fingerprint="1" * 64,
                adapter_id="openai_chat_completions_v1",
                advertised_tool_names=("observe_application",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            ),
        )
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe the selected application",
                input_schema={
                    "type": "object",
                    "properties": {"application_id": {"type": "string", "maxLength": 128}},
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        self.admission = _Admission()
        self.ingress = ProviderToolResponseIngress(
            adapter=_ResponseAdapter(self.call),
            request_admission=self.admission,
        )
        self.context = ProviderToolResponseContext(
            session_id="a" * 32,
            iteration_id="b" * 32,
            provider_interaction_id="c" * 32,
        )

    def test_native_intent_is_verified_before_existing_admission(self):
        result = self.ingress.admit_response(
            response={"provider": "untrusted"},
            context=self.context,
            capabilities=self.capabilities,
            session_snapshot=self.session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            schema_registry=self.registry,
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.intent.origin, "native_provider")
        self.assertEqual(result.intent.request_id, "request-1")
        self.assertEqual(result.admission, "durable-admission-receipt")
        self.assertEqual(len(self.admission.calls), 1)
        self.assertEqual(self.admission.calls[0][0], self.call)

    def test_stale_session_task_digest_fails_before_admission(self):
        with self.assertRaises(ProviderToolResponseIngressError):
            self.ingress.admit_response(
                response={"provider": "untrusted"},
                context=self.context,
                capabilities=self.capabilities,
                session_snapshot=self.session,
                task_prompt_sha256="9" * 64,
                task_projection_sha256="3" * 64,
                schema_registry=self.registry,
            )
        self.assertEqual(self.admission.calls, [])


if __name__ == "__main__":
    unittest.main()
