import unittest

from agent.provider_manager import ProviderManager
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.models import ProviderDefinition, ProviderType
from agent.router.provider_registry import ProviderRegistry


class DynamicProviderRoutingCapabilityTests(unittest.TestCase):
    def test_dynamic_provider_is_selected_from_declared_capabilities(self):
        manager = ProviderManager()
        manager.register_dynamic(
            ProviderDefinition(
                id="openai",
                display_name="openai",
                provider_type=ProviderType.WEB,
                endpoint="https://www.chatgpt.com",
                capabilities=("coding", "reasoning"),
            )
        )

        registry = ProviderRegistry(manager)

        providers = registry.by_capability("coding")

        self.assertEqual([provider.name for provider in providers], ["openai"])
        self.assertIsInstance(providers[0], DynamicWebProvider)
        self.assertEqual(providers[0].capabilities(), ["coding", "reasoning"])

    def test_provider_without_declared_capability_is_excluded(self):
        manager = ProviderManager()
        manager.register_dynamic(
            ProviderDefinition(
                id="custom-web",
                display_name="Custom Web",
                provider_type=ProviderType.WEB,
                endpoint="https://example.com",
                capabilities=("research",),
            )
        )

        registry = ProviderRegistry(manager)

        self.assertEqual(registry.by_capability("coding"), [])


if __name__ == "__main__":
    unittest.main()
