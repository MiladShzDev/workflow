"""Build a digest-bound, per-wheel Diffusers supply-chain trust decision report.

Review-only: never installs, imports, executes, signs, or activates wheel contents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

_MAX_JSON_BYTES = 32 * 1024 * 1024
_MAX_PACKAGES = 128
_MAX_WHEEL_BYTES = 2 * 1024**3
_MAX_ARCHIVE_BYTES = 6 * 1024**3
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PROJECT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
_P0 = {
    "torch": ("2.15.0", "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl"),
    "accelerate": ("1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
    "safetensors": ("0.8.0", "safetensors-0.8.0-cp310-abi3-macosx_11_0_arm64.whl"),
}
_WHEELHOUSE_SCHEMA = "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1"
_PYPI_SCHEMA = "myagent.diffusers-pypi-provenance-audit.v1"
_EXTERNAL_SCHEMA = "myagent.diffusers-external-attestation-audit.v1"
_POLICY_SCHEMA = "myagent.diffusers-external-attestation-policy.v1"
_REPORT_SCHEMA = "myagent.diffusers-trust-decision.v1"


class TrustDecisionError(ValueError):
    """Invalid or unbound evidence input."""


def _read_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > _MAX_JSON_BYTES:
        raise TrustDecisionError("trust_input_file_invalid")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise TrustDecisionError("trust_input_json_invalid") from exc
    if not isinstance(value, dict):
        raise TrustDecisionError("trust_input_json_invalid")
    return value


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inventory(audit: dict) -> list[dict]:
    rows = audit.get("packages")
    if (
        audit.get("schema") != _WHEELHOUSE_SCHEMA
        or not isinstance(rows, list)
        or not 1 <= len(rows) <= _MAX_PACKAGES
        or audit.get("package_count") != len(rows)
    ):
        raise TrustDecisionError("trust_wheelhouse_inventory_invalid")
    packages: dict[str, dict] = {}
    total = 0
    for row in rows:
        if not isinstance(row, dict):
            raise TrustDecisionError("trust_wheelhouse_package_invalid")
        project, version = row.get("project"), row.get("version")
        filename, digest, size, url = (
            row.get("filename"), row.get("sha256"), row.get("size_bytes"), row.get("url")
        )
        if (
            not isinstance(project, str) or not _PROJECT.fullmatch(project)
            or project != project.lower() or project in packages
            or not isinstance(version, str) or not version or len(version) > 128
            or not isinstance(filename, str) or not filename or len(filename) > 255
            or "/" in filename or "\\" in filename
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or isinstance(size, bool) or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(url, str) or len(url) > 2048
        ):
            raise TrustDecisionError("trust_wheelhouse_package_invalid")
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https" or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.query or parsed.fragment
            or parsed.path.rsplit("/", 1)[-1] != filename
        ):
            raise TrustDecisionError("trust_wheelhouse_package_url_invalid")
        total += size
        if total > _MAX_ARCHIVE_BYTES:
            raise TrustDecisionError("trust_wheelhouse_size_limit")
        packages[project] = dict(row)
    return [packages[key] for key in sorted(packages)]


def _validate_archive(archive_path: Path, audit: dict, packages: list[dict]) -> str:
    if archive_path.is_symlink() or not archive_path.is_file():
        raise TrustDecisionError("trust_archive_file_invalid")
    size = archive_path.stat().st_size
    if size > _MAX_ARCHIVE_BYTES:
        raise TrustDecisionError("trust_archive_size_limit")
    archive_meta = audit.get("archive")
    if (
        not isinstance(archive_meta, dict)
        or archive_meta.get("filename") != archive_path.name
        or archive_meta.get("size_bytes") != size
    ):
        raise TrustDecisionError("trust_archive_identity_mismatch")
    archive_digest = _sha256_file(archive_path)
    if archive_meta.get("sha256") != archive_digest:
        raise TrustDecisionError("trust_archive_digest_mismatch")
    expected = {f"wheelhouse/{row['filename']}": row for row in packages}
    try:
        with ZipFile(archive_path, "r") as archive:
            actual: dict[str, object] = {}
            for info in archive.infolist():
                name = info.filename
                if name == "wheelhouse/" and info.is_dir():
                    continue
                if (
                    name not in expected or info.is_dir()
                    or stat.S_ISLNK(info.external_attr >> 16) or name in actual
                ):
                    raise TrustDecisionError("trust_archive_inventory_mismatch")
                actual[name] = info
            if set(actual) != set(expected):
                raise TrustDecisionError("trust_archive_inventory_mismatch")
            for name, row in expected.items():
                info = actual[name]
                if info.file_size != row["size_bytes"] or info.file_size > _MAX_WHEEL_BYTES:
                    raise TrustDecisionError("trust_wheel_size_mismatch")
                digest = hashlib.sha256()
                count = 0
                with archive.open(info, "r") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        count += len(chunk)
                        if count > row["size_bytes"]:
                            raise TrustDecisionError("trust_wheel_size_mismatch")
                        digest.update(chunk)
                if count != row["size_bytes"] or digest.hexdigest() != row["sha256"]:
                    raise TrustDecisionError("trust_wheel_digest_mismatch")
    except (BadZipFile, OSError, KeyError) as exc:
        raise TrustDecisionError("trust_archive_invalid") from exc
    return archive_digest


def _bound_pypi_report(
    report: dict, packages: list[dict], archive_digest: str, audit_digest: str,
    allowlist_digest: str, publishers: dict[str, str],
) -> dict[str, dict]:
    rows = report.get("packages")
    if (
        report.get("schema") != _PYPI_SCHEMA
        or report.get("package_count") != len(packages)
        or not isinstance(rows, list) or len(rows) != len(packages)
        or report.get("wheelhouse_archive_sha256") != archive_digest
        or report.get("wheelhouse_audit_sha256") != audit_digest
        or report.get("publisher_allowlist_sha256") != allowlist_digest
    ):
        raise TrustDecisionError("trust_pypi_report_unbound_or_incomplete")
    expected = {row["project"]: row for row in packages}
    matched: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise TrustDecisionError("trust_pypi_report_package_invalid")
        project = row.get("project")
        package = expected.get(project)
        if package is None or project in matched:
            raise TrustDecisionError("trust_pypi_report_inventory_mismatch")
        for field in ("version", "filename", "size_bytes", "sha256", "url"):
            if row.get(field) != package[field]:
                raise TrustDecisionError("trust_pypi_report_package_identity_mismatch")
        status = row.get("status")
        if not isinstance(status, str) or not status or len(status) > 96:
            raise TrustDecisionError("trust_pypi_report_status_invalid")
        if status == "cryptographically_verified" and (
            row.get("expected_repository") != publishers.get(project)
            or project not in publishers
        ):
            raise TrustDecisionError("trust_pypi_report_publisher_binding_mismatch")
        matched[project] = row
    if set(matched) != set(expected):
        raise TrustDecisionError("trust_pypi_report_inventory_mismatch")
    return matched


def _bound_publishers(value: dict) -> dict[str, str]:
    publishers = value.get("publishers")
    if (
        value.get("schema") != "myagent.pypi-publisher-allowlist.v1"
        or not isinstance(publishers, dict)
    ):
        raise TrustDecisionError("trust_pypi_publisher_allowlist_invalid")
    result: dict[str, str] = {}
    for project, repository in publishers.items():
        if (
            not isinstance(project, str) or not _PROJECT.fullmatch(project)
            or project != project.lower()
            or not isinstance(repository, str) or len(repository) > 512
        ):
            raise TrustDecisionError("trust_pypi_publisher_allowlist_invalid")
        parsed = urlsplit(repository)
        if (
            parsed.scheme != "https" or parsed.hostname != "github.com"
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.query or parsed.fragment
            or len([part for part in parsed.path.split("/") if part]) != 2
        ):
            raise TrustDecisionError("trust_pypi_publisher_repository_invalid")
        result[project] = repository.rstrip("/")
    return result


def _bound_policy(policy: dict) -> dict[str, dict]:
    rows = policy.get("packages")
    if (
        policy.get("schema") != _POLICY_SCHEMA
        or not isinstance(rows, dict) or set(rows) != set(_P0)
    ):
        raise TrustDecisionError("trust_external_policy_invalid")
    for project, (version, _filename) in _P0.items():
        row = rows.get(project)
        if (
            not isinstance(row, dict) or row.get("version") != version
            or row.get("policy_status") not in {"approved", "discovery_only"}
            or row.get("predicate_type") != "https://slsa.dev/provenance/v1"
        ):
            raise TrustDecisionError("trust_external_policy_invalid")
        repository = row.get("repository")
        signer_repository = row.get("signer_repository")
        source_ref = row.get("source_ref")
        evidence = row.get("policy_evidence")
        if (
            not isinstance(repository, str) or not isinstance(signer_repository, str)
            or repository != signer_repository
            or not isinstance(source_ref, str) or not source_ref.startswith("refs/tags/")
            or not isinstance(evidence, str) or len(evidence) > 2048
        ):
            raise TrustDecisionError("trust_external_policy_invalid")
        evidence_url = urlsplit(evidence)
        if (
            evidence_url.scheme != "https" or evidence_url.hostname != "github.com"
            or evidence_url.username is not None or evidence_url.password is not None
            or evidence_url.port not in (None, 443)
            or evidence_url.query or evidence_url.fragment
        ):
            raise TrustDecisionError("trust_external_policy_invalid")
        workflow = row.get("signer_workflow")
        if row.get("policy_status") == "approved" and (
            not isinstance(workflow, str)
            or not workflow.startswith(signer_repository + "/.github/workflows/")
        ):
            raise TrustDecisionError("trust_external_policy_invalid")
    return rows


def _bound_external_report(
    report: dict, packages: list[dict], archive_digest: str,
    audit_digest: str, pypi_digest: str, policy_digest: str,
) -> dict[str, dict]:
    rows = report.get("packages")
    if (
        report.get("schema") != _EXTERNAL_SCHEMA
        or report.get("package_count") != len(_P0)
        or not isinstance(rows, list) or len(rows) != len(_P0)
        or report.get("wheelhouse_archive_sha256") != archive_digest
        or report.get("wheelhouse_audit_sha256") != audit_digest
        or report.get("pypi_provenance_report_sha256") != pypi_digest
        or report.get("external_policy_sha256") != policy_digest
    ):
        raise TrustDecisionError("trust_external_report_unbound_or_incomplete")
    package_map = {row["project"]: row for row in packages}
    matched: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise TrustDecisionError("trust_external_report_package_invalid")
        project = row.get("project")
        expected = package_map.get(project)
        if project not in _P0 or expected is None or project in matched:
            raise TrustDecisionError("trust_external_report_inventory_mismatch")
        version, filename = _P0[project]
        if (
            expected["version"] != version or expected["filename"] != filename
            or row.get("version") != version or row.get("filename") != filename
            or row.get("sha256") != expected["sha256"]
            or row.get("size_bytes") != expected["size_bytes"]
        ):
            raise TrustDecisionError("trust_external_report_package_identity_mismatch")
        matched[project] = row
    if set(matched) != set(_P0):
        raise TrustDecisionError("trust_external_report_inventory_mismatch")
    return matched


def evaluate(
    archive_path: Path, wheelhouse_audit_path: Path, pypi_report_path: Path,
    external_report_path: Path, policy_path: Path,
    publisher_allowlist_path: Path, output_path: Path,
) -> dict:
    inputs = (
        wheelhouse_audit_path, pypi_report_path, external_report_path,
        policy_path, publisher_allowlist_path,
    )
    if any(path.is_symlink() or not path.is_file() for path in inputs):
        raise TrustDecisionError("trust_input_file_invalid")
    if output_path.exists() or output_path.is_symlink() or output_path.parent.is_symlink():
        raise TrustDecisionError("trust_output_path_unsafe")
    audit = _read_json(wheelhouse_audit_path)
    packages = _inventory(audit)
    archive_digest = _validate_archive(archive_path, audit, packages)
    audit_digest = _sha256_file(wheelhouse_audit_path)
    pypi_digest = _sha256_file(pypi_report_path)
    policy_digest = _sha256_file(policy_path)
    allowlist_digest = _sha256_file(publisher_allowlist_path)
    publishers = _bound_publishers(_read_json(publisher_allowlist_path))
    pypi_rows = _bound_pypi_report(
        _read_json(pypi_report_path), packages, archive_digest, audit_digest,
        allowlist_digest, publishers,
    )
    policy_rows = _bound_policy(_read_json(policy_path))
    external_rows = _bound_external_report(
        _read_json(external_report_path), packages, archive_digest,
        audit_digest, pypi_digest, policy_digest,
    )

    decisions = []
    for package in packages:
        project = package["project"]
        pypi_status = pypi_rows[project]["status"]
        external_status = None
        evidence_channel = "none"
        decision = "evidence_indeterminate"
        if pypi_status == "cryptographically_verified":
            decision, evidence_channel = "pypi_provenance_verified", "pypi_pep740"
        elif pypi_status == "provenance_absent":
            if project in external_rows:
                ext, policy = external_rows[project], policy_rows[project]
                external_status = ext.get("status")
                exact_policy_match = all(
                    ext.get(field) == policy.get(field)
                    for field in (
                        "repository", "signer_repository", "signer_workflow",
                        "source_ref", "predicate_type", "policy_status",
                        "policy_evidence",
                    )
                )
                if (
                    external_status == "external_attestation_verified"
                    and exact_policy_match
                    and ext.get("verifier_exit_code") == 0
                    and isinstance(ext.get("verification_output_sha256"), str)
                    and _SHA256.fullmatch(ext["verification_output_sha256"])
                ):
                    if policy.get("policy_status") == "approved":
                        decision, evidence_channel = (
                            "external_attestation_verified",
                            "github_artifact_attestations_slsa_v1",
                        )
                    else:
                        decision, evidence_channel = (
                            "manual_review_required",
                            "github_artifact_attestations_discovery_only",
                        )
                elif external_status == "external_attestation_not_found":
                    decision, evidence_channel = "provenance_absent", "checked_pypi_and_github_p0"
                elif external_status in {
                    "external_attestation_identity_mismatch", "input_digest_mismatch"
                }:
                    decision, evidence_channel = "evidence_rejected", "github_artifact_attestations"
                else:
                    decision, evidence_channel = "evidence_indeterminate", "github_artifact_attestations"
            else:
                decision, evidence_channel = "provenance_absent", "pypi_pep740"
        elif pypi_status in {"publisher_repository_not_allowlisted", "provenance_payload_empty"}:
            decision, evidence_channel = "manual_review_required", "pypi_pep740"
        elif pypi_status in {
            "attestation_verification_failed", "pypi_release_file_mismatch",
            "wheelhouse_digest_mismatch",
        }:
            decision, evidence_channel = "evidence_rejected", "pypi_pep740"
        decisions.append({
            "project": project, "version": package["version"],
            "filename": package["filename"], "size_bytes": package["size_bytes"],
            "sha256": package["sha256"], "decision": decision,
            "evidence_channel": evidence_channel, "pypi_status": pypi_status,
            "external_status": external_status,
        })

    counts = dict(sorted(Counter(row["decision"] for row in decisions).items()))
    positive = sum(
        row["decision"] in {"pypi_provenance_verified", "external_attestation_verified"}
        for row in decisions
    )
    complete = positive == len(decisions)
    report = {
        "schema": _REPORT_SCHEMA,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "target": audit.get("target"),
        "wheelhouse_archive_sha256": archive_digest,
        "wheelhouse_audit_sha256": audit_digest,
        "pypi_provenance_report_sha256": pypi_digest,
        "publisher_allowlist_sha256": allowlist_digest,
        "external_attestation_report_sha256": _sha256_file(external_report_path),
        "external_policy_sha256": policy_digest,
        "package_count": len(decisions),
        "positive_provenance_count": positive,
        "all_artifacts_have_positive_provenance": complete,
        "decision_counts": counts,
        "trust_decision": (
            "evidence_complete_review_required" if complete
            else "partial_evidence_review_required"
        ),
        "publisher_identity_verified": False,
        "signed": False,
        "installable": False,
        "runtime_activation_eligible": False,
        "packages": decisions,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--pypi-provenance-report", required=True, type=Path)
    parser.add_argument("--external-attestation-report", required=True, type=Path)
    parser.add_argument("--external-policy", required=True, type=Path)
    parser.add_argument("--publisher-allowlist", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = evaluate(
            args.archive, args.wheelhouse_audit, args.pypi_provenance_report,
            args.external_attestation_report, args.external_policy,
            args.publisher_allowlist, args.output,
        )
    except (TrustDecisionError, OSError, ValueError, TypeError) as exc:
        print(f"Diffusers trust decision rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "trust_decision_report_completed",
        "package_count": report["package_count"],
        "positive_provenance_count": report["positive_provenance_count"],
        "decision_counts": report["decision_counts"],
        "publisher_identity_verified": False,
        "signed": False,
        "installable": False,
        "runtime_activation_eligible": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
