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

    def test_disabled_definition_is_not_a_runtime_adapter(self):
        disabled = ProviderDefinition("disabled", "Disabled", ProviderType.WEB, enabled=False)

        self.manager.sync_dynamic((disabled,), self.resolver)

        self.assertIsNone(self.manager.get("disabled"))

    def test_api_definition_receives_generic_runtime_adapter(self):
        api = ProviderDefinition(
            "api",
            "API",
            ProviderType.API,
            endpoint="https://example.test/inference",
        )

        self.manager.sync_dynamic((api,), self.resolver)

        self.assertEqual(self.manager.get("api").name, "api")
        self.assertEqual(self.manager.get("api").capabilities(), [])

    def test_arbitrary_web_ids_and_interaction_contracts_remain_dynamic(self):
        first = ProviderDefinition(
            "north-star",
            "North Star",
            ProviderType.WEB,
            endpoint="https://example-one.test/chat",
            configuration={
                "web_interaction": {
                    "version": 1,
                    "input_selectors": ["textarea[data-composer]"],
                    "submit_selectors": ["button[data-send]"],
                    "submit_action": "click",
                    "response_selectors": ["article[data-response]"],
                    "response_mode": "last_visible_text",
                }
            },
        )
        second = ProviderDefinition(
            "violet-lab",
            "Violet Lab",
            ProviderType.WEB,
            endpoint="https://example-two.test/app",
            configuration={
                "web_interaction": {
                    "version": 1,
                    "input_selectors": ["[contenteditable=true]"],
                    "submit_selectors": [],
                    "submit_action": "enter",
                    "response_selectors": [".answer"],
                    "response_mode": "last_visible_text",
                }
            },
        )

        self.manager.sync_dynamic((first, second), self.resolver)

        self.assertIsInstance(self.manager.get("north-star"), DynamicWebProvider)
        self.assertIsInstance(self.manager.get("violet-lab"), DynamicWebProvider)
        self.assertEqual(
            self.manager.get("north-star").definition.configuration["web_interaction"]["submit_selectors"],
            ["button[data-send]"],
        )
        self.assertEqual(
            self.manager.get("violet-lab").definition.configuration["web_interaction"]["submit_action"],
            "enter",
        )

    def test_definition_refresh_preserves_attached_webview_controller(self):
        definition = ProviderDefinition(
            "provider-a",
            "Provider A",
            ProviderType.WEB,
            capabilities=("coding",),
        )
        self.manager.sync_dynamic((definition,), self.resolver)

        controller = object()
        self.assertTrue(self.manager.attach("provider-a", controller))
        self.assertTrue(self.manager.get("provider-a").status()["connected"])

        refreshed = ProviderDefinition(
            "provider-a",
            "Provider A",
            ProviderType.WEB,
            capabilities=("coding", "research"),
            configuration={"authenticated": True},
        )
        self.manager.sync_dynamic((refreshed,), self.resolver)

        runtime = self.manager.get("provider-a")
        self.assertIsNotNone(runtime)
        self.assertIs(runtime.connection.get_controller(), controller)
        self.assertTrue(runtime.status()["connected"])
        self.assertEqual(runtime.capabilities(), ["coding", "research"])

    def test_removed_dynamic_instance_is_unregistered(self):
        definition = ProviderDefinition("provider-a", "Provider A", ProviderType.WEB)
        self.manager.sync_dynamic((definition,), self.resolver)
        self.manager.sync_dynamic((), self.resolver)

        self.assertIsNone(self.manager.get("provider-a"))


if __name__ == "__main__":
    unittest.main()
