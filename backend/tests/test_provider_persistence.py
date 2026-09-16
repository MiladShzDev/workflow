import json
import tempfile
import unittest
from pathlib import Path

from agent.providers import ProviderDefinition, ProviderType
from agent.providers.persistence import ProviderStore
from agent.providers.registry import ProviderRegistry


class ProviderPersistenceTests(unittest.TestCase):
    def make_provider(self, provider_id: str = "p1") -> ProviderDefinition:
        return ProviderDefinition(
            id=provider_id,
            display_name="Provider 1",
            provider_type=ProviderType.API,
            endpoint="https://example.test",
            capabilities=("chat",),
            configuration={"model": "example"},
        )

    def test_missing_store_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = ProviderStore(Path(directory) / "providers.json")
            self.assertEqual(store.load(), ())

    def test_round_trip_preserves_non_secret_definition(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = ProviderStore(Path(directory) / "providers.json")
            provider = self.make_provider()
            store.save((provider,))
            self.assertEqual(store.load(), (provider,))

    def test_store_has_explicit_schema_version(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            store = ProviderStore(path)
            store.save((self.make_provider(),))
            self.assertEqual(json.loads(path.read_text()), {
                "version": 2,
                "providers": [{
                    "id": "p1",
                    "display_name": "Provider 1",
                    "provider_type": "api",
                    "endpoint": "https://example.test",
                    "capabilities": ["chat"],
                    "enabled": True,
                    "configuration": {"model": "example"},
                    "secret_refs": {},
                }],
            })

    def test_registry_persists_add_update_remove_and_order(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = ProviderStore(Path(directory) / "providers.json")
            registry = ProviderRegistry(store)
            first = self.make_provider("first")
            second = self.make_provider("second")
            registry.add(first)
            registry.add(second)
            registry.reorder(("second", "first"))
            registry.upsert(ProviderDefinition("second", "Second", ProviderType.WEB))

            restored = ProviderRegistry(store)
            restored.load()
            self.assertEqual(tuple(p.id for p in restored.list()), ("second", "first"))
            self.assertEqual(restored.get("second").display_name, "Second")
            self.assertTrue(restored.remove("first"))
            self.assertEqual(tuple(p.id for p in restored.list()), ("second",))

    def test_invalid_version_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            path.write_text('{"version": 999, "providers": []}', encoding="utf-8")
            with self.assertRaises(ValueError):
                ProviderStore(path).load()


if __name__ == "__main__":
    unittest.main()
