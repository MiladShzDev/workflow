from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_adapter import (
    SessionBoundMediatorToolCapabilities,
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.provider_tool_intent import ProviderToolIntent
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_request_adapter import (
    AnthropicMessagesToolRequestAdapter,
    GeminiGenerateContentToolRequestAdapter,
    OllamaChatToolRequestAdapter,
    OpenAIChatCompletionsToolRequestAdapter,
)
from agent.computer_use.provider_tool_request_admission import (
    ProviderToolRequestAdmissionService,
)
from agent.computer_use.provider_tool_response_adapter import (
    AnthropicMessagesToolResponseAdapter,
    GeminiGenerateContentToolResponseAdapter,
    OllamaChatToolResponseAdapter,
    OpenAIChatCompletionsToolResponseAdapter,
    OpenAIStructuredOutputToolResponseAdapter,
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

    def test_all_native_protocol_pairs_share_provenance_and_request_admission(self):
        routes = (
            (
                "openai_chat_completions_v1",
                OpenAIChatCompletionsToolRequestAdapter,
                OpenAIChatCompletionsToolResponseAdapter,
                {
                    "choices": [{
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "tool_calls": [{
                                "id": "call_openai",
                                "type": "function",
                                "function": {
                                    "name": "observe_application",
                                    "arguments": '{"application_id":"com.apple.TextEdit"}',
                                },
                            }],
                        },
                    }],
                },
            ),
            (
                "anthropic_messages_v1",
                AnthropicMessagesToolRequestAdapter,
                AnthropicMessagesToolResponseAdapter,
                {
                    "stop_reason": "tool_use",
                    "content": [{
                        "type": "tool_use",
                        "id": "toolu_anthropic",
                        "name": "observe_application",
                        "input": {"application_id": "com.apple.TextEdit"},
                    }],
                },
            ),
            (
                "gemini_generate_content_v1",
                GeminiGenerateContentToolRequestAdapter,
                GeminiGenerateContentToolResponseAdapter,
                {
                    "candidates": [{
                        "finishReason": "STOP",
                        "content": {"parts": [{
                            "functionCall": {
                                "name": "observe_application",
                                "args": {"application_id": "com.apple.TextEdit"},
                            },
                        }]},
                    }],
                },
            ),
            (
                "ollama_chat_v1",
                OllamaChatToolRequestAdapter,
                OllamaChatToolResponseAdapter,
                {
                    "message": {
                        "role": "assistant",
                        "tool_calls": [{
                            "function": {
                                "name": "observe_application",
                                "arguments": {"application_id": "com.apple.TextEdit"},
                            },
                        }],
                    },
                    "done": True,
                },
            ),
        )

        for adapter_id, request_type, response_type, response in routes:
            with self.subTest(adapter_id=adapter_id):
                capabilities = SessionBoundProviderToolCapabilities(
                    session_id=self.session["session_id"],
                    session_revision=self.session["revision"],
                    provider_id=self.session["provider_id"],
                    model_id=self.session["model_id"],
                    provider_fingerprint=self.session["provider_fingerprint"],
                    adapter_id=adapter_id,
                    negotiated=NegotiatedProviderToolCapabilities(
                        provider_id=self.session["provider_id"],
                        model_id=self.session["model_id"],
                        provider_fingerprint=self.session["provider_fingerprint"],
                        adapter_id=adapter_id,
                        advertised_tool_names=("observe_application",),
                        unsupported_tool_names=(),
                        incompatible_schema_versions=(),
                    ),
                )
                declarations = request_type().build_tool_declarations(
                    capabilities=capabilities,
                    registry=self.registry,
                )
                self.assertEqual(len(declarations), 1)
                self.assertIn("observe_application", str(declarations[0]))

                admission_service = _Admission()
                ingress = ProviderToolResponseIngress(
                    adapter=response_type(),
                    request_admission=admission_service,
                )
                result = ingress.admit_response(
                    response=response,
                    context=self.context,
                    capabilities=capabilities,
                    session_snapshot=self.session,
                    task_prompt_sha256="2" * 64,
                    task_projection_sha256="3" * 64,
                    schema_registry=self.registry,
                )

                self.assertIsNotNone(result)
                self.assertEqual(result.intent.origin, "native_provider")
                self.assertEqual(result.intent.request_id, "request-1")
                self.assertEqual(result.intent.primary_provider_id, "provider-primary")
                self.assertEqual(result.intent.primary_model_id, "model-primary")
                self.assertEqual(result.call.tool_name, "observe_application")
                self.assertEqual(
                    result.call.to_dict()["arguments"],
                    {"application_id": "com.apple.TextEdit"},
                )
                self.assertEqual(result.admission, "durable-admission-receipt")
                self.assertEqual(len(admission_service.calls), 1)
                self.assertIs(admission_service.calls[0][1], capabilities)

    def test_structured_output_intent_uses_same_provenance_and_request_admission(self):
        capabilities = SessionBoundProviderToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=self.session["revision"],
            provider_id=self.session["provider_id"],
            model_id=self.session["model_id"],
            provider_fingerprint=self.session["provider_fingerprint"],
            adapter_id="openai_chat_completions_v1",
            negotiated=NegotiatedProviderToolCapabilities(
                provider_id=self.session["provider_id"],
                model_id=self.session["model_id"],
                provider_fingerprint=self.session["provider_fingerprint"],
                adapter_id="openai_chat_completions_v1",
                advertised_tool_names=("observe_application",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            ),
            tool_call_mode="structured_output",
        )
        admission_service = _Admission()
        ingress = ProviderToolResponseIngress(
            adapter=OpenAIStructuredOutputToolResponseAdapter(
                self.registry,
                allowed_tool_names=("observe_application",),
            ),
            request_admission=admission_service,
        )
        result = ingress.admit_response(
            response={
                "choices": [{
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": (
                            '{"intent":{"tool_name":"observe_application",'
                            '"tool_schema_version":"1.0",'
                            '"arguments":{"application_id":"com.apple.TextEdit"}}}'
                        ),
                    },
                }],
            },
            context=self.context,
            capabilities=capabilities,
            session_snapshot=self.session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            schema_registry=self.registry,
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.intent.origin, "structured_output")
        self.assertEqual(result.intent.request_id, "request-1")
        self.assertEqual(result.call.tool_name, "observe_application")
        self.assertEqual(result.admission, "durable-admission-receipt")
        self.assertEqual(len(admission_service.calls), 1)
        self.assertIs(admission_service.calls[0][1], capabilities)

    def test_mediator_intent_uses_shared_ingress_and_request_admission(self):
        from types import SimpleNamespace

        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            config_revision="mediator-revision-1",
        )
        capabilities = SessionBoundMediatorToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=self.session["revision"],
            provider_id=self.session["provider_id"],
            model_id=self.session["model_id"],
            provider_fingerprint=self.session["provider_fingerprint"],
            advertised_tool_names=("observe_application",),
        )
        intent = ProviderToolIntent.from_mediator_call(
            call=self.call,
            session=self.session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            tool_definition=self.registry.resolve("observe_application"),
            mediator_profile=profile,
        )
        admission_service = _Admission()
        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=admission_service,
        )
        result = ingress.admit_mediator_intent(
            intent=intent,
            mediator_profile=profile,
            context=self.context,
            capabilities=capabilities,
            session_snapshot=self.session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            schema_registry=self.registry,
        )
        self.assertEqual(result.intent.origin, "mediator")
        self.assertEqual(result.intent.primary_provider_id, "provider-primary")
        self.assertEqual(result.intent.mediator_provider_id, "provider-mediator")
        self.assertEqual(result.admission, "durable-admission-receipt")
        self.assertEqual(len(admission_service.calls), 1)
        self.assertIs(admission_service.calls[0][1], capabilities)

    def test_mediator_ingress_rejects_profile_drift_before_admission(self):
        from types import SimpleNamespace

        profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-mediator",
            model_id="model-mediator",
            provider_fingerprint="5" * 64,
            config_revision="mediator-revision-1",
        )
        capabilities = SessionBoundMediatorToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=self.session["revision"],
            provider_id=self.session["provider_id"],
            model_id=self.session["model_id"],
            provider_fingerprint=self.session["provider_fingerprint"],
            advertised_tool_names=("observe_application",),
        )
        intent = ProviderToolIntent.from_mediator_call(
            call=self.call,
            session=self.session,
            task_prompt_sha256="2" * 64,
            task_projection_sha256="3" * 64,
            tool_definition=self.registry.resolve("observe_application"),
            mediator_profile=profile,
        )
        admission_service = _Admission()
        ingress = ProviderToolResponseIngress(
            adapter=None,
            request_admission=admission_service,
        )
        changed_profile = SimpleNamespace(
            role="mediator",
            provider_id="provider-other",
            model_id="model-mediator",
            provider_fingerprint="6" * 64,
            config_revision="mediator-revision-2",
        )
        with self.assertRaises(ProviderToolResponseIngressError):
            ingress.admit_mediator_intent(
                intent=intent,
                mediator_profile=changed_profile,
                context=self.context,
                capabilities=capabilities,
                session_snapshot=self.session,
                task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64,
                schema_registry=self.registry,
            )
        self.assertEqual(admission_service.calls, [])

    def test_decoder_mode_must_match_the_trusted_capability_lease(self):
        structured_capabilities = SessionBoundProviderToolCapabilities(
            session_id=self.session["session_id"],
            session_revision=self.session["revision"],
            provider_id=self.session["provider_id"],
            model_id=self.session["model_id"],
            provider_fingerprint=self.session["provider_fingerprint"],
            adapter_id="openai_chat_completions_v1",
            negotiated=self.capabilities.negotiated,
            tool_call_mode="structured_output",
        )
        with self.assertRaises(ProviderToolResponseIngressError):
            self.ingress.admit_response(
                response={},
                context=self.context,
                capabilities=structured_capabilities,
                session_snapshot=self.session,
                task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64,
                schema_registry=self.registry,
            )
        self.assertEqual(self.admission.calls, [])

        structured_ingress = ProviderToolResponseIngress(
            adapter=OpenAIStructuredOutputToolResponseAdapter(
                self.registry,
                allowed_tool_names=("observe_application",),
            ),
            request_admission=self.admission,
        )
        with self.assertRaises(ProviderToolResponseIngressError):
            structured_ingress.admit_response(
                response={},
                context=self.context,
                capabilities=self.capabilities,
                session_snapshot=self.session,
                task_prompt_sha256="2" * 64,
                task_projection_sha256="3" * 64,
                schema_registry=self.registry,
            )
        self.assertEqual(self.admission.calls, [])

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
