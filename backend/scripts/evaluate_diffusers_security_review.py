"""Perform a non-executing, per-wheel structural security review.

This is a triage/evidence tool, not malware detection or a trust/install approval.
It verifies wheel ZIP structure, METADATA/WHEEL identity and RECORD hashes without
importing or executing any wheel content.
"""
from __future__ import annotations

import argparse
import base64
import configparser
import csv
import hashlib
import json
import re
import stat
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime
from email.parser import BytesParser
from email.policy import default
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from packaging.tags import parse_tag
from packaging.utils import canonicalize_name, parse_wheel_filename

_MAX_JSON_BYTES = 32 * 1024 * 1024
_MAX_PACKAGES = 128
_MAX_ARCHIVE_BYTES = 6 * 1024**3
_MAX_WHEEL_BYTES = 2 * 1024**3
_MAX_MEMBER_BYTES = 2 * 1024**3
_MAX_UNCOMPRESSED_BYTES = 8 * 1024**3
_MAX_MEMBERS = 100_000
_MAX_COMPRESSION_RATIO = 1000
_MAX_METADATA_BYTES = 4 * 1024**2
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SCHEMA_AUDIT = "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1"
_SCHEMA_TRUST = "myagent.diffusers-trust-decision.v1"
_SCHEMA_POLICY = "myagent.diffusers-security-review-policy.v1"
_SCHEMA_REPORT = "myagent.diffusers-per-wheel-security-review.v1"


class SecurityReviewError(ValueError):
    """Invalid or inconsistent security-review input."""


def _read_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > _MAX_JSON_BYTES:
        raise SecurityReviewError("security_review_input_file_invalid")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise SecurityReviewError("security_review_input_json_invalid") from exc
    if not isinstance(value, dict):
        raise SecurityReviewError("security_review_input_json_invalid")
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
        audit.get("schema") != _SCHEMA_AUDIT
        or not isinstance(rows, list)
        or not 1 <= len(rows) <= _MAX_PACKAGES
        or audit.get("package_count") != len(rows)
    ):
        raise SecurityReviewError("security_review_inventory_invalid")
    result: dict[str, dict] = {}
    total = 0
    for row in rows:
        if not isinstance(row, dict):
            raise SecurityReviewError("security_review_package_invalid")
        project, version = row.get("project"), row.get("version")
        filename, digest, size, url = (
            row.get("filename"), row.get("sha256"), row.get("size_bytes"), row.get("url")
        )
        if (
            not isinstance(project, str) or canonicalize_name(project) != project
            or not isinstance(version, str) or not version
            or not isinstance(filename, str) or not filename or len(filename) > 255
            or "/" in filename or "\\" in filename
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or isinstance(size, bool) or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
            or not isinstance(url, str) or len(url) > 2048
            or project in result
        ):
            raise SecurityReviewError("security_review_package_invalid")
        try:
            parsed = urlsplit(url)
            wheel_project, wheel_version, _build, _tags = parse_wheel_filename(filename)
            port = parsed.port
        except ValueError as exc:
            raise SecurityReviewError("security_review_package_identity_invalid") from exc
        if (
            parsed.scheme != "https" or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None or parsed.password is not None
            or port not in (None, 443) or parsed.query or parsed.fragment
            or not parsed.path.startswith("/packages/")
            or parsed.path.rsplit("/", 1)[-1] != filename
            or canonicalize_name(str(wheel_project)) != project
            or str(wheel_version) != version
        ):
            raise SecurityReviewError("security_review_package_identity_invalid")
        total += size
        if total > _MAX_ARCHIVE_BYTES:
            raise SecurityReviewError("security_review_wheelhouse_size_limit")
        result[project] = dict(row)
    return [result[key] for key in sorted(result)]


