import unittest

from agent.providers import ProviderDefinition, ProviderRegistry, ProviderType


class ProviderRegistryTests(unittest.TestCase):
    def test_registry_starts_empty(self) -> None:
        self.assertEqual(ProviderRegistry().list(), ())

    def test_add_list_and_remove_provider(self) -> None:
        registry = ProviderRegistry()
        provider = ProviderDefinition(
            id="google_ai_studio",
            display_name="Google AI Studio",
            provider_type=ProviderType.WEB,
            endpoint="https://aistudio.google.com",
            capabilities=("conversation", "code_generation"),
        )
        registry.add(provider)
        self.assertEqual(registry.get(provider.id), provider)
        self.assertEqual(registry.list(include_disabled=False), (provider,))
        self.assertTrue(registry.remove(provider.id))
        self.assertIsNone(registry.get(provider.id))

    def test_duplicate_ids_are_rejected(self) -> None:
        registry = ProviderRegistry()
        provider = ProviderDefinition("p1", "Provider 1", ProviderType.CUSTOM)
        registry.add(provider)
        with self.assertRaises(ValueError):
            registry.add(provider)

    def test_secret_like_configuration_keys_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ProviderDefinition(
                "p1", "Provider 1", ProviderType.API,
                configuration={"api_key": "must-not-be-stored"},
            )


if __name__ == "__main__":
    unittest.main()
