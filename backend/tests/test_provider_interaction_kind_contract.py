import inspect
import unittest

from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider


class ProviderInteractionKindContractTests(unittest.TestCase):
    def test_web_provider_send_exposes_interaction_kind(self):
        providers = (
            ChatGPTWebProvider,
            ClaudeWebProvider,
            CopilotWebProvider,
            GeminiWebProvider,
            PerplexityWebProvider,
        )
        for provider in providers:
            with self.subTest(provider=provider.__name__):
                parameter = inspect.signature(provider.send).parameters["interaction_kind"]
                self.assertEqual(parameter.default, "execution")
