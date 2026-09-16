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

    def test_v1_store_loads_without_secret_refs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            entry = ProviderStore._to_dict(self.make_provider())
            entry.pop("secret_refs")
            path.write_text(json.dumps({"version": 1, "providers": [entry]}), encoding="utf-8")
            self.assertEqual(ProviderStore(path).load()[0].secret_refs, {})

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

    def test_invalid_field_types_are_rejected(self) -> None:
        cases = (
            ("id", 123, "Provider id must be a string"),
            ("display_name", 123, "Provider display name must be a string"),
            ("provider_type", 123, "Provider type must be a string"),
            ("endpoint", 123, "Provider endpoint must be a string or null"),
            ("enabled", "yes", "Provider enabled must be a boolean"),
            ("capabilities", "chat", "Provider capabilities must be a list of strings"),
            ("configuration", [], "Provider configuration must be an object"),
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            for field, value, message in cases:
                with self.subTest(field=field):
                    entry = ProviderStore._to_dict(self.make_provider())
                    entry.pop("secret_refs")
                    entry[field] = value
                    path.write_text(json.dumps({"version": 1, "providers": [entry]}), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        ProviderStore(path).load()

    def test_duplicate_provider_ids_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            entry = ProviderStore._to_dict(self.make_provider())
            path.write_text(json.dumps({"version": 2, "providers": [entry, entry]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate provider ids"):
                ProviderStore(path).load()

    def test_invalid_provider_type_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            entry = ProviderStore._to_dict(self.make_provider())
            entry["provider_type"] = "unknown"
            path.write_text(json.dumps({"version": 2, "providers": [entry]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported provider type"):
                ProviderStore(path).load()

    def test_invalid_secret_refs_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            entry = ProviderStore._to_dict(self.make_provider())
            entry["secret_refs"] = {"api_key": 123}
            path.write_text(json.dumps({"version": 2, "providers": [entry]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "secret references"):
                ProviderStore(path).load()


if __name__ == "__main__":
    unittest.main()
