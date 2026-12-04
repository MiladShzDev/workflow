from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_adapter import SessionBoundProviderToolCapabilities
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)
from agent.computer_use.provider_tool_request_adapter import (
    AnthropicMessagesToolRequestAdapter,
    GeminiGenerateContentToolRequestAdapter,
    OllamaChatToolRequestAdapter,
    OpenAIChatCompletionsToolRequestAdapter,
    ProviderToolRequestAdapterError,
)


class ProviderToolRequestAdapterTests(unittest.TestCase):
    def setUp(self):
        self.registry = ProviderToolSchemaRegistry((
            ProviderToolDefinition.from_trusted(
                name="observe_application",
                description="Observe one bounded application",
                input_schema={
                    "type": "object",
                    "properties": {
                        "application_id": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": 128,
                        },
                    },
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
            ProviderToolDefinition.from_trusted(
                name="focus_application",
                description="Focus one approved application",
                input_schema={
                    "type": "object",
                    "properties": {
                        "application_id": {"type": "string", "minLength": 1},
                    },
                    "required": ["application_id"],
                    "additionalProperties": False,
                },
            ),
        ))
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            advertised_tool_names=("observe_application",),
            unsupported_tool_names=("focus_application",),
            incompatible_schema_versions=(),
        )
        self.capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=negotiated,
        )

    def test_openai_projection_contains_only_negotiated_trusted_tools(self):
        declarations = OpenAIChatCompletionsToolRequestAdapter().build_tool_declarations(
            capabilities=self.capabilities,
            registry=self.registry,
        )
        self.assertEqual(len(declarations), 1)
        self.assertEqual(declarations[0]["type"], "function")
        self.assertEqual(
            declarations[0]["function"]["name"],
            "observe_application",
        )
        self.assertEqual(
            declarations[0]["function"]["parameters"],
            self.registry.resolve("observe_application").input_schema,
        )

    def test_anthropic_and_gemini_project_native_function_declarations(self):
        for adapter_id, adapter_type, expected_key in (
            ("anthropic_messages_v1", AnthropicMessagesToolRequestAdapter, "input_schema"),
            ("gemini_generate_content_v1", GeminiGenerateContentToolRequestAdapter, "parameters"),
        ):
            negotiated = NegotiatedProviderToolCapabilities(
                provider_id="provider_api",
                model_id="model-v1",
                provider_fingerprint="b" * 64,
                adapter_id=adapter_id,
                advertised_tool_names=("observe_application",),
                unsupported_tool_names=(),
                incompatible_schema_versions=(),
            )
            capabilities = SessionBoundProviderToolCapabilities(
                session_id="a" * 32,
                session_revision=4,
                provider_id="provider_api",
                model_id="model-v1",
                provider_fingerprint="b" * 64,
                adapter_id=adapter_id,
                negotiated=negotiated,
            )
            declarations = adapter_type().build_tool_declarations(
                capabilities=capabilities,
                registry=self.registry,
            )
            self.assertEqual(len(declarations), 1)
            self.assertEqual(declarations[0]["name"], "observe_application")
            self.assertIn(expected_key, declarations[0])
            self.assertEqual(
                declarations[0][expected_key],
                self.registry.resolve("observe_application").input_schema,
            )

    def test_ollama_projection_requires_matching_adapter_lease(self):
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_local",
            model_id="model-v1",
            provider_fingerprint="c" * 64,
            adapter_id="ollama_chat_v1",
            advertised_tool_names=("observe_application",),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider_local",
            model_id="model-v1",
            provider_fingerprint="c" * 64,
            adapter_id="ollama_chat_v1",
            negotiated=negotiated,
        )
        declarations = OllamaChatToolRequestAdapter().build_tool_declarations(
            capabilities=capabilities,
            registry=self.registry,
        )
        self.assertEqual(declarations[0]["function"]["name"], "observe_application")

    def test_adapter_mismatch_fails_closed(self):
        with self.assertRaises(ProviderToolRequestAdapterError):
            OllamaChatToolRequestAdapter().build_tool_declarations(
                capabilities=self.capabilities,
                registry=self.registry,
            )

    def test_negotiated_tool_missing_from_registry_fails_closed(self):
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            advertised_tool_names=("unregistered_tool",),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=negotiated,
        )
        with self.assertRaises(ProviderToolRequestAdapterError):
            OpenAIChatCompletionsToolRequestAdapter().build_tool_declarations(
                capabilities=capabilities,
                registry=self.registry,
            )

    def test_returned_schema_is_defensive_copy(self):
        declarations = OpenAIChatCompletionsToolRequestAdapter().build_tool_declarations(
            capabilities=self.capabilities,
            registry=self.registry,
        )
        declarations[0]["function"]["parameters"]["properties"]["application_id"]["type"] = "integer"
        self.assertEqual(
            self.registry.resolve("observe_application").input_schema["properties"]["application_id"]["type"],
            "string",
        )

    def test_empty_negotiation_advertises_no_tools(self):
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            advertised_tool_names=(),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        capabilities = SessionBoundProviderToolCapabilities(
            session_id="a" * 32,
            session_revision=4,
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="b" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=negotiated,
        )
        self.assertEqual(
            OpenAIChatCompletionsToolRequestAdapter().build_tool_declarations(
                capabilities=capabilities,
                registry=self.registry,
            ),
            (),
        )
