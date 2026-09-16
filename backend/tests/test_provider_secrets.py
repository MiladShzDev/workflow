import json
import tempfile
import unittest
from pathlib import Path

from agent.providers import InMemorySecretStore, ProviderDefinition, ProviderType, SecretReference
from agent.providers.persistence import ProviderStore


class ProviderSecretStoreTests(unittest.TestCase):
    def test_reference_requires_non_empty_value(self) -> None:
        with self.assertRaises(ValueError):
            SecretReference("")

    def test_in_memory_store_never_exposes_values_in_metadata(self) -> None:
        store = InMemorySecretStore()
        store.set("provider:p1:api_key", "super-secret")
        self.assertEqual(store.get("provider:p1:api_key"), "super-secret")
        self.assertEqual(store.references(), ("provider:p1:api_key",))

    def test_provider_definition_contains_only_secret_reference(self) -> None:
        provider = ProviderDefinition(
            "p1",
            "Provider 1",
            ProviderType.API,
            secret_refs={"api_key": "provider:p1:api_key"},
        )
        self.assertEqual(provider.secret_refs["api_key"], "provider:p1:api_key")
        with self.assertRaises(ValueError):
            ProviderDefinition(
                "p1",
                "Provider 1",
                ProviderType.API,
                configuration={"api_key": "super-secret"},
            )

    def test_secret_values_are_not_written_to_provider_store(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            provider = ProviderDefinition(
                "p1",
                "Provider 1",
                ProviderType.API,
                secret_refs={"api_key": "provider:p1:api_key"},
            )
            ProviderStore(path).save((provider,))
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("super-secret", raw)
            payload = json.loads(raw)
            self.assertEqual(payload["version"], 2)
            self.assertEqual(payload["providers"][0]["secret_refs"], {
                "api_key": "provider:p1:api_key",
            })

    def test_version_one_migrates_with_empty_secret_references(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            path.write_text(json.dumps({
                "version": 1,
                "providers": [{
                    "id": "p1",
                    "display_name": "Provider 1",
                    "provider_type": "api",
                    "endpoint": None,
                    "capabilities": [],
                    "enabled": True,
                    "configuration": {},
                }],
            }), encoding="utf-8")
            provider = ProviderStore(path).load()[0]
            self.assertEqual(provider.secret_refs, {})


if __name__ == "__main__":
    unittest.main()
