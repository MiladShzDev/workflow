import base64
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_loader import (
    TrustedRuntimePackageManifestError,
    TrustedRuntimePackageManifestLoader,
)
from agent.inference.runtime_manifest_trust import (
    DurableManifestReplayStore,
    RuntimeManifestTrustStore,
)


class TrustedRuntimePackageManifestLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.private_key = Ed25519PrivateKey.generate()
        public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.trust_store = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "native-runtime-test",
            "keys": [{
                "key_id": "test-release",
                "algorithm": "Ed25519",
                "public_key": base64.urlsafe_b64encode(public_key).decode().rstrip("="),
            }],
            "revoked_key_ids": [],
        })
        self.replay_store = DurableManifestReplayStore(
            self.root / "replay.json", trust_domain="native-runtime-test"
        )
        self.replay_store.initialize()
        self.loader = TrustedRuntimePackageManifestLoader(
            trust_store=self.trust_store,
            replay_store=self.replay_store,
            allowed_hosts={"downloads.example.test"},
            max_package_bytes=4096,
        )
        self.now = datetime(2026, 10, 23, 12, 0, tzinfo=timezone.utc)

    def _payload(self, *, sequence=1, package_overrides=None):
        package = {
            "runtime_id": "llama.cpp-cli",
            "version": "1.0.0",
            "os": "darwin",
            "architecture": "arm64",
            "url": "https://downloads.example.test/llama.zip",
            "sha256": "a" * 64,
            "size_bytes": 1024,
        }
        package.update(package_overrides or {})
        return json.dumps({
            "schema_version": 1,
            "manifest_sequence": sequence,
            "issued_at": "2026-10-23T11:00:00Z",
            "expires_at": "2026-10-24T11:00:00Z",
            "packages": [package],
        }, separators=(",", ":")).encode("utf-8")

    def _envelope(self, payload):
        return {
            "algorithm": "Ed25519",
            "key_id": "test-release",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(payload)
            ).decode("ascii").rstrip("="),
        }

    def test_loads_only_signed_and_policy_validated_package_metadata(self):
        payload = self._payload()
        result = self.loader.load_and_verify(
            payload, self._envelope(payload), now=self.now
        )
        selected = result.packages.select(
            "llama.cpp-cli", result.packages.packages[0].target
        )
        self.assertIsNotNone(selected)
        self.assertEqual(selected.version, "1.0.0")
        self.assertEqual(result.verified.manifest_sequence, 1)
        self.assertEqual(self.replay_store.load().highest_sequence, 1)

    def test_rejects_invalid_package_metadata_without_advancing_replay_state(self):
        payload = self._payload(package_overrides={"url": "https://attacker.example/llama.zip"})
        with self.assertRaises(TrustedRuntimePackageManifestError):
            self.loader.load_and_verify(payload, self._envelope(payload), now=self.now)
        self.assertEqual(self.replay_store.load().highest_sequence, 0)

    def test_rejects_invalid_signature_without_advancing_replay_state(self):
        payload = self._payload()
        envelope = self._envelope(payload)
        envelope["signature"] = "A" * 86
        with self.assertRaises(ValueError):
            self.loader.load_and_verify(payload, envelope, now=self.now)
        self.assertEqual(self.replay_store.load().highest_sequence, 0)

    def test_rejects_replay_after_successful_load(self):
        first = self._payload(sequence=2)
        self.loader.load_and_verify(first, self._envelope(first), now=self.now)
        replay = self._payload(sequence=1)
        with self.assertRaises(ValueError):
            self.loader.load_and_verify(replay, self._envelope(replay), now=self.now)
        self.assertEqual(self.replay_store.load().highest_sequence, 2)


if __name__ == "__main__":
    unittest.main()