def _validate_trust_report(
    report: dict, packages: list[dict], archive_digest: str, audit_digest: str
) -> dict[str, dict]:
    rows = report.get("packages")
    if (
        report.get("schema") != _SCHEMA_TRUST
        or report.get("package_count") != len(packages)
        or report.get("wheelhouse_archive_sha256") != archive_digest
        or report.get("wheelhouse_audit_sha256") != audit_digest
        or not isinstance(rows, list) or len(rows) != len(packages)
    ):
        raise SecurityReviewError("security_review_trust_report_unbound")
    expected = {row["project"]: row for row in packages}
    matched: dict[str, dict] = {}
    allowed_decisions = {
        "pypi_provenance_verified", "external_attestation_verified",
        "provenance_absent", "manual_review_required", "evidence_indeterminate",
        "evidence_rejected",
    }
    for row in rows:
        if not isinstance(row, dict):
            raise SecurityReviewError("security_review_trust_row_invalid")
        project = row.get("project")
        package = expected.get(project)
        if package is None or project in matched:
            raise SecurityReviewError("security_review_trust_inventory_mismatch")
        for field in ("version", "filename", "size_bytes", "sha256"):
            if row.get(field) != package[field]:
                raise SecurityReviewError("security_review_trust_package_mismatch")
        if row.get("decision") not in allowed_decisions:
            raise SecurityReviewError("security_review_trust_decision_invalid")
        matched[project] = row
    if set(matched) != set(expected):
        raise SecurityReviewError("security_review_trust_inventory_mismatch")
    return matched


def _validate_policy(policy: dict) -> dict:
    if policy.get("schema") != _SCHEMA_POLICY:
        raise SecurityReviewError("security_review_policy_schema_invalid")
    classification = policy.get("classification")
    checks = policy.get("required_checks")
    limits = policy.get("inspection_limits")
    if not isinstance(classification, dict) or not isinstance(checks, dict) or not isinstance(limits, dict):
        raise SecurityReviewError("security_review_policy_invalid")
    core = classification.get("core_runtime")
    installer = classification.get("installer_tooling")
    if (
        not isinstance(core, list) or not core
        or any(not isinstance(item, str) or canonicalize_name(item) != item for item in core)
        or not isinstance(installer, list)
        or any(not isinstance(item, str) or canonicalize_name(item) != item for item in installer)
        or not isinstance(checks.get("P0"), list)
        or not isinstance(checks.get("P1"), list)
        or not isinstance(checks.get("P2"), list)
    ):
        raise SecurityReviewError("security_review_policy_invalid")
    expected_limits = {
        "max_members": _MAX_MEMBERS,
        "max_member_bytes": _MAX_MEMBER_BYTES,
        "max_uncompressed_bytes": _MAX_UNCOMPRESSED_BYTES,
        "max_compression_ratio": _MAX_COMPRESSION_RATIO,
    }
    if limits != expected_limits:
        raise SecurityReviewError("security_review_policy_limits_mismatch")
    if policy.get("human_review_required") is not True or policy.get("automatic_approval") is not False:
        raise SecurityReviewError("security_review_policy_approval_invalid")
    return policy


def _safe_member_name(name: str) -> bool:
    if not name or "\\" in name or "\x00" in name:
        return False
    raw_parts = name.split("/")
    if any(part in {"", ".", ".."} for part in raw_parts):
        return False
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts


