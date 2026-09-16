import unittest

from agent.provider_manager import ProviderManager
from agent.providers.credential_resolver import ProviderCredentialResolver
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.secrets import InMemorySecretStore


class DynamicProviderRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.manager = ProviderManager()
        self.resolver = ProviderCredentialResolver(InMemorySecretStore())

    def test_registers_multiple_web_instances_by_definition_id(self):
        first = ProviderDefinition("provider-a", "Provider A", ProviderType.WEB, capabilities=("coding",))
        second = ProviderDefinition("provider-b", "Provider B", ProviderType.WEB, capabilities=("research",))

        self.manager.sync_dynamic((first, second), self.resolver)

        self.assertIsInstance(self.manager.get("provider-a"), DynamicWebProvider)
        self.assertIsInstance(self.manager.get("provider-b"), DynamicWebProvider)
        self.assertEqual(self.manager.get("provider-a").capabilities(), ["coding"])
        self.assertEqual(self.manager.get("provider-b").capabilities(), ["research"])

    def test_disabled_and_non_web_definitions_are_not_runtime_adapters(self):
        disabled = ProviderDefinition("disabled", "Disabled", ProviderType.WEB, enabled=False)
        api = ProviderDefinition("api", "API", ProviderType.API)

        self.manager.sync_dynamic((disabled, api), self.resolver)

        self.assertIsNone(self.manager.get("disabled"))
        self.assertIsNone(self.manager.get("api"))

    def test_dynamic_id_cannot_replace_static_provider(self):
        from agent.providers.chatgpt_web import ChatGPTWebProvider

        self.manager.register(ChatGPTWebProvider())
        definition = ProviderDefinition("chatgpt_web", "Other", ProviderType.WEB)

        with self.assertRaises(ValueError):
            self.manager.register_dynamic(definition, self.resolver)

    def test_removed_dynamic_instance_is_unregistered(self):
        definition = ProviderDefinition("provider-a", "Provider A", ProviderType.WEB)
        self.manager.sync_dynamic((definition,), self.resolver)
        self.manager.sync_dynamic((), self.resolver)

        self.assertIsNone(self.manager.get("provider-a"))


if __name__ == "__main__":
    unittest.main()
