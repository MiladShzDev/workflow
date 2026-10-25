import base64
import json
import unittest
from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
)
from scripts.sign_runtime_manifest_v2 import sign_manifest_payload


class SignRuntimeManifestV2Tests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.private_key = Ed25519PrivateKey.generate()
        self.hosts = ("downloads.example.test",)

    def _payload(self, *, host="downloads.example.test", issued_delta=timedelta(0), expires_delta=timedelta(days=2)):
        document = {
            "schema_version": 2,
            "manifest_sequence": 1,
            "issued_at": (self.now + issued_delta).isoformat().replace("+00:00", "Z"),
            "expires_at": (self.now + expires_delta).isoformat().replace("+00:00", "Z"),
            "packages": [{
                "runtime_id": "llama.cpp-cli",
                "version": "1.2.3",
                "release_id": "release-123",
                "os": "darwin",
                "architecture": "arm64",
                "backend": "cpu",
                "abi": "macos-arm64",
                "minimum_app_version": "1.0.0",
                "artifact_url": f"https://{host}/runtime.zip",
                "archive": {
                    "format": "zip",
                    "size_bytes": 1024,
                    "unpacked_size_bytes": 2048,
                    "sha256": "a" * 64,
                    "max_entries": 20,
                    "allow_symlinks": False,
                },
                "entrypoint": {"path": "bin/llama-cli", "kind": "native_executable"},
                "resources": {
                    "minimum_ram_bytes": 1073741824,
                    "download_bytes": 1024,
                    "unpacked_bytes": 2048,
                    "rollback_reserve_bytes": 4096,
                },
                "dependencies": [],
                "required_capabilities": [],
                "license_id": "MIT",
                "source_url": "https://github.com/ggml-org/llama.cpp",
                "source_revision": "0123456789abcdef0123456789abcdef01234567",
                "provenance_url": "https://github.com/ggml-org/llama.cpp/releases",
            }],
        }
        return json.dumps(document, sort_keys=True, separators=(",", ":")).encode()

    def test_signs_valid_v2_payload_and_verifies_with_derived_public_key(self):
        payload = self._payload()
        output = sign_manifest_payload(
            payload, self.private_key, key_id="release-2026", allowed_hosts=self.hosts, now=self.now
        )
        envelope = json.loads(output)
        self.assertEqual(
            base64.urlsafe_b64decode(envelope["payload_base64url"] + "=="), payload
        )
        public_key = self.private_key.public_key().public_bytes_raw()
        verified = RuntimeManifestSignatureVerifier(
            trusted_public_keys={"release-2026": public_key}
        ).verify(
            payload,
            envelope["signature"],
            replay_state=ManifestReplayState(
                initialized=True, highest_sequence=0, last_payload_sha256=None
            ),
            now=self.now,
        )
        self.assertEqual(verified.manifest_sequence, 1)

    def test_rejects_artifact_host_not_in_allowlist(self):
        with self.assertRaisesRegex(ValueError, "artifact_host_not_allowed"):
            sign_manifest_payload(
                self._payload(host="untrusted.example.test"),
                self.private_key,
                key_id="release-2026",
                allowed_hosts=self.hosts,
                now=self.now,
            )

    def test_rejects_expired_payload(self):
        with self.assertRaisesRegex(ValueError, "manifest_expired"):
            sign_manifest_payload(
                self._payload(issued_delta=timedelta(seconds=-2), expires_delta=timedelta(seconds=-1)),
                self.private_key,
                key_id="release-2026",
                allowed_hosts=self.hosts,
                now=self.now,
            )


if __name__ == "__main__":
    unittest.main()
