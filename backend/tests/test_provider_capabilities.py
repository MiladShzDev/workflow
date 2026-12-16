import unittest

from agent.providers.capabilities import (
    get_capabilities,
    has_capability,
    providers_for_capability,
)
from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider


class ProviderCapabilitySourceOfTruthTests(unittest.TestCase):

    def test_provider_capabilities_match_canonical_source(self):
        providers = [
            ChatGPTWebProvider(),
            ClaudeWebProvider(),
            GeminiWebProvider(),
            CopilotWebProvider(),
            PerplexityWebProvider(),
        ]

        for provider in providers:
            self.assertEqual(
                provider.capabilities(),
                get_capabilities(provider.name),
            )

    def test_capability_lookup_is_canonical(self):
        self.assertTrue(
            has_capability(
                "chatgpt_web",
                "coding",
            )
        )

        self.assertTrue(
            has_capability(
                "chatgpt_web",
                "search",
            )
        )

        self.assertTrue(has_capability("gemini_web", "image-generation"))
        self.assertTrue(has_capability("claude_web", "vision"))
        self.assertTrue(has_capability("chatgpt_web", "multimodal-input"))

        self.assertEqual(
            providers_for_capability(
                "coding"
            ),
            [
                "chatgpt_web",
                "claude_web",
                "gemini_web",
                "copilot_web",
            ],
        )

    def test_unknown_provider_has_no_capabilities(self):
        self.assertEqual(
            get_capabilities(
                "unknown_provider"
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
