from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from scripts.audit_diffusers_external_attestations import (
    P0,
    ExternalAttestationAuditError,
    audit,
)

_FILENAMES = {
    "torch": "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
    "accelerate": "accelerate-1.16.0-py3-none-any.whl",
    "safetensors": "safetensors-0.8.0-cp310-abi3-macosx_11_0_arm64.whl",
}


class _Response:
    status_code = 200

    def __init__(self, payload: dict):
        self.content = json.dumps(payload).encode()
        self._payload = payload

    def json(self):
        return self._payload


class _Client:
    def __init__(self, rows: list[dict], *, mismatch: str | None = None):
        self.rows = {row["filename"]: row for row in rows}
        self.mismatch = mismatch
        self.closed = False

    def get(self, url: str, *, headers=None):
        project = url.rstrip("/").split("/")[-3]
        row = next(item for item in self.rows.values() if item["project"] == project)
        filename = row["filename"]
        digest = row["sha256"]
        if filename == self.mismatch:
            digest = "0" * 64
        return _Response({"urls": [{
            "filename": filename,
            "url": row["url"],
            "digests": {"sha256": digest},
            "yanked": False,
        }]})

    def close(self):
        self.closed = True


class DiffusersExternalAttestationAuditTests(unittest.TestCase):
    def _fixture(self, root: Path):
        packages = []
        wheel_bytes = {}
        for project, version in P0:
            filename = _FILENAMES[project]
            data = f"synthetic test wheel bytes: {project}".encode()
            wheel_bytes[filename] = data
            packages.append({
                "project": project,
                "version": version,
                "filename": filename,
                "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
                "sha256": hashlib.sha256(data).hexdigest(),
                "size_bytes": len(data),
            })
        archive_path = root / "wheelhouse.zip"
        with ZipFile(archive_path, "w") as archive:
            for filename, data in wheel_bytes.items():
                archive.writestr(f"wheelhouse/{filename}", data)

        audit_path = root / "wheelhouse-audit.json"
        archive_bytes = archive_path.read_bytes()
        audit_path.write_text(json.dumps({
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "archive": {
                "filename": archive_path.name,
                "sha256": hashlib.sha256(archive_bytes).hexdigest(),
                "size_bytes": len(archive_bytes),
            },
            "package_count": len(packages),
            "packages": packages,
        }), encoding="utf-8")
        pypi_path = root / "pypi-provenance.json"
        pypi_path.write_text(json.dumps({
            "schema": "myagent.diffusers-pypi-provenance-audit.v1",
            "packages": [{
                "project": project,
                "version": version,
                "status": "provenance_absent",
            } for project, version in P0],
        }), encoding="utf-8")
        policy_path = root / "policy.json"
        policy_path.write_text(json.dumps({
            "schema": "myagent.diffusers-external-attestation-policy.v1",
            "verifier": {"name": "gh", "version": "2.106.0"},
            "packages": {
                "torch": {
                    "version": "2.15.0",
                    "repository": "pytorch/pytorch",
                    "signer_repository": "pytorch/pytorch",
                    "signer_workflow": None,
                    "source_ref": "refs/tags/v2.15.0",
                    "predicate_type": "https://slsa.dev/provenance/v1",
                    "policy_status": "discovery_only",
                    "policy_evidence": "https://github.com/pytorch/pytorch/tree/v2.15.0/.github/workflows",
                },
                "accelerate": {
                    "version": "1.16.0",
                    "repository": "huggingface/accelerate",
                    "signer_repository": "huggingface/accelerate",
                    "signer_workflow": None,
                    "source_ref": "refs/tags/v1.16.0",
                    "predicate_type": "https://slsa.dev/provenance/v1",
                    "policy_status": "discovery_only",
                    "policy_evidence": "https://github.com/huggingface/accelerate/blob/v1.16.0/setup.py",
                },
                "safetensors": {
                    "version": "0.8.0",
                    "repository": "safetensors/safetensors",
                    "signer_repository": "safetensors/safetensors",
                    "signer_workflow": (
                        "safetensors/safetensors/"
                        ".github/workflows/python-release.yml"
                    ),
                    "source_ref": "refs/tags/v0.8.0",
                    "predicate_type": "https://slsa.dev/provenance/v1",
                    "policy_status": "approved",
                    "policy_evidence": "https://github.com/safetensors/safetensors/blob/v0.8.0/RELEASE.md",
                },
            },
        }), encoding="utf-8")
        return archive_path, audit_path, pypi_path, policy_path, packages

    def test_strict_safetensors_workflow_can_verify_but_repo_only_is_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            output = root / "external.json"
            client = _Client(rows)
            def run(args, **kwargs):
                if args[-1] == "--version":
                    return SimpleNamespace(returncode=0, stdout="gh version 2.106.0", stderr="")
                self.assertIn("--repo", args)
                self.assertIn("--predicate-type", args)
                self.assertIn("--source-ref", args)
                self.assertIn("--cert-oidc-issuer", args)
                self.assertIn("--deny-self-hosted-runners", args)
                self.assertIn("--format", args)
                self.assertTrue(Path(args[3]).is_file())
                if "--signer-workflow" in args:
                    self.assertNotIn("--signer-repo", args)
                    self.assertEqual(
                        args[args.index("--source-ref") + 1],
                        "refs/tags/v0.8.0",
                    )
                else:
                    self.assertNotIn("--signer-repo", args)
                    self.assertNotIn("--signer-workflow", args)
                return SimpleNamespace(returncode=0, stdout='{"verified":true}', stderr="")
            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value="/usr/bin/gh"),
                patch("scripts.audit_diffusers_external_attestations.subprocess.run", side_effect=run) as invoke,
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, output, client=client
                )
            by_project = {row["project"]: row for row in report["packages"]}
            self.assertEqual(by_project["safetensors"]["status"], "external_attestation_verified")
            self.assertEqual(by_project["torch"]["status"], "manual_review_required")
            self.assertEqual(by_project["accelerate"]["status"], "manual_review_required")
            self.assertEqual(report["external_attestation_verified_count"], 1)
            self.assertEqual(
                report["external_policy_sha256"],
                hashlib.sha256(policy.read_bytes()).hexdigest(),
            )
            self.assertFalse(report["publisher_identity_verified"])
            self.assertFalse(report["signed"])
            self.assertFalse(report["installable"])
            commands = [call.args[0] for call in invoke.call_args_list[1:]]
            safe_command = next(command for command in commands if "safetensors" in str(command))
            self.assertIn("--signer-workflow", safe_command)
            self.assertIn(
                "safetensors/safetensors/.github/workflows/python-release.yml",
                safe_command,
            )
            self.assertFalse(client.closed)

    def test_no_attestations_is_absence_not_failure_or_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            def run(args, **kwargs):
                if args[-1] == "--version":
                    return SimpleNamespace(returncode=0, stdout="gh version 2.106.0", stderr="")
                return SimpleNamespace(returncode=1, stdout="", stderr="no attestations found")
            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value="/usr/bin/gh"),
                patch("scripts.audit_diffusers_external_attestations.subprocess.run", side_effect=run),
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            self.assertEqual(
                report["status_counts"],
                {"external_attestation_not_found": 3},
            )
            self.assertEqual(report["external_attestation_verified_count"], 0)

    def test_github_attestation_digest_404_is_classified_as_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)

            def run(args, **kwargs):
                if args[-1] == "--version":
                    return SimpleNamespace(
                        returncode=0, stdout="gh version 2.106.0", stderr=""
                    )
                digest = next(
                    row["sha256"] for row in rows
                    if row["filename"] in str(args[3])
                )
                repository = args[args.index("--repo") + 1]
                return SimpleNamespace(
                    returncode=1,
                    stdout="",
                    stderr=(
                        "Error: HTTP 404: Not Found "
                        f"(https://api.github.com/repos/{repository}/attestations/"
                        f"sha256:{digest}?per_page=30)\\n"
                    ),
                )

            with (
                patch(
                    "scripts.audit_diffusers_external_attestations.shutil.which",
                    return_value="/usr/bin/gh",
                ),
                patch(
                    "scripts.audit_diffusers_external_attestations.subprocess.run",
                    side_effect=run,
                ),
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            self.assertEqual(
                report["status_counts"],
                {"external_attestation_not_found": 3},
            )

    def test_pypi_digest_mismatch_blocks_gh_for_that_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            target = _FILENAMES["torch"]
            calls = []
            def run(args, **kwargs):
                calls.append(args)
                if args[-1] == "--version":
                    return SimpleNamespace(returncode=0, stdout="gh version 2.106.0", stderr="")
                return SimpleNamespace(returncode=1, stdout="", stderr="no attestations found")
            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value="/usr/bin/gh"),
                patch("scripts.audit_diffusers_external_attestations.subprocess.run", side_effect=run),
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows, mismatch=target),
                )
            torch = next(row for row in report["packages"] if row["project"] == "torch")
            self.assertEqual(torch["status"], "input_digest_mismatch")
            verify_commands = [args for args in calls if "attestation" in args]
            self.assertEqual(len(verify_commands), 2)

    def test_archive_digest_mismatch_rejects_before_gh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            with archive.open("ab") as stream:
                stream.write(b"unexpected archive tail")
            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which") as which,
                patch("scripts.audit_diffusers_external_attestations.subprocess.run") as invoke,
                self.assertRaisesRegex(
                    ExternalAttestationAuditError,
                    "external_audit_archive_digest_mismatch",
                ),
            ):
                audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            which.assert_not_called()
            invoke.assert_not_called()

    def test_local_wheel_digest_mismatch_blocks_that_wheel_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            with ZipFile(archive, "r") as source:
                members = {
                    item.filename: source.read(item.filename)
                    for item in source.infolist()
                }
            torch_member = f"wheelhouse/{_FILENAMES['torch']}"
            members[torch_member] = b"tampered wheel bytes"
            with ZipFile(archive, "w") as target:
                for name, data in members.items():
                    target.writestr(name, data)
            audit_value = json.loads(audit_doc.read_text())
            archive_bytes = archive.read_bytes()
            audit_value["archive"] = {
                "filename": archive.name,
                "sha256": hashlib.sha256(archive_bytes).hexdigest(),
                "size_bytes": len(archive_bytes),
            }
            audit_doc.write_text(json.dumps(audit_value), encoding="utf-8")

            def run(args, **kwargs):
                if args[-1] == "--version":
                    return SimpleNamespace(
                        returncode=0, stdout="gh version 2.106.0", stderr=""
                    )
                return SimpleNamespace(
                    returncode=1, stdout="", stderr="no attestations found"
                )

            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value="/usr/bin/gh"),
                patch(
                    "scripts.audit_diffusers_external_attestations.subprocess.run",
                    side_effect=run,
                ) as invoke,
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            torch = next(row for row in report["packages"] if row["project"] == "torch")
            self.assertEqual(torch["status"], "input_digest_mismatch")
            verify_commands = [
                call.args[0]
                for call in invoke.call_args_list
                if "attestation" in call.args[0]
            ]
            self.assertEqual(len(verify_commands), 2)

    def test_pypi_report_must_still_say_provenance_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, _rows = self._fixture(root)
            value = json.loads(pypi.read_text())
            value["packages"][0]["status"] = "cryptographically_verified"
            pypi.write_text(json.dumps(value))
            with self.assertRaisesRegex(
                ExternalAttestationAuditError, "pypi_provenance_p0_not_absent"
            ):
                audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client([]),
                )

    def test_missing_gh_is_unavailable_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            with patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value=None):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            self.assertEqual(
                report["status_counts"],
                {"external_attestation_verifier_unavailable": 3},
            )
            self.assertFalse(report["all_p0_external_attestations_verified"])

    def test_gh_version_pin_mismatch_blocks_all_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            with (
                patch("scripts.audit_diffusers_external_attestations.shutil.which", return_value="/usr/bin/gh"),
                patch(
                    "scripts.audit_diffusers_external_attestations.subprocess.run",
                    return_value=SimpleNamespace(
                        returncode=0, stdout="gh version 2.105.0", stderr=""
                    ),
                ) as invoke,
            ):
                report = audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )
            self.assertEqual(invoke.call_count, 1)
            self.assertEqual(
                report["status_counts"],
                {"external_attestation_verifier_unavailable": 3},
            )
            self.assertEqual(
                report["verifier"]["error"], "gh_version_pin_mismatch"
            )

    def test_policy_rejects_approved_repository_without_exact_workflow(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, pypi, policy, rows = self._fixture(root)
            value = json.loads(policy.read_text())
            value["packages"]["torch"]["policy_status"] = "approved"
            policy.write_text(json.dumps(value))
            with self.assertRaisesRegex(
                ExternalAttestationAuditError,
                "external_policy_approval_requires_workflow",
            ):
                audit(
                    archive, audit_doc, pypi, policy, root / "external.json",
                    client=_Client(rows),
                )


if __name__ == "__main__":
    unittest.main()
