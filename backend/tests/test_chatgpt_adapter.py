import unittest
from datetime import datetime, timezone

from agent.providers.adapters.chatgpt import ChatGPTRuntimeAdapter
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfile,
    EvidenceSource,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.profiles.chatgpt import build_chatgpt_profile


class ChatGPTAdapterTests(unittest.TestCase):

    def setUp(self):
        self.definition = ProviderDefinition(
            id="chatgpt_web",
            display_name="ChatGPT Web",
            provider_type=ProviderType.WEB,
        )
        self.evidence = (
            CapabilityEvidence(
                provider_id="chatgpt_web",
                capability="reasoning",
                source=EvidenceSource.VERIFICATION,
                confidence=1.0,
                observed_at=datetime.now(timezone.utc),
                evidence_id="chatgpt-reasoning-verification-1",
                success=True,
            ),
            CapabilityEvidence(
                provider_id="chatgpt_web",
                capability="coding",
                source=EvidenceSource.TASK_OUTCOME,
                confidence=1.0,
                observed_at=datetime.now(timezone.utc),
                evidence_id="chatgpt-coding-task-1",
                success=True,
            ),
        )

    def test_empty_evidence_does_not_promote_legacy_capabilities(self):
        profile = build_chatgpt_profile(())
        self.assertEqual(profile.capabilities, ())
        self.assertEqual(profile.evidence_count, 0)

    def test_profile_is_built_from_chatgpt_evidence(self):
        profile = build_chatgpt_profile(self.evidence)
        self.assertEqual(profile.provider_id, "chatgpt_web")
        self.assertEqual(profile.capabilities, ("coding", "reasoning"))
        self.assertEqual(profile.evidence_count, 2)

    def test_text_generation_capability_is_preserved_in_profile_and_adapter(self):
        evidence = (
            CapabilityEvidence(
                provider_id="chatgpt_web",
                capability="text-generation",
                source=EvidenceSource.TASK_OUTCOME,
                confidence=1.0,
                observed_at=datetime.now(timezone.utc),
                evidence_id="chatgpt-text-generation-task-1",
                success=True,
            ),
        )
        profile = build_chatgpt_profile(evidence)
        adapter = ChatGPTRuntimeAdapter(self.definition, profile)

        self.assertEqual(profile.capabilities, ("text-generation",))
        self.assertEqual(profile.evidence_count, 1)
        self.assertEqual(adapter.capabilities(), ["text-generation"])
        self.assertEqual(adapter.status()["profile_evidence_count"], 1)

    def test_adapter_exposes_profile_capabilities(self):
        profile = build_chatgpt_profile(self.evidence)
        adapter = ChatGPTRuntimeAdapter(self.definition, profile)

        self.assertEqual(adapter.provider_id, "chatgpt_web")
        self.assertEqual(adapter.capabilities(), ["coding", "reasoning"])
        self.assertFalse(adapter.ready())
        self.assertEqual(adapter.status()["profile_evidence_count"], 2)

    def test_adapter_rejects_wrong_definition(self):
        profile = build_chatgpt_profile(self.evidence)
        definition = ProviderDefinition(
            id="other_web",
            display_name="Other Web",
            provider_type=ProviderType.WEB,
        )

        with self.assertRaises(ValueError):
            ChatGPTRuntimeAdapter(definition, profile)

    def test_adapter_rejects_wrong_profile(self):
        profile = CapabilityProfile(
            provider_id="other_web",
            capabilities=("reasoning",),
            specialization_confidence={"reasoning": 1.0},
        )

        with self.assertRaises(ValueError):
            ChatGPTRuntimeAdapter(self.definition, profile)


if __name__ == "__main__":
    unittest.main()
