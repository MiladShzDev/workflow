from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.audit_comfyui_wheelhouse import (
    ComfyUIWheelhouseAuditError,
    audit_comfyui_wheelhouse,
)


def _seal(value: dict, field: str, *, excluded: tuple[str, ...] = ()) -> dict:
    payload = dict(value)
    payload.pop(field, None)
    for key in excluded:
        payload.pop(key, None)
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    value[field] = hashlib.sha256(canonical).hexdigest()
    return value


class ComfyUIWheelhouseAuditTests(unittest.TestCase):
    def _fixture(
        self,
        root: Path,
        *,
        license_file: bool = True,
        license_declaration: str = "LICENSE",
        metadata_name: str = "demo-package",
        extra_wheel_member: str | None = None,
    ) -> tuple[Path, Path, Path, Path, Path]:
        filename = "demo_package-1.0-py3-none-any.whl"
        dist_info = "demo_package-1.0.dist-info"
        metadata = (
            "Metadata-Version: 2.3\n"
            f"Name: {metadata_name}\n"
            "Version: 1.0\n"
            "Requires-Python: >=3.10\n"
            "License: MIT\n"
            "License-Expression: MIT\n"
            "License-File: " + license_declaration + "\n"
            "Classifier: License :: OSI Approved :: MIT License\n"
            "\n"
        )
        wheelhouse = root / "wheelhouse"
        wheel_dir = wheelhouse / "wheels"
        wheel_dir.mkdir(parents=True)
        wheel_path = wheel_dir / filename
        with ZipFile(wheel_path, "w") as archive:
            archive.writestr(f"{dist_info}/METADATA", metadata)
            if license_file:
                archive.writestr(
                    f"{dist_info}/licenses/LICENSE",
                    "MIT License\nPermission is hereby granted...\n",
                )
            if extra_wheel_member is not None:
                archive.writestr(extra_wheel_member, "extra")
        wheel_bytes = wheel_path.read_bytes()
        wheel_digest = hashlib.sha256(wheel_bytes).hexdigest()
        source = {
            "repository": "Comfy-Org/ComfyUI",
            "commit": "4fcb66254e833ef1f22a81f8bcdd033b57579618",
        }
        target = {
            "os": "darwin",
            "architecture": "arm64",
            "python_version": "3.13",
        }
        evidence = {
            "schema": "myagent.comfyui-target-host-resolution-evidence.v1",
            "runtime_id": "comfyui",
            "source": source,
            "target": target,
            "profile": "stable-pypi",
            "packages": [
                {
                    "project": "demo-package",
                    "version": "1.0",
                    "filename": filename,
                    "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                    "sha256": wheel_digest,
                    "requires_python": ">=3.10",
                    "requires_dist": [],
                }
            ],
        }
        _seal(evidence, "evidence_sha256")
        audit = {
            "schema": "myagent.comfyui-resolution-closure-audit.v1",
            "input_evidence_sha256": evidence["evidence_sha256"],
            "root_packages": ["demo-package"],
            "dependency_edges": [],
            "dependency_closure_complete": True,
            "runtime_installable": False,
        }
        _seal(audit, "audit_fingerprint")
        manifest = {
            "schema": "myagent.comfyui-wheelhouse-acquisition.v1",
            "runtime_id": "comfyui",
            "input_evidence_sha256": evidence["evidence_sha256"],
            "input_audit_fingerprint": audit["audit_fingerprint"],
            "source_commit": source["commit"],
            "target": target,
            "package_count": 1,
            "total_size_bytes": len(wheel_bytes),
            "packages": [
                {
                    "project": "demo-package",
                    "version": "1.0",
                    "filename": filename,
                    "size_bytes": len(wheel_bytes),
                    "expected_sha256": wheel_digest,
                    "actual_sha256": wheel_digest,
                    "digest_match": True,
                    "digest_source": "pypi_release_metadata_cross_checked",
                }
            ],
            "byte_verification_status": "verified_against_pypi_release_metadata",
            "publisher_identity_verified": False,
            "installable": False,
            "acquired_at": "2026-12-18T00:00:00+00:00",
            "elapsed_seconds": 1.0,
        }
        _seal(
            manifest,
            "wheelhouse_fingerprint",
            excluded=("acquired_at", "elapsed_seconds"),
        )
        lock = {
            "schema": "myagent.comfyui-canonical-runtime-lock.v1",
            "runtime_id": "comfyui",
            "source": source,
            "target": target,
            "profile": "stable-pypi",
            "input_evidence_sha256": evidence["evidence_sha256"],
            "input_audit_fingerprint": audit["audit_fingerprint"],
            "input_wheelhouse_fingerprint": manifest["wheelhouse_fingerprint"],
            "package_count": 1,
            "total_size_bytes": len(wheel_bytes),
            "root_packages": ["demo-package"],
            "packages": [
                {
                    "project": "demo-package",
                    "version": "1.0",
                    "filename": filename,
                    "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                    "size_bytes": len(wheel_bytes),
                    "sha256": wheel_digest,
                }
            ],
            "dependency_edges": [],
            "publisher_identity_verified": False,
            "license_review_complete": False,
            "sbom_complete": False,
            "runtime_installable": False,
        }
        _seal(lock, "lock_fingerprint")
        (wheelhouse / "wheelhouse-verification.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        evidence_path = root / "evidence.json"
        evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
        audit_path = root / "audit.json"
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        lock_path = root / "lock.json"
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        return lock_path, evidence_path, audit_path, wheelhouse, root / "audit-output"

    def test_writes_spdx_package_inventory_and_raw_license_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(root)
            report = audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)
            sbom = json.loads((output / report["sbom_file"]).read_text())
            package = sbom["packages"][0]
            comment = json.loads(package["comment"])

            self.assertEqual(sbom["spdxVersion"], "SPDX-2.3")
            self.assertEqual(package["licenseDeclared"], "NOASSERTION")
            self.assertEqual(comment["license_metadata"]["license_expression"], "MIT")
            self.assertEqual(len(comment["license_files"]), 1)
            self.assertEqual(report["license_review_status"], "manual_review_required")
            self.assertTrue(report["package_inventory_complete"])
            self.assertFalse(report["license_review_complete"])
            self.assertFalse(report["sbom_complete"])
            self.assertFalse(report["runtime_installable"])

    def test_rejects_wheel_bytes_that_do_not_match_the_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(root)
            (wheelhouse / "wheels" / "demo_package-1.0-py3-none-any.whl").write_bytes(
                b"tampered"
            )
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError, "COMFYUI_WHEEL_LOCK_MISMATCH"
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_extra_wheelhouse_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(root)
            (wheelhouse / "wheels" / "unexpected.whl").write_bytes(b"extra")
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError,
                "COMFYUI_WHEELHOUSE_INVENTORY_MISMATCH",
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_a_declared_license_file_missing_from_wheel(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(
                root, license_file=False
            )
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError,
                "COMFYUI_WHEEL_LICENSE_FILE_DECLARATION_MISMATCH",
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_a_license_path_traversal_declaration(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(
                root, license_declaration="../LICENSE"
            )
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError,
                "COMFYUI_WHEEL_LICENSE_FILE_DECLARATION_MISMATCH",
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_archive_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(
                root, extra_wheel_member="../outside.txt"
            )
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError, "COMFYUI_WHEEL_MEMBER_UNSAFE"
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_audit_substitution(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(root)
            value = json.loads(audit.read_text(encoding="utf-8"))
            value["root_packages"] = ["substituted-package"]
            _seal(value, "audit_fingerprint")
            audit.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError,
                "COMFYUI_WHEELHOUSE_BINDING_MISMATCH",
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_rejects_metadata_identity_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(
                root, metadata_name="different-package"
            )
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError, "COMFYUI_WHEEL_METADATA_MISMATCH"
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)

    def test_does_not_overwrite_existing_output_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            lock, evidence, audit, wheelhouse, output = self._fixture(root)
            output.mkdir()
            sentinel = output / "keep.txt"
            sentinel.write_text("unchanged", encoding="utf-8")
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAuditError,
                "COMFYUI_WHEELHOUSE_OUTPUT_PATH_INVALID",
            ):
                audit_comfyui_wheelhouse(lock, evidence, audit, wheelhouse, output)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "unchanged")


if __name__ == "__main__":
    unittest.main()
