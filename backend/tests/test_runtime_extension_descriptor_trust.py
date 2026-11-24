from __future__ import annotations

import base64
import json
import unittest
from types import MappingProxyType

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_extension_descriptor_trust import (
    RuntimeExtensionDescriptorTrustError,
    RuntimeExtensionDescriptorTrustPolicy,
    parse_descriptor_signature_envelope,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore


def descriptor_payload() -> bytes:
    return json.dumps({
        "schema_version": 1,
        "descriptor_id": "acme.runtime.v1",
        "publisher": {
            "publisher_id": "acme",
            "display_name": "Acme Runtime",
            "homepage": "https://acme.example",
        },
        "runtime": {
            "runtime_id": "acme-runtime",
            "display_name": "Acme Runtime",
            "version": "1.2.3",
        },
        "source": {
            "kind": "github_release",
            "origin": "https://github.com",
            "repository": "acme/runtime",
        },
        "targets": [{
            "target_id": "macos-arm64",
            "operating_system": "darwin",
            "architecture": "arm64",
            "abi": "macos-arm64",
            "accelerator": "metal",
        }],
        "artifacts": [{
            "artifact_id": "runtime-macos-arm64",
            "target_id": "macos-arm64",
            "source_ref": "release-asset:runtime-macos-arm64",
            "media_type": "application/zip",
            "size_bytes": 1024,
            "sha256": "a" * 64,
        }],
        "requirements": [],
        "dependencies": [],
        "installation": {
            "adapter_id": "archive-installer.v1",
            "operations": [
                "download_artifact", "verify_sha256", "extract_archive",
                "register_runtime",
            ],
        },
        "inference": {
            "protocol": "openai_http",
            "formats": ["gguf"],
            "tasks": ["text_generation"],
        },
        "probes": [{
            "probe_id": "version",
            "kind": "process_version",
            "timeout_seconds": 10,
        }],
    }, separators=(",", ":")).encode()


class RuntimeExtensionDescriptorTrustTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.generate()
        public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.trust_store = RuntimeManifestTrustStore(
            trust_domain="runtime-extension-production",
            trusted_public_keys=MappingProxyType({"acme-key": public_key}),
            revoked_key_ids=frozenset(),
        )
        self.policy = RuntimeExtensionDescriptorTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"acme-key": "acme"},
        )
        self.payload = descriptor_payload()
        signature = self.private_key.sign(self.payload)
        self.envelope = {
            "algorithm": "Ed25519",
            "key_id": "acme-key",
            "signature": base64.urlsafe_b64encode(signature).decode().rstrip("="),
        }

    def test_verifies_exact_descriptor_bytes_and_publisher_binding(self):
        verified = self.policy.verify(self.payload, self.envelope)
        self.assertEqual(verified.descriptor.descriptor_id, "acme.runtime.v1")
        self.assertEqual(verified.signing_key_id, "acme-key")
        self.assertEqual(len(verified.payload_sha256), 64)

    def test_rejects_payload_tampering(self):
        tampered = self.payload.replace(b"Acme Runtime", b"Other Runtime", 1)
        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError, "descriptor_signature_invalid"
        ):
            self.policy.verify(tampered, self.envelope)

    def test_rejects_publisher_key_mismatch(self):
        policy = RuntimeExtensionDescriptorTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"acme-key": "another-publisher"},
        )
        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError, "descriptor_publisher_key_mismatch"
        ):
            policy.verify(self.payload, self.envelope)

    def test_rejects_revoked_descriptor_identity(self):
        policy = RuntimeExtensionDescriptorTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"acme-key": "acme"},
            revoked_descriptor_ids=frozenset({"acme.runtime.v1"}),
        )
        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError, "descriptor_revoked"
        ):
            policy.verify(self.payload, self.envelope)

    def test_rejects_untrusted_or_revoked_signing_key(self):
        policy = RuntimeExtensionDescriptorTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id={"other-key": "acme"},
        )
        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError, "descriptor_publisher_map_invalid"
        ):
            policy.verify(self.payload, self.envelope)

    def test_rejects_non_ed25519_and_malformed_envelopes(self):
        envelope = dict(self.envelope, algorithm="RSA")
        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError,
            "descriptor_signature_algorithm_unsupported",
        ):
            self.policy.verify(self.payload, envelope)
        with self.assertRaises(RuntimeExtensionDescriptorTrustError):
            parse_descriptor_signature_envelope(b'{"algorithm":"Ed25519","algorithm":"Ed25519"}')

    def test_rejects_oversized_payload(self):
        from agent.inference.runtime_extension_contract import MAX_DESCRIPTOR_BYTES

        with self.assertRaisesRegex(
            RuntimeExtensionDescriptorTrustError, "descriptor_payload_size_invalid"
        ):
            self.policy.verify(b"x" * (MAX_DESCRIPTOR_BYTES + 1), self.envelope)


if __name__ == "__main__":
    unittest.main()
