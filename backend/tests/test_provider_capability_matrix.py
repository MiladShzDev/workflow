from __future__ import annotations

import unittest

from agent.provider_capability_matrix import (
    supports_api_vision,
    supports_tool_adapter,
    vision_mode,
)
from agent.providers.models import ProviderType


class ProviderCapabilityMatrixTests(unittest.TestCase):
    def test_api_vision_requires_exact_protocol_and_model_pair(self):
        self.assertTrue(supports_api_vision("openai_chat_completions", "gpt-4o-mini"))
        self.assertTrue(supports_api_vision("anthropic_messages", "claude-sonnet-4-20250514"))
        self.assertTrue(supports_api_vision("gemini_generate_content", "gemini-2.5-flash"))
        self.assertFalse(supports_api_vision("openai_chat_completions", "gpt-4o-mini-latest"))
        self.assertFalse(supports_api_vision("unknown_protocol", "gpt-4o"))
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

    def test_tool_adapter_matrix_is_provider_type_specific(self):
        self.assertTrue(supports_tool_adapter(ProviderType.API, "openai_chat_completions_v1"))
        self.assertTrue(supports_tool_adapter(ProviderType.API, "ollama_chat_v1"))
        self.assertTrue(supports_tool_adapter(ProviderType.LOCAL, "ollama_chat_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.LOCAL, "openai_chat_completions_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.WEB, "openai_chat_completions_v1"))
        self.assertFalse(supports_tool_adapter(ProviderType.CUSTOM, "ollama_chat_v1"))
        self.assertTrue(supports_tool_adapter("local", "ollama_chat_v1"))
        self.assertFalse(supports_tool_adapter("unknown_provider", "ollama_chat_v1"))


if __name__ == "__main__":
    unittest.main()
