import base64
import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from agent.inference.runtime_manifest_signatures import RuntimeManifestVerificationError
from agent.inference.runtime_manifest_trust import (
    DurableManifestReplayStore,
    RuntimeManifestReplayStateOwner,
    RuntimeManifestReplayStoreError,
    RuntimeManifestTrustStore,
    RuntimeManifestTrustStoreError,
)


class RuntimeManifestTrustAndReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.state_path = self.root / "replay.json"
        self.private_key = Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        self.public_key_b64 = base64.urlsafe_b64encode(self.public_key).decode().rstrip("=")
        self.trust = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "native-runtime-production",
            "keys": [{
                "key_id": "release-2026",
                "algorithm": "Ed25519",
                "public_key": self.public_key_b64,
            }],
            "revoked_key_ids": [],
        })
        self.verifier = self.trust.create_verifier()
        self.store = DurableManifestReplayStore(
            self.state_path, trust_domain="native-runtime-production"
        )
        self.now = datetime(2026, 10, 23, 12, 0, tzinfo=timezone.utc)

    def _payload(self, sequence=1, **overrides):
        document = {
            "schema_version": 1,
            "manifest_sequence": sequence,
            "issued_at": "2026-10-23T11:00:00Z",
            "expires_at": "2026-10-24T11:00:00Z",
            "packages": [{"runtime_id": "llama.cpp-cli"}],
        }
        document.update(overrides)
        return json.dumps(document, separators=(",", ":")).encode()

    def _envelope(self, payload):
        return {
            "algorithm": "Ed25519",
            "key_id": "release-2026",
            "signature": base64.urlsafe_b64encode(
                self.private_key.sign(payload)
            ).decode().rstrip("="),
        }

    def test_trust_store_builds_verifier_from_release_key(self):
        payload = self._payload()
        self.store.initialize()
        result = self.store.verify_and_record(
            self.verifier, payload, self._envelope(payload), now=self.now
        )
        self.assertEqual(result.manifest_sequence, 1)
        self.assertEqual(self.store.load().highest_sequence, 1)

    def test_rejects_revoked_key(self):
        document = {
            "schema_version": 1,
            "trust_domain": "native-runtime-production",
            "keys": [{
                "key_id": "release-2026",
                "algorithm": "Ed25519",
                "public_key": self.public_key_b64,
            }],
            "revoked_key_ids": ["release-2026"],
        }
        with self.assertRaisesRegex(RuntimeManifestTrustStoreError, "no_active_trusted_keys"):
            RuntimeManifestTrustStore.from_mapping(document)


    def test_revoked_key_is_excluded_when_rotated_key_remains_active(self):
        replacement = Ed25519PrivateKey.generate().public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )
        replacement_b64 = base64.urlsafe_b64encode(replacement).decode().rstrip("=")
        store = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "native-runtime-production",
            "keys": [
                {
                    "key_id": "release-2026",
                    "algorithm": "Ed25519",
                    "public_key": self.public_key_b64,
                },
                {
                    "key_id": "release-2027",
                    "algorithm": "Ed25519",
                    "public_key": replacement_b64,
                },
            ],
            "revoked_key_ids": ["release-2026"],
        })
        self.assertEqual(set(store.trusted_public_keys), {"release-2027"})
        self.assertEqual(store.revoked_key_ids, frozenset({"release-2026"}))

    def test_rejects_unknown_revoked_key_and_duplicate_key_ids(self):
        base = {
            "schema_version": 1,
            "trust_domain": "native-runtime-production",
            "keys": [{
                "key_id": "release-2026",
                "algorithm": "Ed25519",
                "public_key": self.public_key_b64,
            }],
            "revoked_key_ids": ["unknown"],
        }
        with self.assertRaisesRegex(RuntimeManifestTrustStoreError, "revoked_key_not_in_trust_store"):
            RuntimeManifestTrustStore.from_mapping(base)
        duplicate = dict(base, revoked_key_ids=[], keys=base["keys"] * 2)
        with self.assertRaisesRegex(RuntimeManifestTrustStoreError, "duplicate_trust_store_key_id"):
            RuntimeManifestTrustStore.from_mapping(duplicate)

    def test_rejects_unsupported_algorithm_and_malformed_key(self):
        base = {
            "schema_version": 1,
            "trust_domain": "native-runtime-production",
            "keys": [{
                "key_id": "release-2026",
                "algorithm": "Ed25519ph",
                "public_key": self.public_key_b64,
            }],
            "revoked_key_ids": [],
        }
        with self.assertRaisesRegex(RuntimeManifestTrustStoreError, "unsupported_trust_store_algorithm"):
            RuntimeManifestTrustStore.from_mapping(base)
        bad_key = dict(base, keys=[dict(base["keys"][0], algorithm="Ed25519", public_key="x" * 43)])
        with self.assertRaisesRegex(RuntimeManifestTrustStoreError, "invalid_trust_store_public_key"):
            RuntimeManifestTrustStore.from_mapping(bad_key)

    def test_replay_state_owner_provisions_private_store_only_explicitly(self):
        owner = RuntimeManifestReplayStateOwner(self.root, trust_domain="native-runtime-production")
        self.assertFalse(owner.store_path.exists())
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_directory_unavailable"):
            owner.open_existing()
        store = owner.provision()
        self.assertEqual(store.load().highest_sequence, 0)
        self.assertEqual(owner.store_path.name, "runtime-manifest-replay.json")
        import stat
        self.assertEqual(stat.S_IMODE(owner.store_path.parent.stat().st_mode) & 0o077, 0)
        self.assertEqual(owner.open_existing().load().highest_sequence, 0)

    def test_replay_state_owner_never_overwrites_existing_checkpoint(self):
        owner = RuntimeManifestReplayStateOwner(self.root, trust_domain="native-runtime-production")
        owner.provision()
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_already_exists"):
            owner.provision()
        self.assertEqual(owner.open_existing().load().highest_sequence, 0)

    def test_replay_state_owner_rejects_symlink_directory(self):
        owner = RuntimeManifestReplayStateOwner(self.root, trust_domain="native-runtime-production")
        other = self.root / "other-runtime-security"
        other.mkdir(mode=0o700)
        try:
            owner.store_path.parent.symlink_to(other, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable on this platform")
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_directory_symlink_forbidden"):
            owner.provision()

    def test_replay_state_owner_rejects_non_private_directory(self):
        owner = RuntimeManifestReplayStateOwner(self.root, trust_domain="native-runtime-production")
        owner.store_path.parent.mkdir(mode=0o755)
        owner.store_path.parent.chmod(0o755)
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_directory_not_private"):
            owner.provision()

    def test_missing_state_is_not_implicitly_bootstrapped(self):
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_missing_or_not_regular"):
            self.store.load()

    def test_initialize_is_explicit_and_refuses_overwrite(self):
        self.store.initialize()
        self.assertEqual(self.store.load().highest_sequence, 0)
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_already_exists"):
            self.store.initialize()

    def test_advances_durable_sequence_and_survives_new_instance(self):
        self.store.initialize()
        for sequence in (1, 2):
            payload = self._payload(sequence)
            self.store.verify_and_record(
                self.verifier, payload, self._envelope(payload), now=self.now
            )
        reopened = DurableManifestReplayStore(
            self.state_path, trust_domain="native-runtime-production"
        )
        self.assertEqual(reopened.load().highest_sequence, 2)

    def test_rejects_replay_and_does_not_change_checkpoint(self):
        self.store.initialize()
        payload = self._payload(2)
        self.store.verify_and_record(
            self.verifier, payload, self._envelope(payload), now=self.now
        )
        lower = self._payload(1)
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "manifest_replay_or_downgrade"):
            self.store.verify_and_record(
                self.verifier, lower, self._envelope(lower), now=self.now
            )
        self.assertEqual(self.store.load().highest_sequence, 2)

    def test_rejects_same_sequence_payload_substitution(self):
        self.store.initialize()
        payload = self._payload(3)
        self.store.verify_and_record(
            self.verifier, payload, self._envelope(payload), now=self.now
        )
        substituted = self._payload(3, issued_at="2026-10-23T10:59:00Z")
        with self.assertRaisesRegex(RuntimeManifestVerificationError, "manifest_sequence_payload_mismatch"):
            self.store.verify_and_record(
                self.verifier, substituted, self._envelope(substituted), now=self.now
            )
        self.assertEqual(self.store.load().last_payload_sha256, hashlib.sha256(payload).hexdigest())

    def test_rejects_verifier_from_another_trust_domain(self):
        self.store.initialize()
        other_trust = RuntimeManifestTrustStore.from_mapping({
            "schema_version": 1,
            "trust_domain": "another-domain",
            "keys": [{
                "key_id": "release-2026",
                "algorithm": "Ed25519",
                "public_key": self.public_key_b64,
            }],
            "revoked_key_ids": [],
        })
        payload = self._payload()
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_trust_domain_mismatch"):
            self.store.verify_and_record(
                other_trust.create_verifier(), payload, self._envelope(payload), now=self.now
            )
        self.assertEqual(self.store.load().highest_sequence, 0)

    def test_bad_signature_does_not_advance_state(self):
        self.store.initialize()
        payload = self._payload()
        envelope = self._envelope(payload)
        envelope["signature"] = "A" * 86
        with self.assertRaises(RuntimeManifestVerificationError):
            self.store.verify_and_record(self.verifier, payload, envelope, now=self.now)
        self.assertEqual(self.store.load().highest_sequence, 0)

    def test_rejects_corrupt_state_and_trust_domain_mismatch(self):
        self.store.initialize()
        wrong_domain = DurableManifestReplayStore(
            self.state_path, trust_domain="another-domain"
        )
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_trust_domain_mismatch"):
            wrong_domain.load()
        self.state_path.write_text(
            '{"schema_version":1,"schema_version":1,"trust_domain":"native-runtime-production",'
            '"initialized":true,"highest_sequence":0,"last_payload_sha256":null}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_corrupt_or_unreadable"):
            self.store.load()
        self.state_path.write_text("{broken", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_corrupt_or_unreadable"):
            self.store.load()

    def test_rejects_symlink_state(self):
        self.store.initialize()
        other = self.root / "other.json"
        other.write_text(self.state_path.read_text(encoding="utf-8"), encoding="utf-8")
        self.state_path.unlink()
        try:
            self.state_path.symlink_to(other)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable on this platform")
        with self.assertRaisesRegex(RuntimeManifestReplayStoreError, "replay_state_symlink_forbidden|replay_state_missing_or_not_regular"):
            self.store.load()

    def test_equal_sequence_identical_payload_is_idempotent(self):
        self.store.initialize()
        payload = self._payload(4)
        first = self.store.verify_and_record(
            self.verifier, payload, self._envelope(payload), now=self.now
        )
        second = self.store.verify_and_record(
            self.verifier, payload, self._envelope(payload), now=self.now
        )
        self.assertEqual(first.payload_sha256, second.payload_sha256)
        self.assertEqual(self.store.load().highest_sequence, 4)


if __name__ == "__main__":
    unittest.main()
