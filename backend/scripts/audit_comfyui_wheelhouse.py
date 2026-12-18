"""Audit verified ComfyUI wheels for package SBOM and license metadata.

The audit is offline and never extracts, imports, installs, or executes wheels.
License metadata is reported for human review; it is not legal approval,
publisher authentication, native-library analysis, or installability evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import stat
import sys
import tempfile
from datetime import UTC, datetime
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from zipfile import (
    ZIP_BZIP2,
    ZIP_DEFLATED,
    ZIP_LZMA,
    ZIP_STORED,
    BadZipFile,
    ZipFile,
)

from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

MAX_JSON_BYTES = 32 * 1024 * 1024
MAX_PACKAGES = 128
MAX_WHEEL_BYTES = 2 * 1024 * 1024 * 1024
MAX_WHEELHOUSE_BYTES = 12 * 1024 * 1024 * 1024
MAX_WHEEL_ENTRIES = 100_000
MAX_TOTAL_ENTRIES = 250_000
MAX_UNPACKED_BYTES = 8 * 1024 * 1024 * 1024
MAX_MEMBER_BYTES = 2 * 1024 * 1024 * 1024
MAX_METADATA_BYTES = 1024 * 1024
MAX_LICENSE_FILES = 128
MAX_LICENSE_BYTES = 2 * 1024 * 1024
_SHA256 = frozenset("0123456789abcdef")
_SCHEMA = "myagent.comfyui-wheelhouse-supply-chain-audit.v1"
_LOCK_SCHEMA = "myagent.comfyui-canonical-runtime-lock.v1"
_EVIDENCE_SCHEMA = "myagent.comfyui-target-host-resolution-evidence.v1"
_WHEELHOUSE_SCHEMA = "myagent.comfyui-wheelhouse-acquisition.v1"
_COMPRESSION_METHODS = {ZIP_STORED, ZIP_DEFLATED, ZIP_BZIP2, ZIP_LZMA}


class ComfyUIWheelhouseAuditError(ValueError):
    """A ComfyUI wheelhouse failed bounded metadata/SBOM audit."""


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in _SHA256 for character in value)
    )


def _read_json(path: Path) -> dict:
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INPUT_INVALID") from exc
    with os.fdopen(descriptor, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_JSON_BYTES:
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INPUT_INVALID")
        try:
            raw = stream.read(MAX_JSON_BYTES + 1)
            if len(raw) > MAX_JSON_BYTES:
                raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INPUT_INVALID")
            value = json.loads(raw.decode("utf-8"))
        except ComfyUIWheelhouseAuditError:
            raise
        except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
            raise ComfyUIWheelhouseAuditError(
                "COMFYUI_WHEELHOUSE_INPUT_INVALID"
            ) from exc
    if not isinstance(value, dict):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INPUT_INVALID")
    return value


def _validate_fingerprint(
    value: dict, field: str, *, excluded: tuple[str, ...] = ()
) -> str:
    supplied = value.get(field)
    if not _is_sha256(supplied):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_FINGERPRINT_INVALID")
    payload = dict(value)
    payload.pop(field, None)
    for key in excluded:
        payload.pop(key, None)
    canonical = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    actual = hashlib.sha256(canonical).hexdigest()
    if not hmac.compare_digest(actual, supplied):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_FINGERPRINT_MISMATCH")
    return supplied


def _safe_wheel_member(info) -> str:
    name = info.filename
    components = name.split("/")
    if info.is_dir():
        if components[-1] != "":
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_MEMBER_UNSAFE")
        components = components[:-1]
    mode = info.external_attr >> 16
    file_type = stat.S_IFMT(mode)
    if (
        not name
        or "\\" in name
        or name.startswith("/")
        or any(part in {"", ".", ".."} for part in components)
        or (file_type not in {0, stat.S_IFREG, stat.S_IFDIR})
        or (info.is_dir() and file_type not in {0, stat.S_IFDIR})
        or (not info.is_dir() and file_type == stat.S_IFDIR)
        or info.flag_bits & 1
        or info.compress_type not in _COMPRESSION_METHODS
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_MEMBER_UNSAFE")
    return name


def _read_member_bounded(archive: ZipFile, info, limit: int) -> bytes:
    if info.file_size > limit:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_MEMBER_SIZE_LIMIT")
    chunks = []
    size = 0
    with archive.open(info, "r") as stream:
        while chunk := stream.read(min(64 * 1024, limit + 1 - size)):
            size += len(chunk)
            if size > limit or size > info.file_size:
                raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_MEMBER_SIZE_MISMATCH")
            chunks.append(chunk)
    if size != info.file_size:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_MEMBER_SIZE_MISMATCH")
    return b"".join(chunks)


def _license_candidates(archive: ZipFile, dist_info: str) -> list:
    candidates = []
    prefix = f"{dist_info}/"
    for info in archive.infolist():
        name = info.filename
        if info.is_dir() or not name.startswith(prefix):
            continue
        relative = name[len(prefix) :]
        if relative.startswith("licenses/") or (
            "/" not in relative
            and relative.upper().startswith(("LICENSE", "COPYING", "NOTICE"))
        ):
            candidates.append(info)
    if len(candidates) > MAX_LICENSE_FILES:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_LICENSE_FILE_COUNT_LIMIT")
    total = 0
    records = []
    for info in candidates:
        if info.file_size > MAX_LICENSE_BYTES:
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_LICENSE_FILE_SIZE_LIMIT")
        total += info.file_size
        if total > MAX_LICENSE_BYTES:
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_LICENSE_TOTAL_SIZE_LIMIT")
        content = _read_member_bounded(archive, info, MAX_LICENSE_BYTES)
        records.append(
            {
                "path": info.filename,
                "size_bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    return sorted(records, key=lambda item: item["path"])


def _inspect_wheel(path: Path, package: dict, evidence_package: dict) -> dict:
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_UNSAFE") from exc

    try:
        with os.fdopen(descriptor, "rb") as wheel_stream:
            file_info = os.fstat(wheel_stream.fileno())
            if (
                not stat.S_ISREG(file_info.st_mode)
                or not 1 <= file_info.st_size <= MAX_WHEEL_BYTES
            ):
                raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_SIZE_INVALID")
            wheel_hash = hashlib.sha256()
            while chunk := wheel_stream.read(1024 * 1024):
                wheel_hash.update(chunk)
            digest = wheel_hash.hexdigest()
            if file_info.st_size != package["size_bytes"] or not hmac.compare_digest(
                digest, package["sha256"]
            ):
                raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_LOCK_MISMATCH")

            wheel_stream.seek(0)
            with ZipFile(wheel_stream, "r") as archive:
                infos = archive.infolist()
                if not 1 <= len(infos) <= MAX_WHEEL_ENTRIES:
                    raise ComfyUIWheelhouseAuditError(
                        "COMFYUI_WHEEL_ENTRY_COUNT_INVALID"
                    )
                names = [_safe_wheel_member(info) for info in infos]
                if len(names) != len(set(names)):
                    raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_DUPLICATE_MEMBER")

                total_unpacked = 0
                for info in infos:
                    if info.file_size > MAX_MEMBER_BYTES:
                        raise ComfyUIWheelhouseAuditError(
                            "COMFYUI_WHEEL_MEMBER_SIZE_LIMIT"
                        )
                    total_unpacked += info.file_size
                    if total_unpacked > MAX_UNPACKED_BYTES:
                        raise ComfyUIWheelhouseAuditError(
                            "COMFYUI_WHEEL_UNPACKED_SIZE_LIMIT"
                        )

                metadata_infos = [
                    info
                    for info in infos
                    if len(info.filename.rstrip("/").split("/")) == 2
                    and info.filename.rstrip("/").split("/")[0].endswith(".dist-info")
                    and info.filename.rstrip("/").split("/")[1] == "METADATA"
                ]
                if (
                    len(metadata_infos) != 1
                    or metadata_infos[0].file_size > MAX_METADATA_BYTES
                ):
                    raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_METADATA_INVALID")
                metadata_bytes = _read_member_bounded(
                    archive, metadata_infos[0], MAX_METADATA_BYTES
                )
                metadata = BytesParser(policy=policy.default).parsebytes(metadata_bytes)
                if metadata.defects:
                    raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_METADATA_INVALID")

                project = package["project"]
                if (
                    canonicalize_name(metadata.get("Name", "")) != project
                    or str(Version(metadata.get("Version", ""))) != package["version"]
                    or metadata.get("Requires-Python")
                    != evidence_package.get("requires_python")
                    or sorted(metadata.get_all("Requires-Dist", []))
                    != sorted(evidence_package.get("requires_dist") or [])
                ):
                    raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_METADATA_MISMATCH")

                dist_info = metadata_infos[0].filename.rsplit("/", 1)[0]
                license_files = _license_candidates(archive, dist_info)
                license_metadata = {
                    "license": metadata.get("License"),
                    "license_expression": metadata.get("License-Expression"),
                    "license_classifiers": metadata.get_all("Classifier", []),
                    "license_file_declarations": metadata.get_all("License-File", []),
                }
                declared_files = license_metadata["license_file_declarations"]
                for declared in declared_files:
                    if not isinstance(declared, str) or not declared:
                        raise ComfyUIWheelhouseAuditError(
                            "COMFYUI_WHEEL_LICENSE_FILE_DECLARATION_MISMATCH"
                        )
                    declared_path = PurePosixPath(declared)
                    expected_path = f"{dist_info}/licenses/{declared}"
                    if (
                        declared_path.is_absolute()
                        or "\\" in declared
                        or any(part in {"", ".", ".."} for part in declared_path.parts)
                        or expected_path not in {item["path"] for item in license_files}
                    ):
                        raise ComfyUIWheelhouseAuditError(
                            "COMFYUI_WHEEL_LICENSE_FILE_DECLARATION_MISMATCH"
                        )

            wheel_stream.seek(0)
            final_hash = hashlib.sha256()
            while chunk := wheel_stream.read(1024 * 1024):
                final_hash.update(chunk)
            if not hmac.compare_digest(final_hash.hexdigest(), digest):
                raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_CHANGED_DURING_AUDIT")
    except ComfyUIWheelhouseAuditError:
        raise
    except (
        BadZipFile,
        OSError,
        RuntimeError,
        UnicodeError,
        EOFError,
        TypeError,
        ValueError,
    ) as exc:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEEL_ARCHIVE_INVALID") from exc

    return {
        "license_metadata": license_metadata,
        "license_files": license_files,
        "total_unpacked_bytes": total_unpacked,
        "entry_count": len(infos),
    }


def _validate_inputs(
    lock: dict, evidence: dict, audit: dict, manifest: dict
) -> tuple[list, dict]:
    lock_fingerprint = _validate_fingerprint(lock, "lock_fingerprint")
    evidence_fingerprint = _validate_fingerprint(evidence, "evidence_sha256")
    audit_fingerprint = _validate_fingerprint(audit, "audit_fingerprint")
    wheelhouse_fingerprint = _validate_fingerprint(
        manifest,
        "wheelhouse_fingerprint",
        excluded=("acquired_at", "elapsed_seconds"),
    )
    lock_packages = lock.get("packages")
    evidence_packages = evidence.get("packages")
    manifest_packages = manifest.get("packages")
    source = lock.get("source")
    if (
        lock.get("schema") != _LOCK_SCHEMA
        or lock.get("runtime_id") != "comfyui"
        or lock.get("profile") != "stable-pypi"
        or not isinstance(source, dict)
        or lock.get("input_evidence_sha256") != evidence_fingerprint
        or lock.get("input_audit_fingerprint") != audit_fingerprint
        or lock.get("input_wheelhouse_fingerprint") != wheelhouse_fingerprint
        or lock.get("publisher_identity_verified") is not False
        or lock.get("license_review_complete") is not False
        or lock.get("sbom_complete") is not False
        or lock.get("runtime_installable") is not False
        or evidence.get("schema") != _EVIDENCE_SCHEMA
        or evidence.get("runtime_id") != "comfyui"
        or evidence.get("source") != lock.get("source")
        or evidence.get("target") != lock.get("target")
        or evidence.get("profile") != lock.get("profile")
        or audit.get("schema") != "myagent.comfyui-resolution-closure-audit.v1"
        or audit.get("input_evidence_sha256") != evidence_fingerprint
        or audit.get("dependency_closure_complete") is not True
        or audit.get("runtime_installable") is not False
        or audit.get("root_packages") != lock.get("root_packages")
        or audit.get("dependency_edges") != lock.get("dependency_edges")
        or manifest.get("schema") != _WHEELHOUSE_SCHEMA
        or manifest.get("runtime_id") != "comfyui"
        or manifest.get("input_evidence_sha256") != evidence_fingerprint
        or manifest.get("input_audit_fingerprint") != audit_fingerprint
        or manifest.get("input_audit_fingerprint")
        != lock.get("input_audit_fingerprint")
        or manifest.get("target") != lock.get("target")
        or manifest.get("source_commit") != source.get("commit")
        or manifest.get("byte_verification_status")
        != "verified_against_pypi_release_metadata"
        or manifest.get("publisher_identity_verified") is not False
        or manifest.get("installable") is not False
        or not _is_sha256(lock.get("input_audit_fingerprint"))
        or not isinstance(lock_packages, list)
        or not isinstance(evidence_packages, list)
        or not isinstance(manifest_packages, list)
        or not 1 <= len(lock_packages) <= MAX_PACKAGES
        or len(evidence_packages) != len(lock_packages)
        or len(manifest_packages) != len(lock_packages)
        or lock.get("package_count") != len(lock_packages)
        or manifest.get("package_count") != lock.get("package_count")
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_BINDING_MISMATCH")
    if not _is_sha256(lock_fingerprint):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_FINGERPRINT_INVALID")

    if any(
        not isinstance(item, dict) or not isinstance(item.get("project"), str)
        for item in evidence_packages
    ) or any(
        not isinstance(item, dict) or not isinstance(item.get("filename"), str)
        for item in manifest_packages
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_PACKAGE_SET_INVALID")
    evidence_by_project = {item.get("project"): item for item in evidence_packages}
    manifest_by_filename = {item.get("filename"): item for item in manifest_packages}
    if (
        len(evidence_by_project) != len(evidence_packages)
        or len(manifest_by_filename) != len(manifest_packages)
        or None in evidence_by_project
        or None in manifest_by_filename
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_PACKAGE_SET_INVALID")

    seen = set()
    for package in lock_packages:
        if not isinstance(package, dict):
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_PACKAGE_INVALID")
        project = package.get("project")
        filename = package.get("filename")
        version = package.get("version")
        digest = package.get("sha256")
        size = package.get("size_bytes")
        if (
            not isinstance(project, str)
            or not isinstance(filename, str)
            or not isinstance(version, str)
            or "/" in filename
            or "\\" in filename
        ):
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_PACKAGE_INVALID")
        evidence_package = evidence_by_project.get(project)
        manifest_package = manifest_by_filename.get(filename)
        try:
            wheel_name, wheel_version, _build, _tags = parse_wheel_filename(filename)
        except (TypeError, ValueError) as exc:
            raise ComfyUIWheelhouseAuditError(
                "COMFYUI_WHEELHOUSE_PACKAGE_INVALID"
            ) from exc
        if (
            project in seen
            or canonicalize_name(project) != project
            or not _is_sha256(digest)
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= MAX_WHEEL_BYTES
            or canonicalize_name(str(wheel_name)) != project
            or str(wheel_version) != version
            or evidence_package is None
            or evidence_package.get("filename") != filename
            or evidence_package.get("version") != version
            or evidence_package.get("sha256") != digest
            or evidence_package.get("url") != package.get("url")
            or manifest_package is None
            or manifest_package.get("project") != project
            or manifest_package.get("version") != version
            or manifest_package.get("filename") != filename
            or manifest_package.get("size_bytes") != size
            or manifest_package.get("expected_sha256") != digest
            or manifest_package.get("actual_sha256") != digest
            or manifest_package.get("digest_match") is not True
            or manifest_package.get("digest_source")
            != "pypi_release_metadata_cross_checked"
        ):
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_PACKAGE_INVALID")
        seen.add(project)

    edges = lock.get("dependency_edges")
    roots = lock.get("root_packages")
    if (
        not isinstance(edges, list)
        or not isinstance(roots, list)
        or any(not isinstance(root, str) or root not in seen for root in roots)
        or roots != sorted(set(roots))
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_DEPENDENCY_GRAPH_INVALID")
    seen_edges = set()
    for edge in edges:
        if (
            not isinstance(edge, dict)
            or not isinstance(edge.get("from"), str)
            or not isinstance(edge.get("to"), str)
            or edge.get("from") not in seen
            or edge.get("to") not in seen
            or (edge["from"], edge["to"]) in seen_edges
        ):
            raise ComfyUIWheelhouseAuditError(
                "COMFYUI_WHEELHOUSE_DEPENDENCY_GRAPH_INVALID"
            )
        seen_edges.add((edge["from"], edge["to"]))
    if edges != sorted(edges, key=lambda item: (item["from"], item["to"])):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_DEPENDENCY_GRAPH_INVALID")
    total_size = sum(package["size_bytes"] for package in lock_packages)
    if total_size != manifest.get("total_size_bytes") or total_size != lock.get(
        "total_size_bytes"
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_SIZE_MISMATCH")
    return lock_packages, evidence_by_project


def audit_comfyui_wheelhouse(
    lock_path: str | os.PathLike[str],
    evidence_path: str | os.PathLike[str],
    audit_path: str | os.PathLike[str],
    wheelhouse_path: str | os.PathLike[str],
    output_dir: str | os.PathLike[str],
) -> dict:
    """Verify locked wheel bytes and write a package-level SPDX/license report."""
    lock = _read_json(Path(lock_path))
    evidence = _read_json(Path(evidence_path))
    audit = _read_json(Path(audit_path))
    wheelhouse = Path(wheelhouse_path)
    output = Path(output_dir)
    if wheelhouse.is_symlink() or not wheelhouse.is_dir():
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_DIRECTORY_INVALID")
    manifest_path = wheelhouse / "wheelhouse-verification.json"
    manifest = _read_json(manifest_path)
    packages, evidence_by_project = _validate_inputs(lock, evidence, audit, manifest)

    if not (wheelhouse / "wheels").is_dir() or (wheelhouse / "wheels").is_symlink():
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_DIRECTORY_INVALID")
    try:
        wheelhouse_entries = {item.name for item in wheelhouse.iterdir()}
    except OSError as exc:
        raise ComfyUIWheelhouseAuditError(
            "COMFYUI_WHEELHOUSE_DIRECTORY_INVALID"
        ) from exc
    if wheelhouse_entries != {"wheels", "wheelhouse-verification.json"}:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INVENTORY_MISMATCH")
    wheel_dir = wheelhouse / "wheels"
    try:
        entries = list(wheel_dir.iterdir())
    except OSError as exc:
        raise ComfyUIWheelhouseAuditError(
            "COMFYUI_WHEELHOUSE_DIRECTORY_INVALID"
        ) from exc
    expected_names = {item["filename"] for item in packages}
    if (
        len(entries) != len(expected_names)
        or {item.name for item in entries} != expected_names
        or any(item.is_symlink() or not item.is_file() for item in entries)
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_INVENTORY_MISMATCH")
    total_wheel_bytes = sum(item["size_bytes"] for item in packages)
    if total_wheel_bytes > MAX_WHEELHOUSE_BYTES:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_SIZE_LIMIT")

    sorted_packages = sorted(packages, key=lambda item: item["project"])
    inspected = {}
    total_unpacked = 0
    total_entries = 0
    for package in sorted_packages:
        details = _inspect_wheel(
            wheel_dir / package["filename"],
            package,
            evidence_by_project[package["project"]],
        )
        inspected[package["project"]] = details
        total_unpacked += details["total_unpacked_bytes"]
        total_entries += details["entry_count"]
        if total_unpacked > MAX_UNPACKED_BYTES:
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_UNPACKED_SIZE_LIMIT")
        if total_entries > MAX_TOTAL_ENTRIES:
            raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_ENTRY_COUNT_LIMIT")

    spdx_packages = []
    package_spdx_ids = {}
    for index, package in enumerate(sorted_packages, start=1):
        project = package["project"]
        spdx_id = f"SPDXRef-Package-{index}"
        package_spdx_ids[project] = spdx_id
        detail = inspected[project]
        comment = json.dumps(
            {
                "wheel_filename": package["filename"],
                "wheel_sha256": package["sha256"],
                "wheel_size_bytes": package["size_bytes"],
                "source_url": package["url"],
                "license_metadata": detail["license_metadata"],
                "license_files": detail["license_files"],
                "license_review_complete": False,
                "publisher_identity_verified": False,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        spdx_packages.append(
            {
                "name": project,
                "SPDXID": spdx_id,
                "versionInfo": package["version"],
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "licenseInfoInFiles": ["NOASSERTION"],
                "copyrightText": "NOASSERTION",
                "checksums": [
                    {"algorithm": "SHA256", "checksumValue": package["sha256"]}
                ],
                "externalRefs": [
                    {
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl",
                        "referenceLocator": (
                            f"pkg:pypi/{quote(project, safe='.-_')}@"
                            f"{quote(package['version'], safe='.-_')}"
                        ),
                    }
                ],
                "comment": comment,
            }
        )

    relationships = [
        {
            "spdxElementId": "SPDXRef-DOCUMENT",
            "relationshipType": "DESCRIBES",
            "relatedSpdxElement": package_spdx_ids[item["project"]],
        }
        for item in sorted_packages
    ]
    relationships.extend(
        {
            "spdxElementId": package_spdx_ids[edge["from"]],
            "relationshipType": "DEPENDS_ON",
            "relatedSpdxElement": package_spdx_ids[edge["to"]],
        }
        for edge in sorted(
            lock["dependency_edges"], key=lambda item: (item["from"], item["to"])
        )
    )
    created = (
        datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )
    sbom = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "MYAGENT ComfyUI verified wheelhouse package inventory",
        "documentNamespace": (
            "https://spdx.org/spdxdocs/myagent-comfyui-" + lock["lock_fingerprint"]
        ),
        "creationInfo": {
            "creators": ["Tool: MYAGENT-ComfyUI-Wheelhouse-Audit"],
            "created": created,
        },
        "packages": spdx_packages,
        "relationships": relationships,
    }
    report = {
        "schema": _SCHEMA,
        "runtime_id": "comfyui",
        "source": lock["source"],
        "target": lock["target"],
        "lock_fingerprint": lock["lock_fingerprint"],
        "wheelhouse_fingerprint": lock["input_wheelhouse_fingerprint"],
        "package_count": len(spdx_packages),
        "dependency_relationship_count": len(lock["dependency_edges"]),
        "package_inventory_complete": True,
        "license_metadata_inventory_complete": True,
        "sbom_file": "comfyui-wheelhouse.spdx.json",
        "sbom_complete": False,
        "declared_unpacked_wheel_bytes": total_unpacked,
        "license_review_status": "manual_review_required",
        "license_review_complete": False,
        "native_binary_review_status": "not_performed",
        "publisher_identity_verified": False,
        "offline_install_tested": False,
        "runtime_installable": False,
    }

    if (
        output.exists()
        or output.is_symlink()
        or output.parent.is_symlink()
        or not output.parent.is_dir()
    ):
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_OUTPUT_PATH_INVALID")
    try:
        with tempfile.TemporaryDirectory(
            prefix=f".{output.name}.", dir=output.parent
        ) as temporary:
            staging = Path(temporary)
            for name, value in (
                ("comfyui-wheelhouse.spdx.json", sbom),
                ("comfyui-wheelhouse-audit.json", report),
            ):
                path = staging / name
                with path.open("x", encoding="utf-8") as stream:
                    json.dump(value, stream, sort_keys=True, indent=2)
                    stream.write("\n")
                    stream.flush()
                    os.fsync(stream.fileno())
            os.rename(staging, output)
    except FileExistsError as exc:
        raise ComfyUIWheelhouseAuditError(
            "COMFYUI_WHEELHOUSE_OUTPUT_ALREADY_EXISTS"
        ) from exc
    except OSError as exc:
        raise ComfyUIWheelhouseAuditError("COMFYUI_WHEELHOUSE_OUTPUT_FAILED") from exc
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = audit_comfyui_wheelhouse(
            args.lock, args.evidence, args.audit, args.wheelhouse, args.output_dir
        )
    except ComfyUIWheelhouseAuditError as exc:
        print(f"ComfyUI wheelhouse audit rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
