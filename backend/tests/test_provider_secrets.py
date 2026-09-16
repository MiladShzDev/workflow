import unittest

from agent.providers import InMemorySecretStore, ProviderDefinition, ProviderType, SecretReference


class SecretReferenceTests(unittest.TestCase):
    def test_reference_requires_non_empty_value(self) -> None:
        with self.assertRaises(ValueError):
            SecretReference(" ")

    def test_reference_contains_identifier_only(self) -> None:
        reference = SecretReference("provider:p1:api_key")
        self.assertEqual(reference.value, "provider:p1:api_key")


class InMemorySecretStoreTests(unittest.TestCase):
    def test_set_get_has_delete_and_references(self) -> None:
        store = InMemorySecretStore()
        store.set("provider:p1:api_key", "secret-value")
        self.assertTrue(store.has("provider:p1:api_key"))
        self.assertEqual(store.get("provider:p1:api_key"), "secret-value")
        self.assertEqual(store.references(), ("provider:p1:api_key",))
        self.assertTrue(store.delete("provider:p1:api_key"))
        self.assertFalse(store.has("provider:p1:api_key"))
        self.assertIsNone(store.get("provider:p1:api_key"))

    def test_rejects_invalid_reference_and_non_string_secret(self) -> None:
        store = InMemorySecretStore()
        with self.assertRaises(ValueError):
            store.get("")
        with self.assertRaises(TypeError):
            store.set("provider:p1:api_key", 123)


class ProviderSecretBoundaryTests(unittest.TestCase):
    def test_provider_definition_accepts_secret_references(self) -> None:
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:api_key"},
        )
        self.assertEqual(provider.secret_refs["api_key"], "provider:p1:api_key")

    def test_provider_definition_rejects_secret_values_in_configuration(self) -> None:
        with self.assertRaises(ValueError):
            ProviderDefinition(
                id="p1",
                display_name="Provider 1",
                provider_type=ProviderType.API,
                configuration={"api_key": "secret-value"},
            )

    def test_provider_definition_rejects_invalid_secret_references(self) -> None:
        with self.assertRaises(ValueError):
            ProviderDefinition(
                id="p1",
                display_name="Provider 1",
                provider_type=ProviderType.API,
                secret_refs={"api_key": ""},
            )


if __name__ == "__main__":
    unittest.main()
