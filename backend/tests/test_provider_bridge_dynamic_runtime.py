import unittest

from agent.execution.provider_bridge import ProviderBridge
from agent.provider_manager import ProviderManager
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.registry import ProviderRegistry
from agent.providers.secrets import InMemorySecretStore


class ProviderBridgeDynamicRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.manager = ProviderManager()
        self.registry = ProviderRegistry()
        self.store = InMemorySecretStore()
        self.resolver = ProviderCredentialResolver(self.store)
        self.bridge = ProviderBridge(self.manager, self.registry, self.resolver)

    def test_unknown_dynamic_provider_fails_closed(self):
        result = self.bridge._resolve_provider("missing")
        self.assertIsNone(result)

    def test_disabled_dynamic_provider_is_rejected_before_runtime_lookup(self):
        provider = ProviderDefinition("disabled", "Disabled", ProviderType.WEB, enabled=False)
        self.registry.add(provider)

        with self.assertRaisesRegex(LookupError, "Provider is disabled"):
            self.bridge._resolve_provider("disabled")

    def test_api_provider_definition_resolves_generic_runtime_adapter(self):
        provider = ProviderDefinition(
            "api",
            "API",
            ProviderType.API,
            endpoint="https://example.test/inference",
        )
        self.registry.add(provider)
        self.manager.sync_dynamic((provider,), self.resolver)

        resolved = self.bridge._resolve_provider("api")

        self.assertEqual(resolved.name, "api")
        self.assertTrue(self.manager.is_dynamic("api"))


if __name__ == "__main__":
    unittest.main()
