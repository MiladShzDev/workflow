import unittest

from fastapi.testclient import TestClient

import api.provider_definitions as provider_api
from agent.providers.persistence import ProviderStore
from agent.providers.registry import ProviderRegistry


class ProviderDefinitionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary_directory.cleanup)
        self.original_registry = provider_api.registry
        provider_api.registry = ProviderRegistry(
            ProviderStore(f"{self._temporary_directory.name}/providers.json")
        )
        self.client = TestClient(provider_api.router)

    def tearDown(self) -> None:
        provider_api.registry = self.original_registry

    def test_empty_install_state(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"providers": []})

    def test_create_update_disable_reorder_and_delete(self) -> None:
        response = self.client.post("/", json={
            "id": "google_ai_studio",
            "display_name": "Google AI Studio",
            "provider_type": "web",
            "endpoint": "https://aistudio.google.com",
            "capabilities": ["chat"],
            "configuration": {"model": "default"},
        })
        self.assertEqual(response.status_code, 201)

        response = self.client.patch("/google_ai_studio", json={"display_name": "AI Studio"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["display_name"], "AI Studio")

        response = self.client.post("/google_ai_studio/disable")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])
        self.assertEqual(self.client.get("/?include_disabled=false").json(), {"providers": []})

        response = self.client.post("/reorder", json={"provider_ids": ["google_ai_studio"]})
        self.assertEqual(response.status_code, 200)

        response = self.client.delete("/google_ai_studio")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/").json(), {"providers": []})

    def test_secret_like_configuration_is_rejected(self) -> None:
        response = self.client.post("/", json={
            "id": "secret-provider",
            "display_name": "Secret Provider",
            "provider_type": "api",
            "configuration": {"api_key": "do-not-store"},
        })
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
