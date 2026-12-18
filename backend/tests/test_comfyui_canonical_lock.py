from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.comfyui_canonical_lock import (
    ComfyUICanonicalLockError,
    build_canonical_lock,
)


def _seal(value: dict, field: str) -> dict:
    payload = dict(value)
    payload.pop(field, None)
    if field == "wheelhouse_fingerprint":
        payload.pop("acquired_at", None)
        payload.pop("elapsed_seconds", None)
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    value[field] = hashlib.sha256(encoded).hexdigest()
    return value


class ComfyUICanonicalLockTests(unittest.TestCase):
    def _fixtures(self, root: Path):
        wheel_bytes = b"verified wheel bytes"
        wheel_digest = hashlib.sha256(wheel_bytes).hexdigest()
        filename = "demo_package-1.0.0-py3-none-any.whl"
        evidence = {
            "schema": "myagent.comfyui-target-host-resolution-evidence.v1",
            "runtime_id": "comfyui",
            "profile": "stable-pypi",
            "source": {"commit": "4fcb66254e833ef1f22a81f8bcdd033b57579618"},
            "target": {"os": "darwin", "architecture": "arm64"},
            "packages": [
                {
                    "project": "demo-package",
                    "version": "1.0.0",
                    "filename": filename,
                    "url": "https://files.pythonhosted.org/packages/demo/" + filename,
                    "sha256": wheel_digest,
                    "wheel_tag": "py3-none-any",
                    "is_direct": False,
                    "requested": True,
                }
            ],
            "package_count": 1,
            "wheel_bytes_downloaded_and_verified": False,
            "runtime_installable": False,
        }
        _seal(evidence, "evidence_sha256")
        audit = {
            "schema": "myagent.comfyui-resolution-closure-audit.v1",
            "input_evidence_sha256": evidence["evidence_sha256"],
            "package_count": 1,
            "root_packages": ["demo-package"],
            "dependency_edges": [],
            "dependency_closure_complete": True,
            "wheel_bytes_downloaded_and_verified": False,
            "runtime_installable": False,
            "requirements_sha256": "a" * 64,
        }
        _seal(audit, "audit_fingerprint")
        wheelhouse = root / "wheelhouse"
        (wheelhouse / "wheels").mkdir(parents=True)
        (wheelhouse / "wheels" / filename).write_bytes(wheel_bytes)
        manifest = {
            "schema": "myagent.comfyui-wheelhouse-acquisition.v1",
            "runtime_id": "comfyui",
            "source_commit": evidence["source"]["commit"],
            "target": evidence["target"],
            "input_evidence_sha256": evidence["evidence_sha256"],
            "input_audit_fingerprint": audit["audit_fingerprint"],
            "packages": [
                {
                    "project": "demo-package",
                    "version": "1.0.0",
                    "filename": filename,
                    "size_bytes": len(wheel_bytes),
                    "expected_sha256": wheel_digest,
                    "actual_sha256": wheel_digest,
                    "digest_match": True,
                    "digest_source": "pypi_release_metadata_cross_checked",
                }
            ],
            "package_count": 1,
            "total_size_bytes": len(wheel_bytes),
            "byte_verification_status": "verified_against_pypi_release_metadata",
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "installable": False,
            "acquired_at": "2026-12-18T00:00:00+00:00",
            "elapsed_seconds": 1.0,
        }
        _seal(manifest, "wheelhouse_fingerprint")
        (wheelhouse / "wheelhouse-verification.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        evidence_path = root / "evidence.json"
        audit_path = root / "audit.json"
        evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        return evidence_path, audit_path, wheelhouse, filename, wheel_bytes

    def test_builds_lock_only_after_rehashing_exact_wheel_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence, audit, wheelhouse, _filename, _payload = self._fixtures(root)
            output = root / "runtime-lock.json"
            with patch(
                "agent.inference.comfyui_canonical_lock.audit_evidence",
                return_value=json.loads(audit.read_text()),
            ):
                lock = build_canonical_lock(evidence, audit, wheelhouse, output)
            self.assertTrue(output.is_file())
            self.assertEqual(lock["package_count"], 1)
            self.assertEqual(
                lock["artifact_integrity"],
                "wheel_bytes_verified_against_pypi_release_metadata",
            )
            self.assertFalse(lock["publisher_identity_verified"])
            self.assertFalse(lock["runtime_installable"])
            self.assertEqual(
                json.loads(output.read_text())["lock_fingerprint"],
                lock["lock_fingerprint"],
            )

    def test_rejects_modified_wheel_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence, audit, wheelhouse, filename, _payload = self._fixtures(root)
            (wheelhouse / "wheels" / filename).write_bytes(b"tampered")
            with (
                patch(
                    "agent.inference.comfyui_canonical_lock.audit_evidence",
                    return_value=json.loads(audit.read_text()),
                ),
                self.assertRaisesRegex(
                    ComfyUICanonicalLockError, "COMFYUI_LOCK_WHEEL_BYTES_MISMATCH"
                ),
            ):
                build_canonical_lock(
                    evidence, audit, wheelhouse, root / "runtime-lock.json"
                )

    def test_rejects_unexpected_wheelhouse_member(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence, audit, wheelhouse, _filename, _payload = self._fixtures(root)
            (wheelhouse / "wheels" / "extra.whl").write_bytes(b"extra")
            with (
                patch(
                    "agent.inference.comfyui_canonical_lock.audit_evidence",
                    return_value=json.loads(audit.read_text()),
                ),
                self.assertRaisesRegex(
                    ComfyUICanonicalLockError,
                    "COMFYUI_LOCK_WHEEL_INVENTORY_MISMATCH",
                ),
            ):
                build_canonical_lock(
                    evidence, audit, wheelhouse, root / "runtime-lock.json"
                )

    def test_rejects_manifest_rebound_to_different_audit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence, audit, wheelhouse, _filename, _payload = self._fixtures(root)
            manifest_path = wheelhouse / "wheelhouse-verification.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["input_audit_fingerprint"] = "b" * 64
            _seal(manifest, "wheelhouse_fingerprint")
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with (
                patch(
                    "agent.inference.comfyui_canonical_lock.audit_evidence",
                    return_value=json.loads(audit.read_text()),
                ),
                self.assertRaisesRegex(
                    ComfyUICanonicalLockError,
                    "COMFYUI_LOCK_WHEELHOUSE_BINDING_MISMATCH",
                ),
            ):
                build_canonical_lock(
                    evidence, audit, wheelhouse, root / "runtime-lock.json"
                )


if __name__ == "__main__":
    unittest.main()
