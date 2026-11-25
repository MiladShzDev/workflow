from __future__ import annotations

import base64
import json
import tempfile
import unittest
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_release import (
    RuntimeExtensionReleaseConfig,
    RuntimeExtensionReleaseConfigError,
    load_debug_runtime_extension_trust_config,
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


    def _debug_config_text(self):
        document = json.loads(json.dumps(self.document))
        document["trust_store"]["trust_domain"] = (
            "runtime-extension-myagent-debug-local-test"
        )
        return json.dumps(document)

    def test_debug_loader_accepts_only_valid_external_config(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "desktop.app"
            bundle.mkdir()
            config_path = root / "debug-extension-trust.json"
            expected = self._debug_config_text()
            config_path.write_text(expected, encoding="utf-8")

            self.assertEqual(
                load_debug_runtime_extension_trust_config(
                    config_path,
                    outside_bundle=bundle,
                ),
                expected,
            )

    def test_debug_loader_rejects_config_inside_app_bundle(self):
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary) / "desktop.app"
            bundle.mkdir()
            config_path = bundle / "debug-extension-trust.json"
            config_path.write_text(self._debug_config_text(), encoding="utf-8")

            with self.assertRaisesRegex(
                RuntimeExtensionReleaseConfigError, "inside_bundle"
            ):
                load_debug_runtime_extension_trust_config(
                    config_path,
                    outside_bundle=bundle,
                )

    def test_debug_loader_rejects_symlinked_config(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "desktop.app"
            bundle.mkdir()
            target = root / "target.json"
            target.write_text(self._debug_config_text(), encoding="utf-8")
            link = root / "debug-extension-trust.json"
            link.symlink_to(target)

            with self.assertRaisesRegex(
                RuntimeExtensionReleaseConfigError, "symlink_forbidden"
            ):
                load_debug_runtime_extension_trust_config(
                    link,
                    outside_bundle=bundle,
                )

    def test_debug_loader_rejects_release_domain_and_oversized_config(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "desktop.app"
            bundle.mkdir()
            config_path = root / "debug-extension-trust.json"

            config_path.write_text(json.dumps(self.document), encoding="utf-8")
            with self.assertRaisesRegex(
                RuntimeExtensionReleaseConfigError, "debug_trust_domain_not_isolated"
            ):
                load_debug_runtime_extension_trust_config(
                    config_path,
                    outside_bundle=bundle,
                )

            config_path.write_bytes(b" " * (64 * 1024 + 1))
            with self.assertRaisesRegex(
                RuntimeExtensionReleaseConfigError, "size_invalid"
            ):
                load_debug_runtime_extension_trust_config(
                    config_path,
                    outside_bundle=bundle,
                )


if __name__ == "__main__":
    unittest.main()
