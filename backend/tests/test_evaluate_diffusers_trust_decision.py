from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.evaluate_diffusers_trust_decision import TrustDecisionError, evaluate


class DiffusersTrustDecisionTests(unittest.TestCase):
    def _fixture(self, root: Path):
        names = {
            "torch": ("2.15.0", "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl"),
            "accelerate": ("1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
            "safetensors": ("0.8.0", "safetensors-0.8.0-cp310-abi3-macosx_11_0_arm64.whl"),
            "testpkg": ("1.0", "testpkg-1.0-py3-none-any.whl"),
        }
        packages = []
        archive_path = root / "wheelhouse.zip"
        with ZipFile(archive_path, "w") as archive:
            for project, (version, filename) in names.items():
                content = f"wheel:{project}".encode()
                archive.writestr(f"wheelhouse/{filename}", content)
                packages.append({
                    "project": project, "version": version, "filename": filename,
                    "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "size_bytes": len(content),
                })
        archive_bytes = archive_path.read_bytes()
        archive_digest = hashlib.sha256(archive_bytes).hexdigest()
        audit_path = root / "wheelhouse-audit.json"
        audit_path.write_text(json.dumps({
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "target": {"os": "darwin", "architecture": "arm64", "python": "CPython 3.14"},
            "package_count": len(packages), "packages": packages,
            "archive": {"filename": archive_path.name, "sha256": archive_digest,
                        "size_bytes": len(archive_bytes)},
        }), encoding="utf-8")
        audit_digest = hashlib.sha256(audit_path.read_bytes()).hexdigest()

        allowlist_path = root / "publishers.json"
        allowlist_path.write_text(json.dumps({
            "schema": "myagent.pypi-publisher-allowlist.v1",
            "publishers": {"testpkg": "https://github.com/example/testpkg"},
        }), encoding="utf-8")
        allowlist_digest = hashlib.sha256(allowlist_path.read_bytes()).hexdigest()
        pypi_rows = [
            {
                **row,
                "status": (
                    "provenance_absent"
                    if row["project"] in {"torch", "accelerate", "safetensors"}
                    else "cryptographically_verified"
                ),
                **(
                    {"expected_repository": "https://github.com/example/testpkg"}
                    if row["project"] == "testpkg" else {}
                ),
            }
            for row in packages
        ]
        pypi_path = root / "pypi.json"
        pypi_path.write_text(json.dumps({
            "schema": "myagent.diffusers-pypi-provenance-audit.v1",
            "package_count": len(packages), "wheelhouse_archive_sha256": archive_digest,
            "wheelhouse_audit_sha256": audit_digest,
            "publisher_allowlist_sha256": allowlist_digest, "packages": pypi_rows,
        }), encoding="utf-8")
        pypi_digest = hashlib.sha256(pypi_path.read_bytes()).hexdigest()

        policy_rows = {
            "torch": {"version": "2.15.0", "repository": "pytorch/pytorch",
                      "signer_repository": "pytorch/pytorch", "signer_workflow": None,
                      "source_ref": "refs/tags/v2.15.0",
                      "predicate_type": "https://slsa.dev/provenance/v1",
                      "policy_status": "discovery_only", "policy_evidence": "https://github.com/pytorch/pytorch/tree/v2.15.0/.github/workflows"},
            "accelerate": {"version": "1.16.0", "repository": "huggingface/accelerate",
                           "signer_repository": "huggingface/accelerate", "signer_workflow": None,
                           "source_ref": "refs/tags/v1.16.0",
                           "predicate_type": "https://slsa.dev/provenance/v1",
                           "policy_status": "discovery_only", "policy_evidence": "https://github.com/huggingface/accelerate/blob/v1.16.0/setup.py"},
            "safetensors": {"version": "0.8.0", "repository": "safetensors/safetensors",
                            "signer_repository": "safetensors/safetensors",
                            "signer_workflow": "safetensors/safetensors/.github/workflows/python-release.yml",
                            "source_ref": "refs/tags/v0.8.0",
                            "predicate_type": "https://slsa.dev/provenance/v1",
                            "policy_status": "approved", "policy_evidence": "https://github.com/safetensors/safetensors/blob/v0.8.0/RELEASE.md"},
        }
        policy_path = root / "policy.json"
        policy_path.write_text(json.dumps({
            "schema": "myagent.diffusers-external-attestation-policy.v1",
            "packages": policy_rows,
        }), encoding="utf-8")
        policy_digest = hashlib.sha256(policy_path.read_bytes()).hexdigest()
        external_rows = []
        for project in ("torch", "accelerate", "safetensors"):
            package = next(row for row in packages if row["project"] == project)
            external_rows.append({
                **package, **policy_rows[project],
                "verifier_exit_code": 0 if project == "safetensors" else 1,
                "verification_output_sha256": "a" * 64,
                "status": (
                    "external_attestation_verified" if project == "safetensors"
                    else "external_attestation_not_found"
                ),
            })
        external_path = root / "external.json"
        external_path.write_text(json.dumps({
            "schema": "myagent.diffusers-external-attestation-audit.v1",
            "package_count": 3, "wheelhouse_archive_sha256": archive_digest,
            "wheelhouse_audit_sha256": audit_digest,
            "pypi_provenance_report_sha256": pypi_digest,
            "external_policy_sha256": policy_digest, "packages": external_rows,
        }), encoding="utf-8")
        return archive_path, audit_path, pypi_path, external_path, policy_path, allowlist_path

    def test_digest_bound_decisions_keep_evidence_channels_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            report = evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")
            decisions = {row["project"]: row["decision"] for row in report["packages"]}
            self.assertEqual(decisions["testpkg"], "pypi_provenance_verified")
            self.assertEqual(decisions["safetensors"], "external_attestation_verified")
            self.assertEqual(decisions["torch"], "provenance_absent")
            self.assertEqual(decisions["accelerate"], "provenance_absent")
            self.assertEqual(report["positive_provenance_count"], 2)
            self.assertFalse(report["publisher_identity_verified"])
            self.assertFalse(report["signed"])
            self.assertFalse(report["installable"])
            self.assertFalse(report["runtime_activation_eligible"])
            self.assertEqual(
                report["publisher_allowlist_sha256"],
                hashlib.sha256(allowlist.read_bytes()).hexdigest(),
            )

    def test_rejects_legacy_unbound_pypi_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            value = json.loads(pypi.read_text())
            value.pop("wheelhouse_archive_sha256")
            pypi.write_text(json.dumps(value), encoding="utf-8")
            external_value = json.loads(external.read_text())
            external_value["pypi_provenance_report_sha256"] = hashlib.sha256(
                pypi.read_bytes()
            ).hexdigest()
            external.write_text(json.dumps(external_value), encoding="utf-8")
            with self.assertRaisesRegex(TrustDecisionError, "pypi_report_unbound"):
                evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")

    def test_rejects_external_report_from_different_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            value = json.loads(external.read_text())
            value["external_policy_sha256"] = "0" * 64
            external.write_text(json.dumps(value), encoding="utf-8")
            with self.assertRaisesRegex(TrustDecisionError, "external_report_unbound"):
                evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")

    def test_rejects_pypi_report_publisher_identity_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            value = json.loads(pypi.read_text())
            row = next(item for item in value["packages"] if item["project"] == "testpkg")
            row["expected_repository"] = "https://github.com/unreviewed/fork"
            pypi.write_text(json.dumps(value), encoding="utf-8")
            external_value = json.loads(external.read_text())
            external_value["pypi_provenance_report_sha256"] = hashlib.sha256(
                pypi.read_bytes()
            ).hexdigest()
            external.write_text(json.dumps(external_value), encoding="utf-8")
            with self.assertRaisesRegex(
                TrustDecisionError, "pypi_report_publisher_binding_mismatch"
            ):
                evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")

    def test_discovery_only_external_attestation_never_promotes_to_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            value = json.loads(external.read_text())
            torch = next(item for item in value["packages"] if item["project"] == "torch")
            torch["status"] = "external_attestation_verified"
            torch["verifier_exit_code"] = 0
            external.write_text(json.dumps(value), encoding="utf-8")
            report = evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")
            decisions = {row["project"]: row["decision"] for row in report["packages"]}
            self.assertEqual(decisions["torch"], "manual_review_required")

    def test_rehashes_exact_wheel_bytes_before_decision(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit, pypi, external, policy, allowlist = self._fixture(root)
            replacement = root / "replacement.zip"
            with ZipFile(archive, "r") as source, ZipFile(replacement, "w") as output:
                for info in source.infolist():
                    data = source.read(info.filename)
                    if info.filename.endswith("torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl"):
                        data = b"X" * len(data)
                    output.writestr(info.filename, data)
            replacement.replace(archive)
            audit_doc = json.loads(audit.read_text())
            audit_doc["archive"]["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
            audit_doc["archive"]["size_bytes"] = archive.stat().st_size
            audit.write_text(json.dumps(audit_doc), encoding="utf-8")
            with self.assertRaisesRegex(TrustDecisionError, "wheel_digest_mismatch"):
                evaluate(archive, audit, pypi, external, policy, allowlist, root / "decision.json")


if __name__ == "__main__":
    unittest.main()
