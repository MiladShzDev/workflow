"""Verify PyPI PEP 740 attestations for an existing Diffusers wheelhouse.

Review-only: never installs/imports wheels or changes Runtime trust state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit
from zipfile import BadZipFile, ZipFile

import httpx
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version

_MAX_JSON_BYTES = 16 * 1024 * 1024
_MAX_WHEELS = 128
_MAX_WHEEL_BYTES = 2 * 1024**3
_MAX_ARCHIVE_BYTES = 6 * 1024**3
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PROJECT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")


class ProvenanceAuditError(ValueError):
    """Invalid wheelhouse or provenance evidence."""


def _read_json(path: Path) -> dict:
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > _MAX_JSON_BYTES
    ):
        raise ProvenanceAuditError("provenance_audit_input_file_invalid")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ProvenanceAuditError("provenance_audit_input_json_invalid") from exc
    if not isinstance(value, dict):
        raise ProvenanceAuditError("provenance_audit_input_json_invalid")
    return value


def _inventory(audit_doc: dict) -> list[dict[str, object]]:
    packages = audit_doc.get("packages")
    if (
        audit_doc.get("schema")
        != "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1"
        or not isinstance(packages, list)
        or not 1 <= len(packages) <= _MAX_WHEELS
        or audit_doc.get("package_count") != len(packages)
    ):
        raise ProvenanceAuditError("provenance_audit_package_inventory_invalid")
    result: list[dict[str, object]] = []
    seen: set[str] = set()
    total = 0
    for item in packages:
        if not isinstance(item, dict):
            raise ProvenanceAuditError("provenance_audit_package_entry_invalid")
        project, version = item.get("project"), item.get("version")
        filename, url = item.get("filename"), item.get("url")
        digest, size = item.get("sha256"), item.get("size_bytes")
        if (
            not isinstance(project, str) or not _PROJECT.fullmatch(project)
            or canonicalize_name(project) != project or project in seen
            or not isinstance(version, str) or not version or len(version) > 128
            or not isinstance(filename, str) or not filename or len(filename) > 255
            or not isinstance(url, str) or len(url) > 2048
            or not isinstance(digest, str) or not _SHA256.fullmatch(digest)
            or isinstance(size, bool) or not isinstance(size, int)
            or not 1 <= size <= _MAX_WHEEL_BYTES
        ):
            raise ProvenanceAuditError("provenance_audit_package_entry_invalid")
        try:
            parsed = urlsplit(url)
            port = parsed.port
            wheel_project, wheel_version, _build, _tags = parse_wheel_filename(filename)
            parsed_version = Version(version)
        except (ValueError, InvalidVersion) as exc:
            raise ProvenanceAuditError(
                "provenance_audit_package_identity_invalid"
            ) from exc
        if (
            parsed.scheme != "https" or parsed.hostname != "files.pythonhosted.org"
            or parsed.username is not None or parsed.password is not None
            or port not in (None, 443) or not parsed.path.startswith("/packages/")
            or parsed.path.rsplit("/", 1)[-1] != filename
            or parsed.query
            or parsed.fragment
            or canonicalize_name(str(wheel_project)) != project
            or wheel_version != parsed_version
        ):
            raise ProvenanceAuditError("provenance_audit_package_identity_invalid")
        total += size
        if total > _MAX_ARCHIVE_BYTES:
            raise ProvenanceAuditError("provenance_audit_wheelhouse_size_limit")
        seen.add(project)
        result.append({
            "project": project, "version": version, "filename": filename,
            "url": url, "sha256": digest, "size_bytes": size,
        })
    return sorted(result, key=lambda row: str(row["project"]))


def _allowlist(value: dict) -> dict[str, str]:
    publishers = value.get("publishers")
    if (
        value.get("schema") != "myagent.pypi-publisher-allowlist.v1"
        or not isinstance(publishers, dict)
    ):
        raise ProvenanceAuditError("provenance_audit_publisher_allowlist_invalid")
    result: dict[str, str] = {}
    for project, repository in publishers.items():
        if (
            not isinstance(project, str) or not _PROJECT.fullmatch(project)
            or canonicalize_name(project) != project
            or not isinstance(repository, str) or len(repository) > 512
        ):
            raise ProvenanceAuditError("provenance_audit_publisher_allowlist_invalid")
        parsed = urlsplit(repository)
        if (
            parsed.scheme != "https" or parsed.hostname != "github.com"
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443) or parsed.query or parsed.fragment
            or len([part for part in parsed.path.split("/") if part]) != 2
        ):
            raise ProvenanceAuditError("provenance_audit_publisher_repository_invalid")
        result[project] = repository.rstrip("/")
    return result


def _validate_archive(archive: ZipFile, packages: list[dict[str, object]]) -> None:
    expected = {f"wheelhouse/{item['filename']}" for item in packages}
    actual: list[str] = []
    for info in archive.infolist():
        name = info.filename
        if name == "wheelhouse/" and info.is_dir():
            continue
        if not name.startswith("wheelhouse/") or not name.endswith(".whl"):
            raise ProvenanceAuditError("provenance_audit_archive_member_unexpected")
        if info.is_dir() or stat.S_ISLNK(info.external_attr >> 16):
            raise ProvenanceAuditError("provenance_audit_archive_member_invalid")
        actual.append(name)
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ProvenanceAuditError("provenance_audit_archive_inventory_mismatch")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _wheel_digest(archive: ZipFile, filename: str, expected_size: int) -> str:
    member = f"wheelhouse/{filename}"
    matches = [item for item in archive.infolist() if item.filename == member]
    if len(matches) != 1:
        raise ProvenanceAuditError("provenance_audit_wheel_member_missing_or_duplicate")
    info = matches[0]
    if (
        info.is_dir() or stat.S_ISLNK(info.external_attr >> 16)
        or info.file_size != expected_size or info.file_size > _MAX_WHEEL_BYTES
    ):
        raise ProvenanceAuditError("provenance_audit_wheel_member_invalid")
    digest = hashlib.sha256()
    size = 0
    with archive.open(info, "r") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            if size > expected_size:
                raise ProvenanceAuditError("provenance_audit_wheel_size_mismatch")
            digest.update(chunk)
    if size != expected_size:
        raise ProvenanceAuditError("provenance_audit_wheel_size_mismatch")
    return digest.hexdigest()


def _get_json(
    client: httpx.Client,
    url: str,
    *,
    missing_ok: bool = False,
    accept: str = "application/json",
) -> tuple[int, dict | None]:
    try:
        response = client.get(url, headers={"Accept": accept})
    except httpx.HTTPError as exc:
        raise ProvenanceAuditError("provenance_audit_pypi_request_failed") from exc
    if missing_ok and response.status_code == 404:
        return 404, None
    if response.status_code != 200 or len(response.content) > _MAX_JSON_BYTES:
        raise ProvenanceAuditError(f"provenance_audit_pypi_http_{response.status_code}")
    try:
        payload = response.json()
    except (ValueError, UnicodeError) as exc:
        raise ProvenanceAuditError("provenance_audit_pypi_json_invalid") from exc
    if not isinstance(payload, dict):
        raise ProvenanceAuditError("provenance_audit_pypi_json_invalid")
    return 200, payload


def _pypi_digest_matches(client: httpx.Client, package: dict[str, object]) -> bool:
    project = quote(str(package["project"]), safe="")
    version = quote(str(package["version"]), safe="")
    _, release = _get_json(
        client, f"https://pypi.org/pypi/{project}/{version}/json"
    )
    urls = release.get("urls") if release else None
    if not isinstance(urls, list):
        raise ProvenanceAuditError("provenance_audit_pypi_release_files_missing")
    for item in urls:
        if isinstance(item, dict) and item.get("filename") == package["filename"]:
            digests = item.get("digests")
            return (
                isinstance(digests, dict)
                and digests.get("sha256") == package["sha256"]
                and item.get("url") == package["url"]
                and item.get("yanked") is False
            )
    return False


def _verify_one(
    client: httpx.Client,
    archive: ZipFile,
    package: dict[str, object],
    *,
    expected_repository: str | None,
    verifier: str,
    timeout_seconds: int,
) -> dict[str, object]:
    project = str(package["project"])
    version = quote(str(package["version"]), safe="")
    filename = quote(str(package["filename"]), safe="")
    if (
        _wheel_digest(
            archive, str(package["filename"]), int(package["size_bytes"])
        )
        != package["sha256"]
    ):
        return {
            "project": project,
            "version": package["version"],
            "status": "wheelhouse_digest_mismatch",
        }
    try:
        if not _pypi_digest_matches(client, package):
            return {
                "project": project,
                "version": package["version"],
                "status": "pypi_release_file_mismatch",
            }
        provenance_url = (
            f"https://pypi.org/integrity/{quote(project, safe='')}/"
            f"{version}/{filename}/provenance"
        )
        status, provenance = _get_json(
            client,
            provenance_url,
            missing_ok=True,
            accept="application/vnd.pypi.integrity.v1+json",
        )
    except ProvenanceAuditError as exc:
        return {
            "project": project,
            "version": package["version"],
            "status": str(exc),
        }
    if status == 404:
        return {
            "project": project,
            "version": package["version"],
            "status": "provenance_absent",
        }
    bundles = provenance.get("attestation_bundles") if provenance else None
    if not isinstance(bundles, list) or not bundles:
        return {
            "project": project,
            "version": package["version"],
            "status": "provenance_payload_empty",
        }
    if expected_repository is None:
        return {
            "project": project,
            "version": package["version"],
            "status": "publisher_repository_not_allowlisted",
        }

    with tempfile.TemporaryDirectory(prefix="myagent-pypi-provenance-") as temporary:
        root = Path(temporary)
        wheel_path = root / str(package["filename"])
        provenance_path = root / f"{package['filename']}.provenance"
        with (
            archive.open(f"wheelhouse/{package['filename']}", "r") as source,
            wheel_path.open("xb") as target,
        ):
            shutil.copyfileobj(source, target, length=1024 * 1024)
        provenance_path.write_text(
            json.dumps(provenance, sort_keys=True), encoding="utf-8"
        )
        try:
            completed = subprocess.run(
                [
                    verifier, "verify", "pypi",
                    "--repository", expected_repository,
                    "--provenance-file", str(provenance_path),
                    str(wheel_path),
                ],
                check=False, capture_output=True, text=True, timeout=timeout_seconds,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return {
                "project": project,
                "version": package["version"],
                "status": "attestation_verifier_unavailable_or_failed",
                "diagnostic": str(exc)[:2048],
            }
        return {
            "project": project, "version": package["version"],
            "expected_repository": expected_repository,
            "status": (
                "cryptographically_verified"
                if completed.returncode == 0
                else "attestation_verification_failed"
            ),
            "verifier_exit_code": completed.returncode,
            "diagnostic": (completed.stdout + completed.stderr)[-2048:],
        }


def audit(
    archive_path: Path,
    audit_path: Path,
    allowlist_path: Path,
    output_path: Path,
    *,
    verifier: str = "pypi-attestations",
    timeout_seconds: int = 120,
    client: httpx.Client | None = None,
) -> dict[str, object]:
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or not 1 <= timeout_seconds <= 600
    ):
        raise ProvenanceAuditError("provenance_audit_timeout_invalid")
    for path in (archive_path, audit_path, allowlist_path):
        if path.is_symlink() or not path.is_file():
            raise ProvenanceAuditError("provenance_audit_input_file_invalid")
    if archive_path.stat().st_size > _MAX_ARCHIVE_BYTES:
        raise ProvenanceAuditError("provenance_audit_archive_size_limit")
    packages = _inventory(_read_json(audit_path))
    publishers = _allowlist(_read_json(allowlist_path))
    output_path = output_path.expanduser()
    if output_path.exists() or output_path.is_symlink():
        raise ProvenanceAuditError("provenance_audit_output_exists")
    if output_path.parent.is_symlink():
        raise ProvenanceAuditError("provenance_audit_output_parent_unsafe")

    own_client = client is None
    http = client or httpx.Client(
        timeout=httpx.Timeout(30.0, connect=10.0),
        follow_redirects=False,
        headers={
            "Accept": "application/json",
            "User-Agent": "MYAGENT-Diffusers-Provenance-Audit/1",
        },
    )
    try:
        try:
            with ZipFile(archive_path, "r") as archive:
                _validate_archive(archive, packages)
                results = [
                    _verify_one(
                        http, archive, package,
                        expected_repository=publishers.get(str(package["project"])),
                        verifier=verifier, timeout_seconds=timeout_seconds,
                    )
                    for package in packages
                ]
        except (BadZipFile, OSError, KeyError) as exc:
            raise ProvenanceAuditError("provenance_audit_archive_invalid") from exc
    finally:
        if own_client:
            http.close()

    counts: dict[str, int] = {}
    package_by_project = {str(item["project"]): item for item in packages}
    for result in results:
        package = package_by_project[str(result["project"])]
        # Bind every per-wheel result to the exact builder inventory tuple.
        result.update({
            "filename": package["filename"],
            "size_bytes": package["size_bytes"],
            "sha256": package["sha256"],
            "url": package["url"],
        })
        status = str(result["status"])
        counts[status] = counts.get(status, 0) + 1
    verified = counts.get("cryptographically_verified", 0)
    report = {
        "schema": "myagent.diffusers-pypi-provenance-audit.v1",
        "wheelhouse_archive_sha256": _sha256_file(archive_path),
        "wheelhouse_audit_sha256": _sha256_file(audit_path),
        "publisher_allowlist_sha256": _sha256_file(allowlist_path),
        "package_count": len(results),
        "cryptographically_verified_count": verified,
        "all_packages_cryptographically_verified": verified == len(results),
        "status_counts": dict(sorted(counts.items())),
        "publisher_identity_verified": False,
        "attestation_verification_is_review_evidence_only": True,
        "signed": False,
        "installable": False,
        "packages": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--wheelhouse-audit", required=True, type=Path)
    parser.add_argument("--publisher-allowlist", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--verifier", default="pypi-attestations")
    parser.add_argument("--timeout-seconds", type=int, default=120)
    args = parser.parse_args(argv)
    try:
        report = audit(
            args.archive, args.wheelhouse_audit, args.publisher_allowlist, args.output,
            verifier=args.verifier, timeout_seconds=args.timeout_seconds,
        )
    except (ProvenanceAuditError, OSError, ValueError, TypeError) as exc:
        print(f"Diffusers provenance audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": "provenance_audit_completed",
        "package_count": report["package_count"],
        "cryptographically_verified_count": report["cryptographically_verified_count"],
        "status_counts": report["status_counts"],
        "publisher_identity_verified": False,
        "signed": False,
        "installable": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
