import unittest
from dataclasses import dataclass

from agent.providers.adapter_registry import ProviderAdapterRegistry
from agent.providers.intelligence import CapabilityProfile
from agent.providers.models import ProviderDefinition, ProviderType


@dataclass
class FakeAdapter:
    definition: ProviderDefinition
    ready_state: bool = True

    @property
    def provider_id(self) -> str:
        return self.definition.id

    def capabilities(self) -> list[str]:
        return list(self.definition.capabilities)

    def status(self) -> dict:
        return {"connected": self.ready_state}

    def attach(self, controller) -> None:
        return None

    def detach(self) -> None:
        return None

    async def send(self, message: str, request_id: str):
        return message

    def ready(self) -> bool:
        return self.ready_state


class ProviderAdapterFoundationTests(unittest.TestCase):
    def make_definition(self, *, enabled: bool = True) -> ProviderDefinition:
        return ProviderDefinition(
            id="test-provider",
            display_name="Test Provider",
            provider_type=ProviderType.WEB,
            capabilities=("coding", "reasoning"),
            enabled=enabled,
        )

    def make_profile(self, provider_id: str = "test-provider") -> CapabilityProfile:
        return CapabilityProfile(
            provider_id=provider_id,
            capabilities=("coding", "reasoning"),
            specialization_confidence={"coding": 0.9, "reasoning": 0.8},
            reliability=0.9,
            evidence_count=1,
        )

    def test_valid_binding_round_trip(self) -> None:
        definition = self.make_definition()
        registry = ProviderAdapterRegistry()
        registry.register(definition, FakeAdapter(definition), self.make_profile())

        binding = registry.require(definition.id)
        self.assertEqual(binding.definition.id, definition.id)
        self.assertEqual(binding.adapter.provider_id, definition.id)

    def test_unknown_provider_fails_closed(self) -> None:
        with self.assertRaises(LookupError):
            ProviderAdapterRegistry().require("missing")

    def test_disabled_provider_is_rejected(self) -> None:
        definition = self.make_definition(enabled=False)
        with self.assertRaises(ValueError):
            ProviderAdapterRegistry().register(
                definition,
                FakeAdapter(definition),
                self.make_profile(),
            )

    def test_adapter_profile_identity_must_match(self) -> None:
        definition = self.make_definition()
        with self.assertRaises(ValueError):
            ProviderAdapterRegistry().register(
                definition,
                FakeAdapter(definition),
                self.make_profile("other-provider"),
            )

    def test_capabilities_must_match_profile(self) -> None:
        definition = self.make_definition()
        adapter = FakeAdapter(definition)
        profile = CapabilityProfile(
            provider_id=definition.id,
            capabilities=("coding",),
            specialization_confidence={"coding": 0.9},
        )
        with self.assertRaises(ValueError):
            ProviderAdapterRegistry().register(definition, adapter, profile)

    def test_not_ready_provider_fails_closed(self) -> None:
        definition = self.make_definition()
        registry = ProviderAdapterRegistry()
        registry.register(
            definition,
            FakeAdapter(definition, ready_state=False),
            self.make_profile(),
        )
        with self.assertRaises(LookupError):
            registry.require(definition.id)


if __name__ == "__main__":
    unittest.main()
