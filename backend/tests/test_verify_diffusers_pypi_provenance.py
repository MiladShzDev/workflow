from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from scripts.verify_diffusers_pypi_provenance import (
    ProvenanceAuditError,
    _allowlist,
    _inventory,
    audit,
)


class _Response:
    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self.content = json.dumps(payload or {}).encode()
        self._payload = payload or {}

    def json(self):
        return self._payload


class _Client:
    def __init__(self, *, provenance_status: int = 200, digest: str | None = None):
        self.provenance_status = provenance_status
        self.digest = digest
        self.accept_headers: list[str] = []

    def get(self, url: str, *, headers: dict[str, str] | None = None):
        if headers:
            self.accept_headers.append(headers.get("Accept", ""))
        if "/integrity/" in url:
            if self.provenance_status == 404:
                return _Response(404)
            return _Response(
                200, {"attestation_bundles": [{"attestations": [{}]}]}
            )
        return _Response(200, {"urls": [{
            "filename": "demo_pkg-1.0-py3-none-any.whl",
            "url": (
                "https://files.pythonhosted.org/packages/aa/"
                "demo_pkg-1.0-py3-none-any.whl"
            ),
            "digests": {"sha256": self.digest or "a" * 64},
            "yanked": False,
        }]})

    def close(self):
        pass


class DiffusersPypiProvenanceAuditTests(unittest.TestCase):
    def _fixture(self, root: Path):
        filename = "demo_pkg-1.0-py3-none-any.whl"
        wheel = root / filename
        wheel.write_bytes(b"wheel bytes for provenance test")
        digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        archive = root / "wheelhouse.zip"
        with ZipFile(archive, "w") as output:
            output.write(wheel, f"wheelhouse/{filename}")
        audit_doc = root / "wheelhouse-audit.json"
        audit_doc.write_text(json.dumps({
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "package_count": 1,
            "packages": [{
                "project": "demo-pkg",
                "version": "1.0",
                "filename": filename,
                "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                "sha256": digest,
                "size_bytes": wheel.stat().st_size,
            }],
        }), encoding="utf-8")
        allowlist = root / "publishers.json"
        allowlist.write_text(json.dumps({
            "schema": "myagent.pypi-publisher-allowlist.v1",
            "publishers": {"demo-pkg": "https://github.com/example/demo-pkg"},
        }), encoding="utf-8")
        return archive, audit_doc, allowlist, digest

    def test_inventory_rejects_duplicate_projects(self):
        row = {
            "project": "demo-pkg",
            "version": "1.0",
            "filename": "demo_pkg-1.0-py3-none-any.whl",
            "url": (
                "https://files.pythonhosted.org/packages/aa/"
                "demo_pkg-1.0-py3-none-any.whl"
            ),
            "sha256": "a" * 64,
            "size_bytes": 1,
        }
        with self.assertRaisesRegex(ProvenanceAuditError, "package_entry_invalid"):
            _inventory({
                "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
                "package_count": 2,
                "packages": [row, row],
            })

    def test_allowlist_requires_exact_github_repository(self):
        with self.assertRaisesRegex(
            ProvenanceAuditError, "publisher_repository_invalid"
        ):
            _allowlist({
                "schema": "myagent.pypi-publisher-allowlist.v1",
                "publishers": {
                    "demo-pkg": "https://github.com/example/demo-pkg/tree/main"
                },
            })

    def test_verifies_existing_wheel_against_attestation_and_expected_repo(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, allowlist, digest = self._fixture(root)
            output = root / "provenance.json"
            client = _Client(digest=digest)
            def verify(arguments, **_kwargs):
                self.assertTrue(Path(arguments[-1]).is_file())
                provenance = Path(
                    arguments[arguments.index("--provenance-file") + 1]
                )
                self.assertTrue(provenance.is_file())
                return SimpleNamespace(returncode=0, stdout="Verified", stderr="")
            with patch(
                "scripts.verify_diffusers_pypi_provenance.subprocess.run",
                side_effect=verify,
            ) as run:
                result = audit(archive, audit_doc, allowlist, output, client=client)
            self.assertEqual(result["cryptographically_verified_count"], 1)
            self.assertTrue(result["all_packages_cryptographically_verified"])
            self.assertFalse(result["installable"])
            self.assertEqual(
                result["wheelhouse_archive_sha256"],
                hashlib.sha256(archive.read_bytes()).hexdigest(),
            )
            self.assertEqual(
                result["wheelhouse_audit_sha256"],
                hashlib.sha256(audit_doc.read_bytes()).hexdigest(),
            )
            self.assertEqual(
                result["publisher_allowlist_sha256"],
                hashlib.sha256(allowlist.read_bytes()).hexdigest(),
            )
            package_result = result["packages"][0]
            self.assertEqual(package_result["filename"], "demo_pkg-1.0-py3-none-any.whl")
            self.assertEqual(package_result["sha256"], digest)
            self.assertEqual(package_result["size_bytes"], Path(
                archive.parent / "demo_pkg-1.0-py3-none-any.whl"
            ).stat().st_size)
            args = run.call_args.args[0]
            self.assertIn("https://github.com/example/demo-pkg", args)
            self.assertIn(
                "application/vnd.pypi.integrity.v1+json", client.accept_headers
            )

    def test_missing_provenance_does_not_invoke_verifier(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, allowlist, digest = self._fixture(root)
            with patch(
                "scripts.verify_diffusers_pypi_provenance.subprocess.run"
            ) as run:
                result = audit(
                    archive, audit_doc, allowlist, root / "out.json",
                    client=_Client(provenance_status=404, digest=digest),
                )
            self.assertEqual(result["status_counts"], {"provenance_absent": 1})
            run.assert_not_called()

    def test_publisher_is_not_inferred_from_attestation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, _allowlist_file, digest = self._fixture(root)
            empty = root / "empty.json"
            empty.write_text(json.dumps({
                "schema": "myagent.pypi-publisher-allowlist.v1",
                "publishers": {},
            }), encoding="utf-8")
            with patch(
                "scripts.verify_diffusers_pypi_provenance.subprocess.run"
            ) as run:
                result = audit(
                    archive, audit_doc, empty, root / "out.json",
                    client=_Client(digest=digest),
                )
            self.assertEqual(
                result["status_counts"],
                {"publisher_repository_not_allowlisted": 1},
            )
            run.assert_not_called()

    def test_pypi_digest_mismatch_blocks_verifier(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, allowlist, _digest = self._fixture(root)
            with patch(
                "scripts.verify_diffusers_pypi_provenance.subprocess.run"
            ) as run:
                result = audit(
                    archive, audit_doc, allowlist, root / "out.json",
                    client=_Client(digest="0" * 64),
                )
            self.assertEqual(
                result["status_counts"], {"pypi_release_file_mismatch": 1}
            )
            run.assert_not_called()

    def test_failed_cryptographic_verification_is_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, allowlist, digest = self._fixture(root)
            failed = SimpleNamespace(
                returncode=1, stdout="", stderr="identity mismatch"
            )
            with patch(
                "scripts.verify_diffusers_pypi_provenance.subprocess.run",
                return_value=failed,
            ):
                result = audit(
                    archive, audit_doc, allowlist, root / "out.json",
                    client=_Client(digest=digest),
                )
            self.assertEqual(
                result["status_counts"], {"attestation_verification_failed": 1}
            )
            self.assertFalse(result["all_packages_cryptographically_verified"])


if __name__ == "__main__":
    unittest.main()
