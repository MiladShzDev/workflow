"""Audit external GitHub artifact attestations for the Diffusers P0 wheels.

The verifier copies exact wheel bytes to a private temporary directory and invokes
GitHub CLI attestation verification. It never installs or imports wheel contents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

if __package__:
    from scripts.verify_diffusers_pypi_provenance import (
        ProvenanceAuditError,
        _inventory,
        _pypi_digest_matches,
        _read_json,
        _validate_archive,
        _wheel_digest,
    )
else:
    from verify_diffusers_pypi_provenance import (
        ProvenanceAuditError,
        _inventory,
        _pypi_digest_matches,
        _read_json,
        _validate_archive,
        _wheel_digest,
    )

P0 = (
    ("torch", "2.15.0"),
    ("accelerate", "1.16.0"),
    ("safetensors", "0.8.0"),
)
_POLICY_SCHEMA = "myagent.diffusers-external-attestation-policy.v1"
_REPORT_SCHEMA = "myagent.diffusers-external-attestation-audit.v1"
_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_WORKFLOW = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml$")
_MAX_OUTPUT = 64 * 1024


class ExternalAttestationAuditError(ValueError):
    """Invalid P0 wheelhouse or external-attestation policy."""


def _policy(value: dict) -> dict[str, dict[str, object]]:
    rows = value.get("packages")
    if value.get("schema") != _POLICY_SCHEMA or not isinstance(rows, dict):
        raise ExternalAttestationAuditError("external_policy_schema_invalid")
    if set(rows) != {project for project, _ in P0}:
        raise ExternalAttestationAuditError("external_policy_p0_inventory_invalid")

    result: dict[str, dict[str, object]] = {}
    for project, version in P0:
        row = rows.get(project)
        if not isinstance(row, dict):
            raise ExternalAttestationAuditError("external_policy_package_invalid")
        repository = row.get("repository")
        signer_repository = row.get("signer_repository")
        signer_workflow = row.get("signer_workflow")
        source_ref = row.get("source_ref")
        predicate_type = row.get("predicate_type")
        policy_status = row.get("policy_status")
        if (
            row.get("version") != version
            or not isinstance(repository, str)
            or not _REPOSITORY.fullmatch(repository)
            or not isinstance(signer_repository, str)
            or not _REPOSITORY.fullmatch(signer_repository)
            or policy_status not in {"discovery_only", "approved"}
            or not isinstance(source_ref, str)
            or not source_ref.startswith("refs/tags/")
            or len(source_ref) > 256
            or not isinstance(predicate_type, str)
            or predicate_type != "https://slsa.dev/provenance/v1"
        ):
            raise ExternalAttestationAuditError("external_policy_package_invalid")
        evidence = row.get("policy_evidence")
        if (
            not isinstance(evidence, str)
            or not evidence.startswith("https://github.com/")
            or len(evidence) > 2048
            or urlsplit(evidence).query
            or urlsplit(evidence).fragment
        ):
            raise ExternalAttestationAuditError("external_policy_evidence_invalid")
        if signer_workflow is not None and (
            not isinstance(signer_workflow, str)
            or not _WORKFLOW.fullmatch(signer_workflow)
            or not signer_workflow.startswith(signer_repository + "/")
        ):
            raise ExternalAttestationAuditError("external_policy_workflow_invalid")
        if policy_status == "approved" and signer_workflow is None:
            raise ExternalAttestationAuditError("external_policy_approval_requires_workflow")
        result[project] = {
            "version": version,
            "repository": repository,
            "signer_repository": signer_repository,
            "signer_workflow": signer_workflow,
            "source_ref": source_ref,
            "predicate_type": predicate_type,
            "policy_status": policy_status,
            "policy_evidence": evidence,
        }
    return result


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pypi_absent_rows(value: dict) -> dict[str, dict]:
    if (
        value.get("schema") != "myagent.diffusers-pypi-provenance-audit.v1"
        or not isinstance(value.get("packages"), list)
    ):
        raise ExternalAttestationAuditError("pypi_provenance_report_invalid")
    matches: dict[str, dict] = {}
    for row in value["packages"]:
        if not isinstance(row, dict):
            raise ExternalAttestationAuditError("pypi_provenance_package_invalid")
        project = row.get("project")
        if project in {name for name, _ in P0}:
            if project in matches:
                raise ExternalAttestationAuditError("pypi_provenance_duplicate_p0")
            matches[project] = row
    if set(matches) != {name for name, _ in P0}:
        raise ExternalAttestationAuditError("pypi_provenance_p0_incomplete")
    return matches


def _bounded_output(value: str) -> str:
    value = value.replace("\x00", "")
    return value[-_MAX_OUTPUT:]


def _classify_failure(stdout: str, stderr: str) -> str:
    diagnostic = (stdout + "\n" + stderr).casefold()
    # GitHub's attestation endpoint returns 404 when no bundle is published
    # for the requested subject digest. Scope this classification to that
    # endpoint; unrelated HTTP 404s remain verifier/API failures.
    if (
        "http 404: not found" in diagnostic
        and "/attestations/sha256:" in diagnostic
    ):
        return "external_attestation_not_found"
    if any(token in diagnostic for token in (
        "no attestations found",
        "no attestations were found",
        "no matching attestations",
        "could not find any attestations",
    )):
        return "external_attestation_not_found"
    if any(token in diagnostic for token in (
        "identity mismatch",
        "repository mismatch",
        "workflow mismatch",
        "source ref mismatch",
        "digest mismatch",
        "verification failed",
        "failed to verify",
        "invalid signature",
    )):
        return "external_attestation_identity_mismatch"
    return "external_attestation_verifier_unavailable"


def _verify_wheel(
    archive: ZipFile,
    package: dict[str, object],
    policy: dict[str, object],
    *,
    gh: str | None,
    timeout_seconds: int,
) -> dict[str, object]:
    project = str(package["project"])
    result: dict[str, object] = {
        "project": project,
        "version": package["version"],
        "filename": package["filename"],
        "size_bytes": package["size_bytes"],
        "sha256": package["sha256"],
        "repository": policy["repository"],
        "signer_repository": policy["signer_repository"],
        "signer_workflow": policy["signer_workflow"],
        "source_ref": policy["source_ref"],
        "predicate_type": policy["predicate_type"],
        "policy_status": policy["policy_status"],
        "policy_evidence": policy["policy_evidence"],
    }
    actual_digest = _wheel_digest(
        archive, str(package["filename"]), int(package["size_bytes"])
    )
    if actual_digest != package["sha256"]:
        result["status"] = "input_digest_mismatch"
        return result
    if gh is None:
        result["status"] = "external_attestation_verifier_unavailable"
        return result

    with tempfile.TemporaryDirectory(prefix="myagent-external-attestation-") as tmp:
        wheel_path = Path(tmp) / str(package["filename"])
        with (
            archive.open(f"wheelhouse/{package['filename']}", "r") as source,
            wheel_path.open("xb") as target,
        ):
            shutil.copyfileobj(source, target, length=1024 * 1024)
        command = [
            gh, "attestation", "verify", str(wheel_path),
            "--repo", str(policy["repository"]),
            "--predicate-type", str(policy["predicate_type"]),
            "--source-ref", str(policy["source_ref"]),
            "--cert-oidc-issuer", "https://token.actions.githubusercontent.com",
            "--deny-self-hosted-runners",
            "--format", "json",
        ]
        workflow = policy["signer_workflow"]
        if policy["policy_status"] == "approved" and workflow:
            # gh treats --signer-repo and --signer-workflow as mutually
            # exclusive selectors. The workflow selector already carries
            # owner/repository/path identity.
            command.extend(["--signer-workflow", str(workflow)])
        try:
            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            result["status"] = "external_attestation_verifier_unavailable"
            result["diagnostic"] = "gh_attestation_verify_timeout"
            return result
        except OSError as exc:
            result["status"] = "external_attestation_verifier_unavailable"
            result["diagnostic"] = type(exc).__name__
            return result

    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    result["verifier_exit_code"] = completed.returncode
    result["verification_output_sha256"] = hashlib.sha256(
        (stdout + "\n" + stderr).encode("utf-8", errors="replace")
    ).hexdigest()
    result["diagnostic"] = _bounded_output(stdout + "\n" + stderr)
    if completed.returncode != 0:
        result["status"] = _classify_failure(stdout, stderr)
    elif workflow:
        result["status"] = "external_attestation_verified"
    else:
        # A repository-only match is discovery evidence, not the approved
        # workflow-level identity required for a cryptographic PASS.
        result["status"] = "manual_review_required"
    return result


def audit(
    archive_path: Path,
    wheelhouse_audit_path: Path,
    pypi_report_path: Path,
    policy_path: Path,
    output_path: Path,
    *,
    gh_executable: str = "gh",
    timeout_seconds: int = 180,
    client=None,
) -> dict[str, object]:
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 600:
        raise ExternalAttestationAuditError("external_audit_timeout_invalid")
    for path in (archive_path, wheelhouse_audit_path, pypi_report_path, policy_path):
        if path.is_symlink() or not path.is_file():
            raise ExternalAttestationAuditError("external_audit_input_file_invalid")
    if output_path.exists() or output_path.is_symlink() or output_path.parent.is_symlink():
        raise ExternalAttestationAuditError("external_audit_output_path_unsafe")

    if archive_path.stat().st_size > 6 * 1024**3:
        raise ExternalAttestationAuditError("external_audit_archive_size_limit")
    wheelhouse_doc = _read_json(wheelhouse_audit_path)
    packages = _inventory(wheelhouse_doc)
    expected_archive = wheelhouse_doc.get("archive")
    if (
        not isinstance(expected_archive, dict)
        or expected_archive.get("filename") != archive_path.name
        or expected_archive.get("sha256") != _sha256_file(archive_path)
        or expected_archive.get("size_bytes") != archive_path.stat().st_size
    ):
        raise ExternalAttestationAuditError("external_audit_archive_digest_mismatch")
    by_project = {str(row["project"]): row for row in packages}
    if len(by_project) != len(packages):
        raise ExternalAttestationAuditError("external_audit_duplicate_inventory")
    p0_rows = _pypi_absent_rows(_read_json(pypi_report_path))
    policy_doc = _read_json(policy_path)
    policy = _policy(policy_doc)
    verifier_policy = policy_doc.get("verifier")
    if (
        not isinstance(verifier_policy, dict)
        or verifier_policy.get("name") != "gh"
        or not isinstance(verifier_policy.get("version"), str)
        or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", verifier_policy["version"])
    ):
        raise ExternalAttestationAuditError("external_policy_verifier_pin_invalid")
    expected_gh_version = verifier_policy["version"]
    for project, version in P0:
        package = by_project.get(project)
        if package is None or package["version"] != version:
            raise ExternalAttestationAuditError("external_audit_p0_wheel_missing_or_wrong_version")
        if p0_rows[project].get("version") != version or p0_rows[project].get("status") != "provenance_absent":
            raise ExternalAttestationAuditError("pypi_provenance_p0_not_absent")

    try:
        archive_context = ZipFile(archive_path, "r")
    except (BadZipFile, OSError) as exc:
        raise ExternalAttestationAuditError("external_audit_archive_invalid") from exc

    own_client = client is None
    if client is None:
        import httpx
        client = httpx.Client(
            timeout=httpx.Timeout(30.0, connect=10.0),
            follow_redirects=False,
            headers={"Accept": "application/json", "User-Agent": "MYAGENT-External-Attestation-Audit/1"},
        )
    gh = shutil.which(gh_executable)
    gh_version = None
    gh_version_error = None
    if gh:
        try:
            version_result = subprocess.run(
                [gh, "--version"], check=False, capture_output=True,
                text=True, timeout=15, shell=False,
            )
            if version_result.returncode == 0:
                gh_version = _bounded_output(version_result.stdout)
                match = re.search(r"\bgh version ([0-9]+\.[0-9]+\.[0-9]+)\b", gh_version)
                if match is None or match.group(1) != expected_gh_version:
                    gh_version_error = "gh_version_pin_mismatch"
                    gh = None
            else:
                gh_version_error = "gh_version_command_failed"
                gh = None
        except (OSError, subprocess.SubprocessError):
            gh_version_error = "gh_version_command_unavailable"
            gh = None
    else:
        gh_version_error = "gh_executable_not_found"

    try:
        with archive_context as archive:
            _validate_archive(archive, packages)
            results = []
            for project, _version in P0:
                package = by_project[project]
                try:
                    pypi_matches = _pypi_digest_matches(client, package)
                except ProvenanceAuditError as exc:
                    results.append({
                        "project": project,
                        "version": package["version"],
                        "filename": package["filename"],
                        "sha256": package["sha256"],
                        "status": "pypi_release_metadata_unavailable",
                        "diagnostic": str(exc),
                    })
                    continue
                if not pypi_matches:
                    results.append({
                        "project": project,
                        "version": package["version"],
                        "filename": package["filename"],
                        "sha256": package["sha256"],
                        "status": "input_digest_mismatch",
                        "diagnostic": "pypi_release_file_identity_mismatch",
                    })
                    continue
                try:
                    results.append(_verify_wheel(
                        archive, package, policy[project],
                        gh=gh, timeout_seconds=timeout_seconds,
                    ))
                except ProvenanceAuditError as exc:
                    results.append({
                        "project": project,
                        "version": package["version"],
                        "filename": package["filename"],
                        "sha256": package["sha256"],
                        "status": "input_digest_mismatch",
                        "diagnostic": str(exc),
                    })
    except (BadZipFile, OSError, KeyError) as exc:
        raise ExternalAttestationAuditError("external_audit_archive_invalid") from exc
    finally:
        if own_client:
            client.close()

    counts = dict(sorted(Counter(str(row["status"]) for row in results).items()))
    verified = counts.get("external_attestation_verified", 0)
    report = {
        "schema": _REPORT_SCHEMA,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "target": {
            "os": "darwin",
            "architecture": "arm64",
            "python": "CPython 3.14",
            "platform": "macos-arm64",
        },
        "wheelhouse_archive_sha256": _sha256_file(archive_path),
        "wheelhouse_audit_sha256": _sha256_file(wheelhouse_audit_path),
        "pypi_provenance_report_sha256": _sha256_file(pypi_report_path),
        "external_policy_sha256": _sha256_file(policy_path),
        "verifier": {"name": "GitHub CLI gh attestation verify", "expected_version": expected_gh_version, "version_output": gh_version, "error": gh_version_error},
        "package_count": len(results),
        "external_attestation_verified_count": verified,
        "all_p0_external_attestations_verified": verified == len(P0),
        "status_counts": counts,
        "publisher_identity_verified": False,
        "signed": False,
        "installable": False,
        "packages": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--pypi-provenance-report", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--gh", default="gh")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    args = parser.parse_args(argv)
    try:
        report = audit(
            args.archive, args.wheelhouse_audit, args.pypi_provenance_report,
            args.policy, args.output, gh_executable=args.gh,
            timeout_seconds=args.timeout_seconds,
        )
    except (ExternalAttestationAuditError, ProvenanceAuditError, OSError, ValueError, TypeError) as exc:
        print(f"External attestation audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "external_attestation_audit_completed",
        "package_count": report["package_count"],
        "external_attestation_verified_count": report["external_attestation_verified_count"],
        "status_counts": report["status_counts"],
        "publisher_identity_verified": report["publisher_identity_verified"],
        "signed": report["signed"],
        "installable": report["installable"],
    }, sort_keys=True))
    return 0 if report["all_p0_external_attestations_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
