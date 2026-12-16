import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent.providers.capability_profile_service import CapabilityProfileService
from agent.providers.intelligence import (
    CapabilityEvidence,
    EvidenceSource,
    ProviderCapabilityRegistry,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.profile_persistence import CapabilityProfileStore


class CapabilityProfileRegistryTests(unittest.TestCase):
    def test_builtin_cloud_webview_profiles_are_fixed_in_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = CapabilityProfileService(
                CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            expected = {
                "chatgpt_web": {"coding", "reasoning", "image_generation", "image_editing", "text-generation"},
                "claude_web": {"coding", "reasoning", "search", "image_understanding", "data_analysis", "document_creation", "text-generation"},
                "gemini_web": {"coding", "reasoning", "image_generation", "text-generation"},
                "copilot_web": {"coding", "image_understanding", "image_generation", "text-generation"},
                "perplexity_web": {"search", "research", "fact_checking", "image_generation", "text-generation"},
            }
            for provider_id, required in expected.items():
                profile = service.profile_for(provider_id)
                self.assertTrue(required.issubset(set(profile.capabilities)))
                self.assertEqual(profile.evidence_count, 0)
                self.assertEqual(profile.specialization_confidence["text-generation"], 0.95)
                if "image_generation" in required or "image_understanding" in required:
                    self.assertIn("image", profile.modalities)

    def test_builtin_profile_bootstrap_ignores_provider_definition_capability_subset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = CapabilityProfileService(
                CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            definition = ProviderDefinition(
                id="chatgpt_web",
                display_name="ChatGPT Web",
                provider_type=ProviderType.WEB,
                capabilities=("text-generation",),
                enabled=True,
            )

            profile = service.initialize(definition)

            self.assertIn("image_generation", profile.capabilities)
            self.assertIn("research", profile.capabilities)
            self.assertIn("text-generation", profile.capabilities)

    def test_builtin_cloud_profiles_reject_manual_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = CapabilityProfileService(
                CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            with self.assertRaisesRegex(ValueError, "code-owned"):
                service.set_manual_capabilities("chatgpt_web", ("coding",))
            with self.assertRaisesRegex(ValueError, "code-owned"):
                service.set_automatic_updates("chatgpt_web", True)
            self.assertFalse(service.automatic_updates_for("chatgpt_web"))

    def test_service_initializes_profile_only_after_activation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = CapabilityProfileService(
                CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            disabled = ProviderDefinition(
                id="chatgpt",
                display_name="ChatGPT",
                provider_type=ProviderType.WEB,
                capabilities=("text-generation",),
                enabled=False,
            )
            self.assertEqual(service.initialize(disabled).capabilities, ())

            enabled = ProviderDefinition(
                id=disabled.id,
                display_name=disabled.display_name,
                provider_type=disabled.provider_type,
                capabilities=disabled.capabilities,
                enabled=True,
            )
            self.assertEqual(
                service.initialize(enabled).capabilities,
                ("text-generation",),
            )

    def test_activation_metadata_builds_and_persists_profile(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = CapabilityProfileStore(Path(tmp) / "capabilities.json")
            registry = ProviderCapabilityRegistry(store=store)
            registry.sync_metadata("chatgpt", ("text-generation",))

            profile = registry.profile_for("chatgpt")
            self.assertEqual(profile.capabilities, ("text-generation",))
            self.assertEqual(profile.evidence_count, 1)
            self.assertEqual(
                registry.evidence_for("chatgpt")[0].source,
                EvidenceSource.METADATA,
            )

            restored = ProviderCapabilityRegistry(store=CapabilityProfileStore(
                Path(tmp) / "capabilities.json"
            ))
            self.assertEqual(
                restored.profile_for("chatgpt").capabilities,
                ("text-generation",),
            )

    def test_manual_override_changes_profile_without_fabricating_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            registry = ProviderCapabilityRegistry(
                store=CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            registry.sync_metadata("chatgpt", ("text-generation",))
            registry.set_manual_capabilities(
                "chatgpt",
                ("coding", "reasoning"),
            )

            profile = registry.profile_for("chatgpt")
            self.assertEqual(profile.capabilities, ("coding", "reasoning"))
            self.assertEqual(profile.manual_capabilities, ("coding", "reasoning"))
            self.assertEqual(profile.evidence_count, 1)

    def test_automatic_metadata_updates_can_be_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            registry = ProviderCapabilityRegistry(
                store=CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            registry.sync_metadata("chatgpt", ("text-generation",))
            registry.set_automatic_updates("chatgpt", False)
            registry.sync_metadata("chatgpt", ("coding",))

            self.assertEqual(
                registry.profile_for("chatgpt").capabilities,
                ("text-generation",),
            )
            registry.sync_metadata("chatgpt", ("coding",), force=True)
            self.assertEqual(
                registry.profile_for("chatgpt").capabilities,
                ("coding",),
            )

    def test_task_evidence_remains_after_metadata_refresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            registry = ProviderCapabilityRegistry(
                store=CapabilityProfileStore(Path(tmp) / "capabilities.json")
            )
            registry.sync_metadata("chatgpt", ("text-generation",))
            registry.record(
                CapabilityEvidence(
                    provider_id="chatgpt",
                    capability="reasoning",
                    source=EvidenceSource.TASK_OUTCOME,
                    confidence=1.0,
                    observed_at=datetime.now(timezone.utc),
                    evidence_id="reasoning-task-1",
                    success=True,
                )
            )
            registry.sync_metadata("chatgpt", ("coding",))

            profile = registry.profile_for("chatgpt")
            self.assertEqual(profile.capabilities, ("coding", "reasoning"))
            self.assertEqual(profile.evidence_count, 2)


if __name__ == "__main__":
    unittest.main()