def _scan_wheel(path: Path, expected: dict, policy: dict) -> dict:
    try:
        with ZipFile(path, "r") as wheel:
            infos = wheel.infolist()
            if not infos or len(infos) > _MAX_MEMBERS:
                raise SecurityReviewError("wheel_member_count_invalid")
            files: dict[str, object] = {}
            total_uncompressed = 0
            native_count = 0
            pth_hooks: list[str] = []
            sitecustomize: list[str] = []
            script_count = 0
            entry_points_count = 0
            metadata_paths: list[str] = []
            wheel_paths: list[str] = []
            record_paths: list[str] = []
            record_bytes = None
            metadata_bytes = None
            wheel_bytes = None

            for info in infos:
                name = info.filename
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise SecurityReviewError("wheel_member_symlink_rejected")
                if info.is_dir():
                    if not _safe_member_name(name.rstrip("/")):
                        raise SecurityReviewError("wheel_member_path_unsafe")
                    continue
                if (
                    not _safe_member_name(name) or name in files
                    or info.file_size > _MAX_MEMBER_BYTES
                ):
                    raise SecurityReviewError("wheel_member_path_or_type_invalid")
                total_uncompressed += info.file_size
                if total_uncompressed > _MAX_UNCOMPRESSED_BYTES:
                    raise SecurityReviewError("wheel_uncompressed_size_limit")
                if info.file_size and (
                    info.compress_size == 0
                    or info.file_size / info.compress_size > _MAX_COMPRESSION_RATIO
                ):
                    raise SecurityReviewError("wheel_compression_ratio_limit")
                files[name] = info
                suffix = PurePosixPath(name).suffix.lower()
                if suffix in {".so", ".dylib", ".dll", ".pyd"}:
                    native_count += 1
                if "/.data/scripts/" in f"/{name}" or name.startswith("scripts/"):
                    script_count += 1
                lower = name.lower()
                # A wheel's own metadata directory is at archive root. Some
                # distributions (notably setuptools) vendor other distributions
                # with nested .dist-info trees; those remain ordinary members
                # covered by the top-level RECORD, not competing wheel identities.
                path_parts = PurePosixPath(name).parts
                is_root_dist_info_member = (
                    len(path_parts) == 2 and path_parts[0].lower().endswith(".dist-info")
                )
                if is_root_dist_info_member and lower.endswith(".dist-info/metadata"):
                    metadata_paths.append(name)
                elif is_root_dist_info_member and lower.endswith(".dist-info/wheel"):
                    wheel_paths.append(name)
                elif is_root_dist_info_member and lower.endswith(".dist-info/record"):
                    record_paths.append(name)

                captured = bytearray() if (
                    name in metadata_paths or name in wheel_paths or name in record_paths
                    or name.endswith((".pth", ".dist-info/entry_points.txt"))
                ) else None
                digest = hashlib.sha256()
                count = 0
                with wheel.open(info, "r") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        count += len(chunk)
                        digest.update(chunk)
                        if captured is not None:
                            if len(captured) + len(chunk) > _MAX_METADATA_BYTES:
                                raise SecurityReviewError("wheel_metadata_size_limit")
                            captured.extend(chunk)
                if count != info.file_size:
                    raise SecurityReviewError("wheel_member_size_mismatch")
                if captured is not None:
                    data = bytes(captured)
                    if name in metadata_paths:
                        metadata_bytes = data
                    elif name in wheel_paths:
                        wheel_bytes = data
                    elif name in record_paths:
                        record_bytes = data
                    elif name.endswith(".pth"):
                        for line in data.decode("utf-8", errors="replace").splitlines():
                            stripped = line.strip()
                            if stripped.startswith(("import ", "import\t", "exec(")):
                                pth_hooks.append(name)
                                break
                    elif name.endswith(".dist-info/entry_points.txt"):
                        parser = configparser.ConfigParser(interpolation=None)
                        try:
                            parser.read_string(data.decode("utf-8", errors="replace"))
                        except configparser.Error as exc:
                            raise SecurityReviewError("wheel_entry_points_invalid") from exc
                        for section in ("console_scripts", "gui_scripts"):
                            if parser.has_section(section):
                                entry_points_count += len(parser.items(section))
                if PurePosixPath(name).name in {"sitecustomize.py", "usercustomize.py"}:
                    sitecustomize.append(name)

            if len(metadata_paths) != 1 or len(wheel_paths) != 1 or len(record_paths) != 1:
                dist_info_members = sorted(
                    name for name in files
                    if ".dist-info/" in name.lower()
                )[:12]
                raise SecurityReviewError(
                    "wheel_dist_info_files_invalid:"
                    f"{expected.get('filename', 'unknown')}:"
                    f"metadata={len(metadata_paths)},wheel={len(wheel_paths)},"
                    f"record={len(record_paths)}:"
                    f"members={dist_info_members!r}"
                )
            if metadata_bytes is None or wheel_bytes is None or record_bytes is None:
                raise SecurityReviewError("wheel_dist_info_read_failed")

            wheel_project, wheel_version, _build, expected_tags = parse_wheel_filename(
                str(expected["filename"])
            )
            metadata = BytesParser(policy=default).parsebytes(metadata_bytes)
            wheel_metadata = BytesParser(policy=default).parsebytes(wheel_bytes)
            if (
                canonicalize_name(str(metadata.get("Name", ""))) != canonicalize_name(str(wheel_project))
                or str(metadata.get("Version", "")) != str(wheel_version)
                or str(wheel_project) != str(expected["project"])
                or str(wheel_version) != str(expected["version"])
                or wheel_metadata.get("Wheel-Version") is None
            ):
                raise SecurityReviewError("wheel_distribution_metadata_mismatch")
            actual_tags = set()
            for value in wheel_metadata.get_all("Tag", []):
                actual_tags.update(parse_tag(value))
            if actual_tags != set(expected_tags):
                raise SecurityReviewError("wheel_platform_tag_mismatch")

            record_rows = {}
            try:
                for row in csv.reader(record_bytes.decode("utf-8").splitlines()):
                    if len(row) != 3 or not _safe_member_name(row[0]) or row[0] in record_rows:
                        raise SecurityReviewError("wheel_record_format_invalid")
                    record_rows[row[0]] = (row[1], row[2])
            except (UnicodeError, csv.Error) as exc:
                raise SecurityReviewError("wheel_record_format_invalid") from exc
            record_name = record_paths[0]
            if record_name not in record_rows or record_rows[record_name] != ("", ""):
                raise SecurityReviewError("wheel_record_self_entry_invalid")
            for name, info in files.items():
                if name in {record_name, record_name + ".jws", record_name + ".p7s"}:
                    continue
                row = record_rows.get(name)
                if row is None:
                    raise SecurityReviewError("wheel_record_member_missing")
                hash_spec, size_text = row
                if not hash_spec or not size_text:
                    raise SecurityReviewError("wheel_record_member_unhashed")
                algorithm, separator, encoded = hash_spec.partition("=")
                if not separator or algorithm not in {"sha256", "sha384", "sha512"}:
                    raise SecurityReviewError("wheel_record_hash_algorithm_invalid")
                try:
                    recorded_digest = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
                    recorded_size = int(size_text)
                except (ValueError, TypeError) as exc:
                    raise SecurityReviewError("wheel_record_value_invalid") from exc
                digest = hashlib.new(algorithm)
                count = 0
                with wheel.open(info, "r") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                        count += len(chunk)
                if count != recorded_size or digest.digest() != recorded_digest:
                    raise SecurityReviewError("wheel_record_digest_mismatch")
            if set(record_rows) - set(files):
                raise SecurityReviewError("wheel_record_unknown_member")

            project = str(expected["project"])
            core = set(policy["classification"]["core_runtime"])
            installer = set(policy["classification"]["installer_tooling"])
            findings = []
            if native_count:
                findings.append("native_binary_present")
            if script_count:
                findings.append("wheel_script_files_present")
            if entry_points_count:
                findings.append("console_entry_points_present")
            if pth_hooks:
                findings.append("pth_startup_code_present")
            if sitecustomize:
                findings.append("sitecustomize_or_usercustomize_present")
            if project in installer:
                findings.append("installer_tooling")
            if project in core:
                priority, category = "P0", "core_runtime"
            elif native_count or script_count or pth_hooks or sitecustomize or project in installer:
                priority, category = "P1", (
                    "installer_tooling" if project in installer
                    else "native_or_startup_execution_surface"
                )
            else:
                priority, category = "P2", "pure_python_distribution"
            return {
                "static_scan_status": "wheel_structure_verified",
                "wheel_record_verified": True,
                "wheel_metadata_identity_verified": True,
                "archive_member_count": len(files),
                "uncompressed_bytes": total_uncompressed,
                "native_binary_count": native_count,
                "startup_hook_files": sorted(set(pth_hooks + sitecustomize)),
                "script_file_count": script_count,
                "console_entry_point_count": entry_points_count,
                "findings": findings,
                "review_priority": priority,
                "review_category": category,
                "required_checks": list(policy["required_checks"][priority]),
                "human_review_status": "pending",
                "security_approved": False,
            }
    except (BadZipFile, OSError, RuntimeError, EOFError) as exc:
        raise SecurityReviewError("wheel_archive_invalid") from exc


