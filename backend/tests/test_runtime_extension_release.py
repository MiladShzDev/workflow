from __future__ import annotations

import base64
import json
import unittest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_release import (
    RuntimeExtensionReleaseConfig,
    RuntimeExtensionReleaseConfigError,
)


class RuntimeExtensionReleaseConfigTests(unittest.TestCase):
    def setUp(self):
        key = Ed25519PrivateKey.generate()
        public = key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        encoded = base64.urlsafe_b64encode(public).decode().rstrip("=")
        self.document = {
            "schema_version": 1,
            "trust_store": {
                "schema_version": 1,
                "trust_domain": "runtime-extension-production",
                "keys": [{
                    "key_id": "publisher-key",
                    "algorithm": "Ed25519",
                    "public_key": encoded,
                }],
                "revoked_key_ids": [],
            },
            "publisher_by_key_id": {"publisher-key": "acme"},
            "revoked_extension_ids": [],
        }

    def test_valid_release_config_creates_host_with_release_policy(self):
        config = RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))
        self.assertEqual(config.trust_store.trust_domain, "runtime-extension-production")
        self.assertEqual(config.publisher_by_key_id["publisher-key"], "acme")
        self.assertEqual(config.revoked_extension_ids, frozenset())
        self.assertIsNotNone(config.create_host())

    def test_release_rejects_debug_trust_domain(self):
        self.document["trust_store"]["trust_domain"] = "runtime-extension-myagent-debug-test"
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError, "debug_trust_domain_forbidden"
        ):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))

    def test_debug_requires_isolated_debug_domain(self):
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError, "debug_trust_domain_not_isolated"
        ):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document), debug_mode=True)
        self.document["trust_store"]["trust_domain"] = "runtime-extension-myagent-debug-local"
        config = RuntimeExtensionReleaseConfig.from_json(
            json.dumps(self.document), debug_mode=True
        )
        self.assertTrue(config.trust_store.trust_domain.startswith("runtime-extension-myagent-debug-"))

    def test_publisher_map_must_cover_only_active_trusted_keys(self):
        self.document["publisher_by_key_id"]["unknown-key"] = "acme"
        with self.assertRaisesRegex(RuntimeExtensionReleaseConfigError, "publisher_map_invalid"):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))
        self.document["publisher_by_key_id"] = {}
        with self.assertRaisesRegex(RuntimeExtensionReleaseConfigError, "publisher_map_required"):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))

    def test_duplicate_keys_and_empty_placeholder_fail_closed(self):
        with self.assertRaisesRegex(RuntimeExtensionReleaseConfigError, "duplicate_key"):
            RuntimeExtensionReleaseConfig.from_json(
                '{"schema_version":1,"schema_version":1}'
            )
        with self.assertRaises(RuntimeExtensionReleaseConfigError):
            RuntimeExtensionReleaseConfig.from_json("{}")

    def test_revocation_ids_are_unique_and_well_formed(self):
        self.document["revoked_extension_ids"] = ["acme.ext", "acme.ext"]
        with self.assertRaisesRegex(RuntimeExtensionReleaseConfigError, "revocation_id_duplicate"):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))

    def test_descriptor_publisher_map_is_optional_but_strict_when_configured(self):
        config = RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError,
            "extension_descriptor_publisher_map_required",
        ):
            config.create_descriptor_trust_policy()

        self.document["descriptor_publisher_by_key_id"] = {"publisher-key": "acme"}
        self.document["revoked_descriptor_ids"] = ["acme.runtime.v1"]
        configured = RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))
        policy = configured.create_descriptor_trust_policy()
        self.assertEqual(configured.descriptor_publisher_by_key_id["publisher-key"], "acme")
        self.assertTrue(policy)

    def test_descriptor_publisher_map_rejects_unknown_keys_and_bad_publishers(self):
        self.document["descriptor_publisher_by_key_id"] = {"unknown-key": "acme"}
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError,
            "extension_descriptor_publisher_map_invalid",
        ):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))

        self.document["descriptor_publisher_by_key_id"] = {"publisher-key": "Bad Publisher"}
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError,
            "extension_descriptor_publisher_map_invalid",
        ):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))

    def test_descriptor_revocation_ids_must_be_unique_and_valid(self):
        self.document["revoked_descriptor_ids"] = [
            "acme.runtime.v1", "acme.runtime.v1"
        ]
        with self.assertRaisesRegex(
            RuntimeExtensionReleaseConfigError,
            "extension_descriptor_revocation_id_duplicate",
        ):
            RuntimeExtensionReleaseConfig.from_json(json.dumps(self.document))


if __name__ == "__main__":
    unittest.main()
