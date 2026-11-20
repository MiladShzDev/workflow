import unittest
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

import api.provider_definitions as provider_api
from agent.provider_manager import ProviderManager
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.http import DynamicHTTPProvider
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.persistence import ProviderStore
from agent.providers.registry import ProviderRegistry


class ProviderDefinitionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)
        self.original_registry = provider_api.registry
        self.original_container = provider_api.container

        self.registry = ProviderRegistry(
            ProviderStore(f"{self._temporary_directory.name}/providers.json")
        )
        self.manager = ProviderManager()
        self.runtime_container = SimpleNamespace(
            provider_registry=self.registry,
            provider_manager=self.manager,
        )
        self.runtime_container.sync_provider_runtime = lambda: self.manager.sync_dynamic(
            self.registry.list()
        )
        provider_api.registry = self.registry
        provider_api.container = self.runtime_container

        app = FastAPI()
        app.include_router(provider_api.router)
        self.client = TestClient(app)

    def tearDown(self) -> None:
        provider_api.registry = self.original_registry
        provider_api.container = self.original_container

    def test_empty_install_state(self) -> None:
        response = self.client.get("/api/v1/provider-definitions")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"providers": []})
        self.assertEqual(self.manager.list_providers(), [])

    def test_create_update_disable_reorder_and_delete_sync_runtime(self) -> None:
        base = "/api/v1/provider-definitions"
        response = self.client.post(base, json={
            "id": "user-chat",
            "display_name": "User Chat",
            "provider_type": "web",
            "endpoint": "https://example.test",
            "capabilities": ["chat"],
            "configuration": {"model": "default"},
        })
        self.assertEqual(response.status_code, 201)
        self.assertIsInstance(self.manager.get("user-chat"), DynamicWebProvider)

        response = self.client.patch(
            f"{base}/user-chat",
            json={
                "display_name": "Updated Chat",
                "provider_type": "api",
                "endpoint": "https://example.test/inference",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "Updated Chat")
        self.assertIsInstance(self.manager.get("user-chat"), DynamicHTTPProvider)
        self.assertEqual(self.manager.get("user-chat").name, "user-chat")

        response = self.client.post(f"{base}/user-chat/disable")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])
        self.assertIsNone(self.manager.get("user-chat"))
        self.assertEqual(
            self.client.get(f"{base}?include_disabled=false").json(),
            {"providers": []},
        )

        response = self.client.post(
            f"{base}/reorder", json={"provider_ids": ["user-chat"]}
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(f"{base}/user-chat/enable")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(self.manager.get("user-chat"), DynamicHTTPProvider)

        response = self.client.delete(f"{base}/user-chat")
        self.assertEqual(response.status_code, 204)
        self.assertIsNone(self.manager.get("user-chat"))
        self.assertEqual(self.client.get(base).json(), {"providers": []})

    def test_unsupported_custom_runtime_is_rejected_before_persistence(self) -> None:
        response = self.client.post("/api/v1/provider-definitions", json={
            "id": "custom-provider",
            "display_name": "Custom Provider",
            "provider_type": "custom",
            "endpoint": "https://example.test/inference",
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            self.client.get("/api/v1/provider-definitions").json(),
            {"providers": []},
        )
        self.assertIsNone(self.manager.get("custom-provider"))

    def test_managed_model_provider_cannot_be_enabled_or_genericly_edited(self) -> None:
        self.registry.add(ProviderDefinition(
            id="managed-local-model",
            display_name="Managed local model",
            provider_type=ProviderType.LOCAL,
            endpoint=None,
            capabilities=("image-generation",),
            enabled=False,
            configuration={
                "managed_model": True,
                "runtime_state": "unverified",
                "model_path": "/managed/models/flux",
            },
        ))
        base = "/api/v1/provider-definitions/managed-local-model"
        listed = self.client.get("/api/v1/provider-definitions")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.json(), {"providers": []})
        enabled = self.client.post(f"{base}/enable")
        self.assertEqual(enabled.status_code, 409)
        self.assertIn("verified task-specific runtime", enabled.json()["detail"])

        updated = self.client.patch(base, json={"display_name": "Changed"})
        self.assertEqual(updated.status_code, 409)
        self.assertEqual(
            self.registry.get("managed-local-model").display_name,
            "Managed local model",
        )
        self.assertFalse(self.registry.get("managed-local-model").enabled)

    def test_secret_like_configuration_is_rejected(self) -> None:
        response = self.client.post("/api/v1/provider-definitions", json={
            "id": "secret-provider",
            "display_name": "Secret Provider",
            "provider_type": "api",
            "configuration": {"api_key": "do-not-store"},
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.manager.list_providers(), [])


if __name__ == "__main__":
    unittest.main()
