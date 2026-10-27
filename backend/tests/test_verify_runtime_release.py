import base64
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from argparse import Namespace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.runtime_release import render_config, sign_manifest
from scripts.verify_runtime_release import (
    RuntimeReleaseVerificationError,
    verify_release_candidate,
)


class VerifyRuntimeReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir()
        self.archive = b"runtime-release-verification-fixture"
        (self.artifacts / "runtime.tar.gz").write_bytes(self.archive)
        self.private_key = Ed25519PrivateKey.generate()
        seed = self.private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        self.key = base64.urlsafe_b64encode(seed).decode("ascii").rstrip("=")
        self.env = {"MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY": self.key}
        now = datetime.now(timezone.utc).replace(microsecond=0)
        manifest = {
            "schema_version": 2,
            "manifest_sequence": 1,
            "issued_at": now.isoformat().replace("+00:00", "Z"),
            "expires_at": (now + timedelta(days=7)).isoformat().replace("+00:00", "Z"),
            "packages": [{
                "runtime_id": "llama.cpp-cli",
                "version": "1.2.3",
                "release_id": "release-123",
                "os": "darwin",
                "architecture": "arm64",
                "backend": "metal",
                "abi": "macos-arm64",
                "minimum_app_version": "1.0.0",
                "artifact_url": "https://downloads.example.test/runtime.tar.gz",
                "archive": {
                    "format": "tar.gz",
                    "size_bytes": len(self.archive),
                    "unpacked_size_bytes": 2048,
                    "sha256": hashlib.sha256(self.archive).hexdigest(),
                    "max_entries": 20,
                    "allow_symlinks": False,
                },
                "entrypoint": {"path": "bin/llama-cli", "kind": "native_executable"},
                "resources": {
                    "minimum_ram_bytes": 1024 * 1024 * 1024,
                    "download_bytes": len(self.archive),
                    "unpacked_bytes": 2048,
                    "rollback_reserve_bytes": 4096,
                },
                "dependencies": [],
                "required_capabilities": ["metal"],
                "license_id": "MIT",
                "source_url": "https://github.com/ggml-org/llama.cpp",
                "source_revision": "a" * 40,
                "provenance_url": "https://github.com/ggml-org/llama.cpp/releases",
            }],
        }
        self.manifest_path = self.root / "manifest.json"
        self.manifest_path.write_text(
            json.dumps(manifest, separators=(",", ":")), encoding="utf-8"
        )
        self.config_path = self.root / "runtime-acquisition-config.json"
        self.envelope_path = self.root / "manifest-envelope.json"
        with patch.dict(os.environ, self.env, clear=True):
            render_config(Namespace(
                allowed_host=["downloads.example.test"],
                manifest_endpoint="https://downloads.example.test/runtime/manifest.json",
                output=str(self.config_path),
                trust_domain="myagent-runtime-test",
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))
            sign_manifest(Namespace(
                allowed_host=["downloads.example.test"],
                manifest=str(self.manifest_path),
                artifact_dir=str(self.artifacts),
                output=str(self.envelope_path),
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))

    def tearDown(self):
        self.temp.cleanup()

    def _verify(self):
        return verify_release_candidate(
            config_path=self.config_path,
            manifest_path=self.manifest_path,
            envelope_path=self.envelope_path,
            artifact_dir=self.artifacts,
        )

    def test_valid_candidate_verifies_signature_contract_and_artifact(self):
        result = self._verify()
        self.assertEqual(result["status"], "verified_release_candidate")
        self.assertTrue(result["trusted"])
        self.assertFalse(result["published"])
        self.assertFalse(result["runtime_acquisition_enabled"])
        self.assertEqual(result["manifest_sequence"], 1)
        self.assertEqual(result["package_count"], 1)
        self.assertEqual(result["artifact_count"], 1)

    def test_rejects_artifact_tampering_after_signing(self):
        (self.artifacts / "runtime.tar.gz").write_bytes(b"tampered")
        with self.assertRaisesRegex(RuntimeReleaseVerificationError, "artifact_size_mismatch|artifact_sha256_mismatch"):
            self._verify()

    def test_rejects_manifest_bytes_that_differ_from_signed_payload(self):
        with self.manifest_path.open("ab") as stream:
            stream.write(b" ")
        with self.assertRaisesRegex(RuntimeReleaseVerificationError, "payload_does_not_match"):
            self._verify()

    def test_rejects_config_with_wrong_trust_key(self):
        document = json.loads(self.config_path.read_text(encoding="utf-8"))
        wrong_key = Ed25519PrivateKey.generate().public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        document["trust_store"]["keys"][0]["public_key"] = (
            base64.urlsafe_b64encode(wrong_key).decode("ascii").rstrip("=")
        )
        self.config_path.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeReleaseVerificationError, "signature_or_validity_rejected"):
            self._verify()


if __name__ == "__main__":
    unittest.main()
