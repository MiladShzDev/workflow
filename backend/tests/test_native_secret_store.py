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


class _FakeSecurity:
    """Minimal stand-in for macOS Security.framework return codes."""

    NOT_FOUND = -25300

    def __init__(self, find_status):
        self.find_status = find_status
        self.added = []

    def SecKeychainFindGenericPassword(self, *args):
        return self.find_status

    def SecKeychainAddGenericPassword(self, *args):
        self.added.append(args)
        return 0

    def SecKeychainItemDelete(self, item):
        return 0


def _macos_gateway(fake):
    from agent.providers.native_secrets import _MacOSKeychainGateway

    gateway = object.__new__(_MacOSKeychainGateway)
    gateway._security = fake
    gateway._config = PlatformSecretStoreConfig()
    return gateway


class MacOSKeychainNotFoundTests(unittest.TestCase):
    def test_item_not_found_status_is_not_an_error_on_first_save(self):
        fake = _FakeSecurity(_FakeSecurity.NOT_FOUND)
        gateway = _macos_gateway(fake)
        self.assertIsNone(gateway.get("hugging_face:model_package_download:token"))
        gateway.set("hugging_face:model_package_download:token", "hf_oauth_" + "a" * 40)
        self.assertEqual(len(fake.added), 1)

    def test_delete_of_missing_item_returns_false(self):
        gateway = _macos_gateway(_FakeSecurity(_FakeSecurity.NOT_FOUND))
        self.assertFalse(gateway.delete("missing:reference"))

    def test_other_keychain_failures_still_fail_closed(self):
        gateway = _macos_gateway(_FakeSecurity(-25308))
        with self.assertRaisesRegex(NativeSecretStoreError, "Keychain lookup failed: -25308"):
            gateway.get("any:reference")
        with self.assertRaises(NativeSecretStoreError):
            gateway.set("any:reference", "value")


if __name__ == "__main__":
    unittest.main()
