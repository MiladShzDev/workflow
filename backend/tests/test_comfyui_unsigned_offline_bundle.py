from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from agent.inference.comfyui_unsigned_offline_bundle import (
    ComfyUIUnsignedBundleError,
    verify_comfyui_unsigned_offline_bundle,
)


class ComfyUIUnsignedOfflineBundleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    @staticmethod
    def _manifest(artifact: bytes = b"wheel bytes") -> dict:
        return {
            "schema_version": 1,
            "runtime_id": "comfyui",
            "upstream_repository": "comfyanonymous/ComfyUI",
            "upstream_version": "0.46.4",
            "upstream_commit": "a" * 40,
            "target": {
                "os": "darwin",
                "architecture": "arm64",
                "accelerator": "metal",
                "abi": "macos-arm64",
            },
            "python_abi": "cp313",
            "entrypoint": "main.py",
            "artifacts": [{
                "path": "artifacts/example.whl",
                "kind": "wheel",
                "package_name": "example",
                "package_version": "1.0",
                "size_bytes": len(artifact),
                "sha256": hashlib.sha256(artifact).hexdigest(),
            }],
        }

    def _archive(self, *, manifest: dict | None = None, artifact: bytes = b"wheel bytes",
                 extra: tuple[tuple[str, bytes], ...] = ()) -> tuple[Path, str]:
        path = self.root / "bundle.zip"
        payload = json.dumps(manifest or self._manifest(artifact), separators=(",", ":")).encode()
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", payload)
            archive.writestr("artifacts/example.whl", artifact)
            for name, data in extra:
                archive.writestr(name, data)
        return path, hashlib.sha256(path.read_bytes()).hexdigest()

    def test_valid_bundle_is_verified_without_publisher_claim(self):
        path, digest = self._archive()
        result = verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)
        self.assertEqual(result.archive_sha256, digest)
        self.assertEqual(result.artifact_members, (
            (hashlib.sha256(b"wheel bytes").hexdigest(), "artifacts/example.whl", 11),
        ))
        self.assertFalse(result.publisher_identity_verified)
        self.assertFalse(result.signed_candidate_bound)
        self.assertEqual(len(result.bundle_fingerprint), 64)

    def test_archive_digest_mismatch_is_rejected(self):
        path, _ = self._archive()
        with self.assertRaisesRegex(ComfyUIUnsignedBundleError, "archive_digest_mismatch"):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256="0" * 64)

    def test_duplicate_manifest_keys_are_rejected(self):
        path = self.root / "duplicate.zip"
        raw = b'{"schema_version":1,"schema_version":1}'
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("manifest.json", raw)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaises(ComfyUIUnsignedBundleError):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)

    def test_unlisted_archive_member_is_rejected(self):
        path, digest = self._archive(extra=(("unexpected.bin", b"x"),))
        with self.assertRaisesRegex(ComfyUIUnsignedBundleError, "inventory_mismatch"):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)

    def test_artifact_byte_tampering_is_rejected(self):
        manifest = self._manifest(b"approved")
        path, digest = self._archive(manifest=manifest, artifact=b"tampered")
        with self.assertRaises(ComfyUIUnsignedBundleError):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)

    def test_wrong_target_is_rejected(self):
        manifest = self._manifest()
        manifest["target"]["architecture"] = "x86_64"
        path, digest = self._archive(manifest=manifest)
        with self.assertRaisesRegex(ComfyUIUnsignedBundleError, "identity_invalid"):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)

    def test_path_traversal_artifact_is_rejected(self):
        manifest = self._manifest()
        manifest["artifacts"][0]["path"] = "artifacts/../escape.whl"
        path, digest = self._archive(manifest=manifest)
        with self.assertRaises(ComfyUIUnsignedBundleError):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)


    def test_symlink_member_is_rejected(self):
        path = self.root / "symlink.zip"
        payload = json.dumps(self._manifest(), separators=(",", ":")).encode()
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("manifest.json", payload)
            archive.writestr("artifacts/example.whl", b"wheel bytes")
            link = zipfile.ZipInfo("artifacts/link")
            link.create_system = 3
            link.external_attr = (0o120777 << 16)
            archive.writestr(link, b"../outside")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ComfyUIUnsignedBundleError, "zip_member_invalid"):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)

    def test_encrypted_member_is_rejected(self):
        path = self.root / "encrypted-flag.zip"
        payload = json.dumps(self._manifest(), separators=(",", ":")).encode()
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("manifest.json", payload)
            archive.writestr("artifacts/example.whl", b"wheel bytes")
        raw = bytearray(path.read_bytes())
        # Set the traditional encryption flag in the local and central headers.
        local = raw.find(b"PK\\x03\\x04")
        central = raw.find(b"PK\\x01\\x02")
        self.assertGreaterEqual(local, 0)
        self.assertGreaterEqual(central, 0)
        raw[local + 6] |= 1
        raw[central + 8] |= 1
        path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        with self.assertRaisesRegex(ComfyUIUnsignedBundleError, "zip_member_invalid"):
            verify_comfyui_unsigned_offline_bundle(path, expected_archive_sha256=digest)



if __name__ == "__main__":
    unittest.main()
