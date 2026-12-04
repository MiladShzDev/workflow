from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_adapter import (
    ProviderToolAdapterError,
    SessionBoundProviderToolCapabilities,
)
from agent.computer_use.provider_tool_capabilities import (
    NegotiatedProviderToolCapabilities,
)
from agent.computer_use.provider_tool_adapter_bindings import (
    ProviderToolAdapterBinding,
    ProviderToolAdapterBindingError,
    ProviderToolAdapterRegistry,
)
from agent.computer_use.provider_tool_request_adapter import (
    AnthropicMessagesToolRequestAdapter,
    GeminiGenerateContentToolRequestAdapter,
    OllamaChatToolRequestAdapter,
    OpenAIChatCompletionsToolRequestAdapter,
)
from agent.computer_use.provider_tool_response_adapter import (
    AnthropicMessagesToolResponseAdapter,
    GeminiGenerateContentToolResponseAdapter,
    OllamaChatToolResponseAdapter,
    OpenAIChatCompletionsToolResponseAdapter,
)


class ProviderToolAdapterBindingsTests(unittest.TestCase):
    def test_default_registry_contains_only_supported_concrete_pairs(self):
        registry = ProviderToolAdapterRegistry()

        self.assertEqual(
            registry.adapter_ids,
            (
                "anthropic_messages_v1",
                "gemini_generate_content_v1",
                "ollama_chat_v1",
                "openai_chat_completions_v1",
            ),
        )
        self.assertIsInstance(
            registry.resolve("openai_chat_completions_v1").request_adapter,
            OpenAIChatCompletionsToolRequestAdapter,
        )
        self.assertIsInstance(
            registry.resolve("openai_chat_completions_v1").response_adapter,
            OpenAIChatCompletionsToolResponseAdapter,
        )
        self.assertIsInstance(
            registry.resolve("ollama_chat_v1").request_adapter,
            OllamaChatToolRequestAdapter,
        )
        self.assertIsInstance(
            registry.resolve("ollama_chat_v1").response_adapter,
            OllamaChatToolResponseAdapter,
        )

        self.assertIsInstance(
            registry.resolve("anthropic_messages_v1").request_adapter,
            AnthropicMessagesToolRequestAdapter,
        )
        self.assertIsInstance(
            registry.resolve("anthropic_messages_v1").response_adapter,
            AnthropicMessagesToolResponseAdapter,
        )
        self.assertIsInstance(
            registry.resolve("gemini_generate_content_v1").request_adapter,
            GeminiGenerateContentToolRequestAdapter,
        )
        self.assertIsInstance(
            registry.resolve("gemini_generate_content_v1").response_adapter,
            GeminiGenerateContentToolResponseAdapter,
        )

    def test_unknown_adapter_fails_closed(self):
        with self.assertRaises(ProviderToolAdapterBindingError):
            ProviderToolAdapterRegistry().resolve("untrusted_adapter_v9")

    def test_mismatched_request_and_response_adapters_are_rejected(self):
        with self.assertRaises(ProviderToolAdapterBindingError):
            ProviderToolAdapterBinding(
                adapter_id="openai_chat_completions_v1",
                request_adapter=OpenAIChatCompletionsToolRequestAdapter(),
                response_adapter=OllamaChatToolResponseAdapter(),
            )

    def test_duplicate_adapter_ids_are_rejected(self):
        binding = ProviderToolAdapterRegistry().resolve("ollama_chat_v1")
        with self.assertRaises(ProviderToolAdapterBindingError):
            ProviderToolAdapterRegistry((binding, binding))

    def test_mutable_binding_collection_is_rejected(self):
        with self.assertRaises(TypeError):
            ProviderToolAdapterRegistry([])

    def test_capability_resolution_requires_matching_negotiated_identity(self):
        registry = ProviderToolAdapterRegistry()
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="openai_chat_completions_v1",
            advertised_tool_names=(),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        capabilities = SessionBoundProviderToolCapabilities(
            session_id="b" * 32,
            session_revision=1,
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="openai_chat_completions_v1",
            negotiated=negotiated,
        )

        binding = registry.resolve_for_capabilities(capabilities)
        self.assertEqual(binding.adapter_id, capabilities.adapter_id)

    def test_capability_adapter_identity_drift_fails_closed(self):
        registry = ProviderToolAdapterRegistry()
        negotiated = NegotiatedProviderToolCapabilities(
            provider_id="provider_api",
            model_id="model-v1",
            provider_fingerprint="a" * 64,
            adapter_id="ollama_chat_v1",
            advertised_tool_names=(),
            unsupported_tool_names=(),
            incompatible_schema_versions=(),
        )
        with self.assertRaises(ProviderToolAdapterError):
            SessionBoundProviderToolCapabilities(
                session_id="b" * 32,
                session_revision=1,
                provider_id="provider_api",
                model_id="model-v1",
                provider_fingerprint="a" * 64,
                adapter_id="openai_chat_completions_v1",
                negotiated=negotiated,
            )


if __name__ == "__main__":
    unittest.main()
