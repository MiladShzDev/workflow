from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.evaluate_diffusers_security_review import SecurityReviewError, review


def _wheel(
    filename: str, project: str, version: str, *,
    pth: bool = False, bad_record: bool = False, missing_wheel: bool = False,
    nested_dist_info: bool = False,
) -> bytes:
    dist_info = f"{project}-{version}.dist-info"
    files = {
        f"{dist_info}/METADATA": (
            f"Metadata-Version: 2.1\nName: {project}\nVersion: {version}\n\n"
        ).encode(),
        f"{dist_info}/WHEEL": (
            b"Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\n"
            b"Tag: py3-none-any\n\n"
        ),
        f"{project}/__init__.py": b"VALUE = 1\n",
    }
    if pth:
        files["review_hook.pth"] = b"import os; os.environ['X'] = '1'\n"
    if nested_dist_info:
        nested = "testpkg/_vendor/vendored-1.0.dist-info"
        files[f"{nested}/METADATA"] = b"Metadata-Version: 2.1\nName: vendored\nVersion: 1.0\n\n"
        files[f"{nested}/WHEEL"] = b"Wheel-Version: 1.0\nGenerator: vendor\nRoot-Is-Purelib: true\nTag: py3-none-any\n\n"
        files[f"{nested}/RECORD"] = b"vendored RECORD placeholder\n"
    if missing_wheel:
        files.pop(f"{dist_info}/WHEEL")
    rows = []
    for name, data in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        if bad_record and name.endswith("__init__.py"):
            digest = "A" * len(digest)
        rows.append((name, f"sha256={digest}", str(len(data))))
    rows.append((f"{dist_info}/RECORD", "", ""))
    record = io.StringIO()
    csv.writer(record, lineterminator="\n").writerows(rows)
    files[f"{dist_info}/RECORD"] = record.getvalue().encode()
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return output.getvalue()


class DiffusersSecurityReviewTests(unittest.TestCase):
    def _fixture(
        self, root: Path, *, pth: bool = False, bad_record: bool = False,
        missing_wheel: bool = False, nested_dist_info: bool = False,
    ):
        specs = [
            ("torch", "2.15.0", "torch-2.15.0-py3-none-any.whl"),
            ("testpkg", "1.0", "testpkg-1.0-py3-none-any.whl"),
        ]
        package_rows = []
        archive_path = root / "wheelhouse.zip"
        with ZipFile(archive_path, "w") as outer:
            for project, version, filename in specs:
                content = _wheel(
                    filename, project, version,
                    pth=pth and project == "testpkg",
                    bad_record=bad_record and project == "testpkg",
                    missing_wheel=missing_wheel and project == "testpkg",
                    nested_dist_info=nested_dist_info and project == "testpkg",
                )
                outer.writestr(f"wheelhouse/{filename}", content)
                package_rows.append({
                    "project": project,
                    "version": version,
                    "filename": filename,
                    "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "size_bytes": len(content),
                })
        archive_digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        audit_path = root / "audit.json"
        audit_path.write_text(json.dumps({
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "target": {"os": "darwin", "architecture": "arm64", "python": "CPython 3.14"},
            "package_count": len(package_rows),
            "packages": package_rows,
            "archive": {
                "filename": archive_path.name,
                "sha256": archive_digest,
                "size_bytes": archive_path.stat().st_size,
            },
        }), encoding="utf-8")
        trust_path = root / "trust.json"
        trust_path.write_text(json.dumps({
            "schema": "myagent.diffusers-trust-decision.v1",
            "package_count": len(package_rows),
            "wheelhouse_archive_sha256": archive_digest,
            "wheelhouse_audit_sha256": hashlib.sha256(audit_path.read_bytes()).hexdigest(),
            "packages": [
                {
                    "project": row["project"], "version": row["version"],
                    "filename": row["filename"], "size_bytes": row["size_bytes"],
                    "sha256": row["sha256"],
                    "decision": "provenance_absent" if row["project"] == "torch"
                    else "pypi_provenance_verified",
                    "evidence_channel": "pypi_pep740",
                }
                for row in package_rows
            ],
        }), encoding="utf-8")
        policy_path = root / "policy.json"
        policy_path.write_text(json.dumps({
            "schema": "myagent.diffusers-security-review-policy.v1",
            "human_review_required": True,
            "automatic_approval": False,
            "classification": {
                "core_runtime": ["torch"],
                "installer_tooling": ["setuptools"],
            },
            "inspection_limits": {
                "max_members": 100000,
                "max_member_bytes": 2147483648,
                "max_uncompressed_bytes": 8589934592,
                "max_compression_ratio": 1000,
            },
            "required_checks": {"P0": ["core"], "P1": ["native"], "P2": ["source"]},
        }), encoding="utf-8")
        return archive_path, audit_path, trust_path, policy_path

    def test_scans_exact_wheel_bytes_and_keeps_all_approvals_false(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root)
            report = review(archive, audit, trust, policy, root / "review.json")
            rows = {row["project"]: row for row in report["packages"]}
            self.assertEqual(rows["torch"]["review_priority"], "P0")
            self.assertEqual(rows["testpkg"]["review_priority"], "P2")
            self.assertTrue(all(row["wheel_record_verified"] for row in rows.values()))
            self.assertEqual(report["manual_review_pending_count"], 2)
            self.assertFalse(report["security_approved"])
            self.assertFalse(report["installable"])
            self.assertFalse(report["runtime_activation_eligible"])
            self.assertFalse(report["wheel_contents_executed"])

    def test_pth_startup_code_is_flagged_and_elevated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root, pth=True)
            report = review(archive, audit, trust, policy, root / "review.json")
            row = next(item for item in report["packages"] if item["project"] == "testpkg")
            self.assertIn("pth_startup_code_present", row["findings"])
            self.assertEqual(row["review_priority"], "P1")
            self.assertEqual(row["human_review_status"], "pending")

    def test_accepts_nested_vendored_dist_info_members(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root, nested_dist_info=True)
            report = review(archive, audit, trust, policy, root / "review.json")
            row = next(item for item in report["packages"] if item["project"] == "testpkg")
            self.assertTrue(row["wheel_record_verified"])
            self.assertEqual(row["static_scan_status"], "wheel_structure_verified")

    def test_reports_dist_info_members_when_required_file_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root, missing_wheel=True)
            with self.assertRaisesRegex(
                SecurityReviewError,
                r"wheel_dist_info_files_invalid:testpkg-1.0-py3-none-any.whl:metadata=1,wheel=0,record=1",
            ):
                review(archive, audit, trust, policy, root / "review.json")

    def test_rejects_wheel_record_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root, bad_record=True)
            with self.assertRaisesRegex(SecurityReviewError, "wheel_record_digest_mismatch"):
                review(archive, audit, trust, policy, root / "review.json")

    def test_rejects_unbound_trust_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root)
            value = json.loads(trust.read_text())
            value["wheelhouse_archive_sha256"] = "0" * 64
            trust.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(SecurityReviewError, "trust_report_unbound"):
                review(archive, audit, trust, policy, root / "review.json")

    def test_rejects_wheelhouse_digest_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, trust, policy = self._fixture(root)
            archive.write_bytes(archive.read_bytes() + b"tamper")
            with self.assertRaisesRegex(SecurityReviewError, "archive_identity_mismatch"):
                review(archive, audit, trust, policy, root / "review.json")


if __name__ == "__main__":
    unittest.main()
