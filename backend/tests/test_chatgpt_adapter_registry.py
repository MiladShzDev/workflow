import unittest
from datetime import datetime, timezone

from agent.providers.adapter_registry import ProviderAdapterRegistry
from agent.providers.adapters.chatgpt import ChatGPTRuntimeAdapter
from agent.providers.intelligence import (
    CapabilityEvidence,
    EvidenceSource,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.profiles.chatgpt import build_chatgpt_profile


class ChatGPTAdapterRegistryTests(unittest.TestCase):

    def test_chatgpt_text_generation_profile_can_bind_to_registry(self):
        definition = ProviderDefinition(
            id="chatgpt_web",
            display_name="ChatGPT Web",
            provider_type=ProviderType.WEB,
        )
        evidence = (
            CapabilityEvidence(
                provider_id="chatgpt_web",
                capability="text-generation",
                source=EvidenceSource.TASK_OUTCOME,
                confidence=1.0,
                observed_at=datetime.now(timezone.utc),
                evidence_id="chatgpt-text-generation-registry-1",
                success=True,
            ),
        )
        profile = build_chatgpt_profile(evidence)
        adapter = ChatGPTRuntimeAdapter(definition, profile)
        registry = ProviderAdapterRegistry()

        registry.register(definition, adapter, profile)

        binding = registry.get("chatgpt_web")
        self.assertIsNotNone(binding)
        assert binding is not None
        self.assertEqual(binding.profile.capabilities, ("text-generation",))
        self.assertEqual(binding.adapter.capabilities(), ["text-generation"])
        self.assertFalse(adapter.ready())

    def test_chatgpt_adapter_can_bind_to_registry_contract(self):
        definition = ProviderDefinition(
            id="chatgpt_web",
            display_name="ChatGPT Web",
            provider_type=ProviderType.WEB,
        )
        evidence = (
            CapabilityEvidence(
                provider_id="chatgpt_web",
                capability="reasoning",
                source=EvidenceSource.VERIFICATION,
                confidence=1.0,
                observed_at=datetime.now(timezone.utc),
                evidence_id="chatgpt-registry-verification-1",
                success=True,
            ),
        )
        profile = build_chatgpt_profile(evidence)
        adapter = ChatGPTRuntimeAdapter(definition, profile)
        registry = ProviderAdapterRegistry()

        registry.register(definition, adapter, profile)

        binding = registry.get("chatgpt_web")
        self.assertIsNotNone(binding)
        assert binding is not None
        self.assertIs(binding.adapter, adapter)
        self.assertEqual(binding.profile.capabilities, ("reasoning",))
        self.assertFalse(adapter.ready())


if __name__ == "__main__":
    unittest.main()
