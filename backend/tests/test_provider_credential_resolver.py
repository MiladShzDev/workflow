import unittest

from agent.providers.credential_resolver import (
    ProviderCredentialResolutionError,
    ProviderCredentialResolver,
)
from agent.providers.models import ProviderDefinition, ProviderType
from agent.providers.secrets import InMemorySecretStore


class ProviderCredentialResolverTests(unittest.TestCase):
    def setUp(self):
        self.store = InMemorySecretStore()
        self.resolver = ProviderCredentialResolver(self.store)

    def test_resolves_only_declared_secret_references(self):
        self.store.set("provider:p1:api-key", "secret-one")
        self.store.set("provider:p1:unused", "secret-two")
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:api-key"},
        )

        resolved = self.resolver.resolve(provider)

        self.assertEqual(resolved.values, {"api_key": "secret-one"})

    def test_missing_credential_fails_closed_without_exposing_reference(self):
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:missing-secret"},
        )

        with self.assertRaises(ProviderCredentialResolutionError) as context:
            self.resolver.resolve(provider)

        self.assertNotIn("provider:p1:missing-secret", str(context.exception))

    def test_store_failure_does_not_escape_secret_store_error(self):
        class FailingStore(InMemorySecretStore):
            def get(self, reference):
                raise RuntimeError(f"backend failure for {reference}")

        resolver = ProviderCredentialResolver(FailingStore())
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:key"},
        )

        with self.assertRaises(ProviderCredentialResolutionError) as context:
            resolver.resolve(provider)

        self.assertEqual(str(context.exception), "Provider credential lookup failed")
        self.assertIsNone(context.exception.__cause__)
        self.assertTrue(context.exception.__suppress_context__)

    def test_disabled_provider_cannot_resolve_credentials(self):
        self.store.set("provider:p1:key", "secret")
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            enabled=False,
            secret_refs={"api_key": "provider:p1:key"},
        )

        with self.assertRaises(ProviderCredentialResolutionError):
            self.resolver.resolve(provider)

    def test_multiple_provider_instances_keep_credentials_independent(self):
        self.store.set("provider:p1:key", "secret-one")
        self.store.set("provider:p2:key", "secret-two")
        p1 = ProviderDefinition(
            id="p1", display_name="P1", provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:key"},
        )
        p2 = ProviderDefinition(
            id="p2", display_name="P2", provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p2:key"},
        )

        self.assertEqual(self.resolver.resolve(p1).values["api_key"], "secret-one")
        self.assertEqual(self.resolver.resolve(p2).values["api_key"], "secret-two")

    def test_cleanup_failure_suppresses_secret_store_exception_chain(self):
        class FailingDeleteStore(InMemorySecretStore):
            def delete(self, reference):
                raise RuntimeError(f"backend failure for {reference}")

        resolver = ProviderCredentialResolver(FailingDeleteStore())
        provider = ProviderDefinition(
            id="p1",
            display_name="Provider 1",
            provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:key"},
        )

        with self.assertRaises(ProviderCredentialResolutionError) as context:
            resolver.delete_provider_credentials(provider)

        self.assertEqual(str(context.exception), "Provider credential cleanup failed")
        self.assertIsNone(context.exception.__cause__)
        self.assertTrue(context.exception.__suppress_context__)

    def test_cleanup_deletes_provider_references_only(self):
        self.store.set("provider:p1:key", "secret-one")
        self.store.set("provider:p2:key", "secret-two")
        p1 = ProviderDefinition(
            id="p1", display_name="P1", provider_type=ProviderType.API,
            secret_refs={"api_key": "provider:p1:key"},
        )

        deleted = self.resolver.delete_provider_credentials(p1)

        self.assertEqual(deleted, ("provider:p1:key",))
        self.assertFalse(self.store.has("provider:p1:key"))
        self.assertTrue(self.store.has("provider:p2:key"))


if __name__ == "__main__":
    unittest.main()