def review(
    archive_path: Path, audit_path: Path, trust_report_path: Path,
    policy_path: Path, output_path: Path,
) -> dict:
    inputs = (audit_path, trust_report_path, policy_path)
    if any(path.is_symlink() or not path.is_file() for path in inputs):
        raise SecurityReviewError("security_review_input_file_invalid")
    if output_path.exists() or output_path.is_symlink() or output_path.parent.is_symlink():
        raise SecurityReviewError("security_review_output_path_unsafe")
    if archive_path.is_symlink() or not archive_path.is_file():
        raise SecurityReviewError("security_review_archive_invalid")
    archive_size = archive_path.stat().st_size
    if archive_size > _MAX_ARCHIVE_BYTES:
        raise SecurityReviewError("security_review_archive_size_limit")

    audit = _read_json(audit_path)
    packages = _inventory(audit)
    archive_digest = _sha256_file(archive_path)
    audit_digest = _sha256_file(audit_path)
    if (
        not isinstance(audit.get("archive"), dict)
        or audit["archive"].get("filename") != archive_path.name
        or audit["archive"].get("size_bytes") != archive_size
        or audit["archive"].get("sha256") != archive_digest
    ):
        raise SecurityReviewError("security_review_archive_identity_mismatch")
    trust_report = _read_json(trust_report_path)
    trust_rows = _validate_trust_report(
        trust_report, packages, archive_digest, audit_digest
    )
    policy = _validate_policy(_read_json(policy_path))
    policy_digest = _sha256_file(policy_path)

    expected = {f"wheelhouse/{row['filename']}": row for row in packages}
    results = []
    try:
        with ZipFile(archive_path, "r") as outer:
            actual = {}
            for info in outer.infolist():
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise SecurityReviewError("security_review_outer_symlink_rejected")
                if info.filename == "wheelhouse/" and info.is_dir():
                    continue
                if (
                    info.filename not in expected or info.is_dir()
                    or info.filename in actual
                ):
                    raise SecurityReviewError("security_review_outer_inventory_invalid")
                actual[info.filename] = info
            if set(actual) != set(expected):
                raise SecurityReviewError("security_review_outer_inventory_invalid")
            for package in packages:
                name = f"wheelhouse/{package['filename']}"
                info = actual[name]
                if (
                    info.file_size != package["size_bytes"]
                    or (info.file_size and (
                        info.compress_size == 0
                        or info.file_size / info.compress_size > _MAX_COMPRESSION_RATIO
                    ))
                ):
                    raise SecurityReviewError("security_review_wheel_size_or_ratio_mismatch")
                with tempfile.NamedTemporaryFile(prefix="myagent-wheel-review-", suffix=".whl") as tmp:
                    digest = hashlib.sha256()
                    count = 0
                    with outer.open(info, "r") as source:
                        for chunk in iter(lambda: source.read(1024 * 1024), b""):
                            count += len(chunk)
                            if count > package["size_bytes"]:
                                raise SecurityReviewError("security_review_wheel_size_mismatch")
                            digest.update(chunk)
                            tmp.write(chunk)
                    if count != package["size_bytes"] or digest.hexdigest() != package["sha256"]:
                        raise SecurityReviewError("security_review_wheel_digest_mismatch")
                    tmp.flush()
                    scan = _scan_wheel(Path(tmp.name), package, policy)
                trust = trust_rows[package["project"]]
                results.append({
                    "project": package["project"],
                    "version": package["version"],
                    "filename": package["filename"],
                    "size_bytes": package["size_bytes"],
                    "sha256": package["sha256"],
                    "trust_decision": trust["decision"],
                    "evidence_channel": trust.get("evidence_channel"),
                    **scan,
                })
    except (BadZipFile, OSError, KeyError) as exc:
        raise SecurityReviewError("security_review_outer_archive_invalid") from exc

    priority_counts = dict(sorted(Counter(row["review_priority"] for row in results).items()))
    category_counts = dict(sorted(Counter(row["review_category"] for row in results).items()))
    trust_counts = dict(sorted(Counter(row["trust_decision"] for row in results).items()))
    report = {
        "schema": _SCHEMA_REPORT,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "target": audit.get("target"),
        "wheelhouse_archive_sha256": archive_digest,
        "wheelhouse_audit_sha256": audit_digest,
        "trust_decision_report_sha256": _sha256_file(trust_report_path),
        "review_policy_sha256": policy_digest,
        "package_count": len(results),
        "priority_counts": priority_counts,
        "category_counts": category_counts,
        "trust_decision_counts": trust_counts,
        "wheel_structure_inspection_complete": True,
        "source_code_review_performed": False,
        "malware_analysis_performed": False,
        "manual_review_pending_count": len(results),
        "security_approved": False,
        "installable": False,
        "runtime_activation_eligible": False,
        "wheel_contents_executed": False,
        "packages": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--trust-decision-report", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = review(
            args.archive, args.wheelhouse_audit, args.trust_decision_report,
            args.policy, args.output,
        )
    except (SecurityReviewError, OSError, ValueError, TypeError, csv.Error, configparser.Error) as exc:
        print(f"Diffusers security review rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "security_review_completed",
        "package_count": report["package_count"],
        "priority_counts": report["priority_counts"],
        "category_counts": report["category_counts"],
        "manual_review_pending_count": report["manual_review_pending_count"],
        "security_approved": report["security_approved"],
        "installable": report["installable"],
        "runtime_activation_eligible": report["runtime_activation_eligible"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
