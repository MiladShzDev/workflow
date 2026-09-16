import os
import sys
import unittest

from agent.providers.native_secrets import (
    NativeSecretStore,
    NativeSecretStoreError,
    PlatformSecretStoreConfig,
    create_platform_secret_store,
)


class FakeGateway:
    def __init__(self):
        self.values = {}

    def get(self, reference):
        return self.values.get(reference)

    def set(self, reference, value):
        self.values[reference] = value

    def delete(self, reference):
        return self.values.pop(reference, None) is not None

    def references(self):
        return tuple(self.values)


class NativeSecretStoreTests(unittest.TestCase):
    def test_facade_delegates_without_persisting_metadata(self):
        gateway = FakeGateway()
        store = NativeSecretStore(gateway)
        store.set("provider:p1:api_key", "secret-value")
        self.assertTrue(store.has("provider:p1:api_key"))
        self.assertEqual(store.get("provider:p1:api_key"), "secret-value")
        self.assertEqual(store.references(), ("provider:p1:api_key",))
        self.assertTrue(store.delete("provider:p1:api_key"))
        self.assertIsNone(store.get("provider:p1:api_key"))

    def test_rejects_invalid_reference_and_value(self):
        store = NativeSecretStore(FakeGateway())
        with self.assertRaises(ValueError):
            store.get("")
        with self.assertRaises(TypeError):
            store.set("provider:p1:key", 123)

    def test_config_has_stable_non_secret_namespace(self):
        config = PlatformSecretStoreConfig()
        self.assertEqual(config.service, "com.myagent.provider")
        self.assertEqual(config.target_prefix, "myagent:provider:")

    def test_unsupported_platform_fails_closed(self):
        if sys.platform == "darwin" or os.name == "nt":
            self.skipTest("This assertion targets unsupported platforms")
        with self.assertRaises(NativeSecretStoreError):
            create_platform_secret_store()


if __name__ == "__main__":
    unittest.main()
