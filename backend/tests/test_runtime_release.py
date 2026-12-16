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

from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
)
from scripts.runtime_release import render_config, sign_manifest


class RuntimeReleasePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir()
        self.archive = b"reviewed-runtime-package-fixture"
        (self.artifacts / "runtime.zip").write_bytes(self.archive)
        self.private_key = Ed25519PrivateKey.generate()
        raw_seed = self.private_key.private_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PrivateFormat.Raw,
            encryption_algorithm=serialization.NoEncryption(),
        )
        self.key = base64.urlsafe_b64encode(raw_seed).decode("ascii").rstrip("=")
        self.env = {"MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY": self.key}
        self.manifest_path = self.root / "manifest.json"
        issued_at = datetime.now(timezone.utc).replace(microsecond=0)
        expires_at = issued_at + timedelta(days=7)
        self.manifest_path.write_text(json.dumps({
            "schema_version": 2,
            "manifest_sequence": 1,
            "issued_at": issued_at.isoformat().replace("+00:00", "Z"),
            "expires_at": expires_at.isoformat().replace("+00:00", "Z"),
            "packages": [{
                "runtime_id": "llama.cpp-cli",
                "version": "1.2.3",
                "release_id": "release-123",
                "os": "darwin",
                "architecture": "arm64",
                "backend": "cpu",
                "abi": "macos-arm64",
                "minimum_app_version": "1.0.0",
                "artifact_url": "https://downloads.example.test/runtime.zip",
                "archive": {
                    "format": "zip",
                    "size_bytes": len(self.archive),
                    "unpacked_size_bytes": 2048,
                    "sha256": hashlib.sha256(self.archive).hexdigest(),
                    "max_entries": 20,
                    "allow_symlinks": False,
                },
                "entrypoint": {"path": "bin/runtime", "kind": "native_executable"},
                "resources": {
                    "minimum_ram_bytes": 1024 * 1024 * 1024,
                    "download_bytes": len(self.archive),
                    "unpacked_bytes": 2048,
                    "rollback_reserve_bytes": 4096,
                },
                "dependencies": [],
                "required_capabilities": ["cpu"],
                "license_id": "MIT",
                "source_url": "https://github.com/example/runtime",
                "source_revision": "a" * 40,
                "provenance_url": "https://github.com/example/runtime/releases/tag/v1.2.3",
            }],
        }, separators=(",", ":")))

    def tearDown(self):
        self.temp.cleanup()

    def test_sign_manifest_verifies_local_artifact_and_emits_verifiable_envelope(self):
        output = self.root / "envelope.json"
        with patch.dict(os.environ, self.env, clear=True):
            sign_manifest(Namespace(
                allowed_host=["downloads.example.test"],
                manifest=str(self.manifest_path),
                artifact_dir=str(self.artifacts),
                output=str(output),
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))
        envelope = json.loads(output.read_text())
        payload = base64.urlsafe_b64decode(envelope["payload_base64url"] + "=" * (-len(envelope["payload_base64url"]) % 4))
        public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        verified = RuntimeManifestSignatureVerifier(
            trusted_public_keys={"release-test": public_key}
        ).verify(
            payload,
            envelope["signature"],
            replay_state=ManifestReplayState(True, 0, None),
        )
        self.assertEqual(verified.manifest_sequence, 1)
        self.assertEqual(verified.payload_sha256, hashlib.sha256(payload).hexdigest())

    def test_signing_rejects_manifest_issued_in_the_future(self):
        document = json.loads(self.manifest_path.read_text())
        document["issued_at"] = "2999-01-01T00:00:00Z"
        document["expires_at"] = "2999-01-08T00:00:00Z"
        self.manifest_path.write_text(json.dumps(document, separators=(",", ":")))
        with patch.dict(os.environ, self.env, clear=True), self.assertRaisesRegex(ValueError, "not yet valid"):
            sign_manifest(Namespace(
                allowed_host=["downloads.example.test"],
                manifest=str(self.manifest_path),
                artifact_dir=str(self.artifacts),
                output=str(self.root / "envelope.json"),
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))

    def test_signing_rejects_artifact_digest_mismatch(self):
        (self.artifacts / "runtime.zip").write_bytes(b"tampered")
        with patch.dict(os.environ, self.env, clear=True), self.assertRaisesRegex(ValueError, "artifact size mismatch|artifact SHA-256 mismatch"):
            sign_manifest(Namespace(
                allowed_host=["downloads.example.test"],
                manifest=str(self.manifest_path),
                artifact_dir=str(self.artifacts),
                output=str(self.root / "envelope.json"),
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))

    def test_render_config_exports_only_public_key_and_valid_schema(self):
        output = self.root / "runtime-acquisition-config.json"
        with patch.dict(os.environ, self.env, clear=True):
            render_config(Namespace(
                allowed_host=["downloads.example.test"],
                manifest_endpoint="https://downloads.example.test/runtime/manifest.json",
                output=str(output),
                trust_domain="myagent-runtime-production",
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))
        document = json.loads(output.read_text())
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["manifest_endpoint"], "https://downloads.example.test/runtime/manifest.json")
        self.assertEqual(document["trust_store"]["keys"][0]["algorithm"], "Ed25519")
        from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
        parsed = RuntimeAcquisitionConfig.from_mapping(document)
        self.assertEqual(parsed.manifest_endpoint, "https://downloads.example.test/runtime/manifest.json")
        self.assertIn("downloads.example.test", parsed.allowed_hosts)
        self.assertNotIn(self.key, output.read_text())

    def test_render_config_rejects_endpoint_outside_allowlist(self):
        with patch.dict(os.environ, self.env, clear=True), self.assertRaisesRegex(ValueError, "allowlisted hostname"):
            render_config(Namespace(
                allowed_host=["downloads.example.test"],
                manifest_endpoint="https://evil.example.test/manifest.json",
                output=str(self.root / "config.json"),
                trust_domain="myagent-runtime-production",
                key_id="release-test",
                key_env="MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY",
            ))


if __name__ == "__main__":
    unittest.main()
