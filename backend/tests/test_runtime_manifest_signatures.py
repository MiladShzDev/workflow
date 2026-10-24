import base64
import json
import unittest
from datetime import datetime, timezone

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_signatures import (
    ManifestReplayState,
    RuntimeManifestSignatureVerifier,
    RuntimeManifestVerificationError,
)


class RuntimeManifestSignatureVerifierTests(unittest.TestCase):
    def setUp(self):
        self.private_key = Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.verifier = RuntimeManifestSignatureVerifier(
            trusted_public_keys={"release-2026": self.public_key}
        )
        self.now = datetime(2026, 10, 23, 12, 0, tzinfo=timezone.utc)
        self.replay_state = ManifestReplayState(
            initialized=True, highest_sequence=0, last_payload_sha256=None
        )

    def _payload(self, **overrides):
        document = {
            "schema_version": 1,
            "manifest_sequence": 1,
            "issued_at": "2026-10-23T11:00:00Z",
            "expires_at": "2026-10-24T11:00:00Z",
            "packages": [{"runtime_id": "llama.cpp-cli"}],
        }
        document.update(overrides)
        return json.dumps(document, separators=(",", ":")).encode("utf-8")

    def _envelope(self, payload, *, key_id="release-2026", algorithm="Ed25519"):
        signature = self.private_key.sign(payload)
        return {
            "algorithm": algorithm,
            "key_id": key_id,
            "signature": base64.urlsafe_b64encode(signature).decode("ascii").rstrip("="),
        }

    def _verify(self, payload=None, envelope=None, **kwargs):
        payload = self._payload() if payload is None else payload
        envelope = self._envelope(payload) if envelope is None else envelope
        return self.verifier.verify(
            payload, envelope, replay_state=self.replay_state, now=self.now, **kwargs
        )

    def test_accepts_valid_signature_and_returns_exact_payload_digest(self):
        payload = self._payload()
        result = self._verify(payload)
        self.assertEqual(result.payload, payload)
        self.assertEqual(result.manifest_sequence, 1)
        self.assertEqual(len(result.payload_sha256), 64)

    def test_rejects_payload_tampering_after_signing(self):
        payload = self._payload()
        envelope = self._envelope(payload)
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "invalid_signature"):
            self._verify(payload + b" ", envelope)

    def test_rejects_unknown_key_and_unsupported_algorithm(self):
        payload = self._payload()
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "unknown_trusted_key"):
            self._verify(payload, self._envelope(payload, key_id="unknown"))
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "unsupported_signature_algorithm"):
            self._verify(payload, self._envelope(payload, algorithm="Ed25519ph"))

    def test_rejects_malformed_signature_envelope(self):
        payload = self._payload()
        for envelope in (
            {"algorithm": "Ed25519", "key_id": "release-2026", "signature": "%%%"},
            {"algorithm": "Ed25519", "key_id": "release-2026"},
            {"algorithm": "Ed25519", "key_id": "release-2026", "signature": "A" * 86},
        ):
            with self.subTest(envelope=envelope), self.assertRaises(RuntimeManifestVerificationError):
                self._verify(payload, envelope)

    def test_rejects_unsupported_schema_and_invalid_manifest_fields(self):
        for payload in (
            self._payload(schema_version=3),
            self._payload(schema_version=1.0),
            self._payload(manifest_sequence=True),
            self._payload(packages=[]),
        ):
            with self.subTest(payload=payload), self.assertRaises(RuntimeManifestVerificationError):
                self._verify(payload)

    def test_rejects_duplicate_json_keys(self):
        payload = (
            b'{"schema_version":1,"manifest_sequence":1,"manifest_sequence":2,'
            b'"issued_at":"2026-10-23T11:00:00Z","expires_at":"2026-10-24T11:00:00Z",'
            b'"packages":[{"runtime_id":"llama.cpp-cli"}]}'
        )
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "duplicate_json_key"):
            self._verify(payload)

    def test_rejects_expired_and_future_manifests(self):
        for overrides, reason in (
            ({"expires_at": "2026-10-23T11:59:59Z"}, "manifest_expired"),
            ({"issued_at": "2026-10-23T12:00:01Z"}, "manifest_not_yet_valid"),
        ):
            payload = self._payload(**overrides)
            with self.subTest(reason=reason), self.assertRaisesRegex(RuntimeManifestVerificationError, reason):
                self._verify(payload)

    def test_rejects_uninitialized_or_invalid_replay_state(self):
        payload = self._payload()
        envelope = self._envelope(payload)
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "replay_state_uninitialized"):
            self.verifier.verify(
                payload, envelope,
                replay_state=ManifestReplayState(False, 0, None), now=self.now,
            )
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "invalid_replay_state"):
            self.verifier.verify(
                payload, envelope,
                replay_state=ManifestReplayState(True, 2, None), now=self.now,
            )

    def test_rejects_lower_sequence_and_changed_payload_at_same_sequence(self):
        payload = self._payload()
        digest = self._verify(payload).payload_sha256
        envelope = self._envelope(payload)
        lower_state = ManifestReplayState(True, 2, "a" * 64)
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "manifest_replay_or_downgrade"):
            self.verifier.verify(payload, envelope, replay_state=lower_state, now=self.now)
        changed_payload = self._payload(issued_at="2026-10-23T10:59:00Z")
        same_sequence_state = ManifestReplayState(True, 1, digest)
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "manifest_sequence_payload_mismatch"):
            self.verifier.verify(
                changed_payload, self._envelope(changed_payload),
                replay_state=same_sequence_state, now=self.now,
            )

    def test_accepts_identical_payload_at_current_sequence(self):
        payload = self._payload()
        digest = self._verify(payload).payload_sha256
        state = ManifestReplayState(True, 1, digest)
        result = self.verifier.verify(
            payload, self._envelope(payload), replay_state=state, now=self.now
        )
        self.assertEqual(result.payload_sha256, digest)

    def test_rejects_invalid_timestamp_and_invalid_utf8(self):
        payload = self._payload(issued_at="2026-10-23 11:00:00Z")
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "invalid_issued_at"):
            self._verify(payload)
        invalid_utf8 = b"\\xff"
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "invalid_manifest_json"):
            self._verify(invalid_utf8)

    def test_verified_manifest_is_recursively_immutable(self):
        result = self._verify()
        with self.assertRaises(TypeError):
            result.manifest["schema_version"] = 2
        with self.assertRaises(TypeError):
            result.manifest["packages"][0]["runtime_id"] = "other-runtime"

    def test_rejects_oversized_payload(self):
        verifier = RuntimeManifestSignatureVerifier(
            trusted_public_keys={"release-2026": self.public_key},
            max_payload_bytes=10,
        )
        payload = self._payload()
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "payload_too_large"):
            verifier.verify(
                payload, self._envelope(payload),
                replay_state=self.replay_state, now=self.now,
            )


if __name__ == "__main__":
    unittest.main()
