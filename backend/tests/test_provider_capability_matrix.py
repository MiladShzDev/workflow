from __future__ import annotations

import unittest

from agent.provider_capability_matrix import (
    supports_api_vision,
    supports_tool_adapter,
    tool_adapter_for_provider,
    vision_mode,
)
from agent.providers.models import ProviderType


class ProviderCapabilityMatrixTests(unittest.TestCase):
    def test_api_vision_is_protocol_scoped_not_model_name_allowlisted(self):
        self.assertTrue(supports_api_vision("openai_chat_completions", "any-configured-text-or-vision-model"))
        self.assertTrue(supports_api_vision("anthropic_messages", "custom-claude-deployment"))
        self.assertTrue(supports_api_vision("gemini_generate_content", "custom-gemini-deployment"))
        self.assertFalse(supports_api_vision("unknown_protocol", "model-v1"))
        self.assertFalse(supports_api_vision("openai_chat_completions", None))

    def test_local_ollama_vision_requires_live_probe(self):
        self.assertEqual(
            vision_mode(ProviderType.LOCAL, "ollama_chat_v1", "llava:latest"),
            "live_probe",
        )

    def test_local_gguf_and_webview_are_text_only_for_computer_use(self):
        self.assertEqual(
            vision_mode(ProviderType.LOCAL, "gguf", "model.gguf"),
            "unsupported",
        )
        self.assertEqual(
            vision_mode(ProviderType.WEB, "webview", "chatgpt_web"),
            "unsupported",
        )

    def test_tool_adapters_are_resolved_from_supported_wire_protocols(self):
        self.assertEqual(
            tool_adapter_for_provider(ProviderType.API, "openai_chat_completions"),
            "openai_chat_completions_v1",
        )
        self.assertEqual(
            tool_adapter_for_provider(ProviderType.API, "anthropic_messages"),
            "anthropic_messages_v1",
        )
        self.assertEqual(
            tool_adapter_for_provider(ProviderType.API, "gemini_generate_content"),
            "gemini_generate_content_v1",
        )
        self.assertEqual(
            tool_adapter_for_provider(ProviderType.LOCAL, "ollama_chat_v1"),
            "ollama_chat_v1",
        )
        self.assertIsNone(tool_adapter_for_provider(ProviderType.WEB, "openai_chat_completions"))
        self.assertIsNone(tool_adapter_for_provider(ProviderType.API, "unknown_protocol"))

    def test_tool_adapter_matrix_is_provider_type_specific(self):
        self.assertTrue(supports_tool_adapter(ProviderType.API, "openai_chat_completions_v1"))
        self.assertTrue(supports_tool_adapter(ProviderType.API, "anthropic_messages_v1"))
        self.assertTrue(supports_tool_adapter(ProviderType.API, "gemini_generate_content_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.API, "ollama_chat_v1"))
        self.assertTrue(supports_tool_adapter(ProviderType.LOCAL, "ollama_chat_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.LOCAL, "openai_chat_completions_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.WEB, "openai_chat_completions_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.CUSTOM, "ollama_chat_v1"))
        self.assertTrue(supports_tool_adapter("local", "ollama_chat_v1"))
        self.assertFalse(supports_tool_adapter("unknown_provider", "ollama_chat_v1"))


if __name__ == "__main__":
    unittest.main()
