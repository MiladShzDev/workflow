"""Build a deterministic, byte-verified ComfyUI dependency lock from quarantine.

This module does not resolve dependencies, access the network, extract wheels,
install packages, authenticate publishers, or make a Runtime installable.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import stat
import sys
from pathlib import Path

from packaging.utils import parse_wheel_filename

from scripts.audit_comfyui_macos_resolution import audit_evidence

MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_PACKAGES = 128
MAX_WHEELHOUSE_BYTES = 12 * 1024 * 1024 * 1024
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_WHEELHOUSE_SCHEMA = "myagent.comfyui-wheelhouse-acquisition.v1"
_LOCK_SCHEMA = "myagent.comfyui-canonical-runtime-lock.v1"


class ComfyUICanonicalLockError(RuntimeError):
    """A canonical ComfyUI lock could not be safely produced."""


def _canonical_digest(\n    value: dict, field: str, *, excluded_fields: tuple[str, ...] = ()\n) -> str:
    supplied = value.get(field)
    if not isinstance(supplied, str) or not _SHA256.fullmatch(supplied):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_FINGERPRINT_INVALID")
    payload = dict(value)
    payload.pop(field, None)
    for excluded in excluded_fields:
        payload.pop(excluded, None)
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    actual = hashlib.sha256(encoded).hexdigest()
    if not hmac.compare_digest(actual, supplied):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_FINGERPRINT_MISMATCH")
    return supplied


def _read_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_INPUT_FILE_INVALID")
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_INPUT_BYTES:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_INPUT_FILE_INVALID")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_INPUT_FILE_INVALID") from exc
    if not isinstance(value, dict):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_INPUT_FILE_INVALID")
    return value


def _hash_file(path: Path) -> tuple[int, str]:
    if path.is_symlink():
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_UNSAFE")
    try:
        metadata = path.lstat()
    except OSError as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_MISSING") from exc
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size <= 0:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_UNSAFE")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return metadata.st_size, digest.hexdigest()


def build_canonical_lock(
    evidence_path: str | os.PathLike[str],
    audit_path: str | os.PathLike[str],
    wheelhouse_path: str | os.PathLike[str],
    output_path: str | os.PathLike[str],
) -> dict:
    """Verify every quarantined wheel and write a deterministic lock atomically."""
    evidence_file = Path(evidence_path).expanduser()
    audit_file = Path(audit_path).expanduser()
    wheelhouse = Path(wheelhouse_path).expanduser()
    output = Path(output_path).expanduser()

    evidence = _read_json(evidence_file)
    supplied_audit = _read_json(audit_file)
    manifest_path = wheelhouse / "wheelhouse-verification.json"
    manifest = _read_json(manifest_path)

    try:
        actual_audit = audit_evidence(evidence)
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_CLOSURE_AUDIT_FAILED") from exc

    supplied_audit_fingerprint = _canonical_digest(
        supplied_audit, "audit_fingerprint"
    )
    audit_fields = (
        "schema",
        "input_evidence_sha256",
        "package_count",
        "root_packages",
        "dependency_edges",
        "dependency_closure_complete",
        "wheel_bytes_downloaded_and_verified",
        "runtime_installable",
    )
    if (
        any(supplied_audit.get(key) != actual_audit.get(key) for key in audit_fields)
        or supplied_audit_fingerprint != actual_audit.get("audit_fingerprint")
        or supplied_audit.get("dependency_closure_complete") is not True
        or supplied_audit.get("runtime_installable") is not False
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_AUDIT_EVIDENCE_MISMATCH")

    if (
        evidence.get("schema") != "myagent.comfyui-target-host-resolution-evidence.v1"
        or evidence.get("runtime_id") != "comfyui"
        or evidence.get("profile") != "stable-pypi"
        or evidence.get("wheel_bytes_downloaded_and_verified") is not False
        or evidence.get("runtime_installable") is not False
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_RESOLUTION_EVIDENCE_INVALID")
    packages = evidence.get("packages")
    if (
        not isinstance(packages, list)
        or not 1 <= len(packages) <= MAX_PACKAGES
        or evidence.get("package_count") != len(packages)
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_PACKAGE_COUNT_INVALID")

    manifest_fingerprint = _canonical_digest(\n        manifest,\n        "wheelhouse_fingerprint",\n        excluded_fields=("acquired_at", "elapsed_seconds"),\n    )
    if (
        manifest.get("schema") != _WHEELHOUSE_SCHEMA
        or manifest.get("runtime_id") != "comfyui"
        or manifest.get("input_evidence_sha256") != evidence.get("evidence_sha256")
        or manifest.get("input_audit_fingerprint") != supplied_audit_fingerprint
        or manifest.get("source_commit") != evidence.get("source", {}).get("commit")
        or manifest.get("target") != evidence.get("target")
        or manifest.get("package_count") != len(packages)
        or manifest.get("byte_verification_status")
        != "verified_against_pypi_release_metadata"
        or manifest.get("publisher_identity_verified") is not False
        or manifest.get("installable") is not False
        or manifest.get("trust_status") != "pypi_release_metadata_only"
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEELHOUSE_BINDING_MISMATCH")

    manifest_packages = manifest.get("packages")
    if not isinstance(manifest_packages, list) or len(manifest_packages) != len(
        packages
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_INVENTORY_MISMATCH")
    verified_by_name = {}
    for item in manifest_packages:
        if not isinstance(item, dict):
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_INVENTORY_MISMATCH")
        filename = item.get("filename")
        if (
            not isinstance(filename, str)
            or not filename.endswith(".whl")
            or "/" in filename
            or "\\" in filename
            or filename in verified_by_name
            or item.get("digest_match") is not True
            or item.get("digest_source") != "pypi_release_metadata_cross_checked"
            or item.get("expected_sha256") != item.get("actual_sha256")
            or not isinstance(item.get("size_bytes"), int)
            or isinstance(item.get("size_bytes"), bool)
            or item["size_bytes"] <= 0
            or not isinstance(item.get("actual_sha256"), str)
            or not _SHA256.fullmatch(item["actual_sha256"])
        ):
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_INVENTORY_MISMATCH")
        verified_by_name[filename] = item

    wheel_dir = wheelhouse / "wheels"
    if wheel_dir.is_symlink() or not wheel_dir.is_dir():
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_DIRECTORY_INVALID")
    expected_names = {item.get("filename") for item in packages}
    try:
        actual_entries = list(wheel_dir.iterdir())
    except OSError as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_DIRECTORY_INVALID") from exc
    if (
        {entry.name for entry in actual_entries} != expected_names
        or any(entry.is_symlink() or not entry.is_file() for entry in actual_entries)
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_INVENTORY_MISMATCH")

    if any(
        not isinstance(item, dict) or not isinstance(item.get("project"), str)
        for item in packages
    ):
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_PACKAGE_INVALID")
    locked_packages = []
    total_bytes = 0
    for package in sorted(packages, key=lambda item: item["project"]):
        filename = package.get("filename")
        acquired = verified_by_name.get(filename)
        if (
            acquired is None
            or acquired.get("project") != package.get("project")
            or acquired.get("version") != package.get("version")
            or acquired.get("expected_sha256") != package.get("sha256")
        ):
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_BINDING_MISMATCH")
        size, digest = _hash_file(wheel_dir / filename)
        if (
            size != acquired["size_bytes"]
            or not hmac.compare_digest(digest, acquired["actual_sha256"])
            or digest != package.get("sha256")
        ):
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_BYTES_MISMATCH")
        try:
            wheel_project, wheel_version, _build, wheel_tags = parse_wheel_filename(
                filename
            )
        except (TypeError, ValueError) as exc:
            raise ComfyUICanonicalLockError(
                "COMFYUI_LOCK_WHEEL_FILENAME_INVALID"
            ) from exc
        if (
            str(wheel_project).replace("_", "-").lower()
            != package["project"].replace("_", "-").lower()
            or str(wheel_version) != package["version"]
            or not wheel_tags
        ):
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEEL_FILENAME_INVALID")
        total_bytes += size
        if total_bytes > MAX_WHEELHOUSE_BYTES:
            raise ComfyUICanonicalLockError("COMFYUI_LOCK_WHEELHOUSE_SIZE_LIMIT")
        locked_packages.append(
            {
                "project": package["project"],
                "version": package["version"],
                "filename": filename,
                "url": package["url"],
                "size_bytes": size,
                "sha256": digest,
                "wheel_tags": sorted(str(tag) for tag in wheel_tags),
            }
        )

    lock = {
        "schema": _LOCK_SCHEMA,
        "runtime_id": "comfyui",
        "source": evidence["source"],
        "target": evidence["target"],
        "profile": evidence["profile"],
        "requirements_sha256": actual_audit["requirements_sha256"],
        "root_packages": actual_audit["root_packages"],
        "dependency_edges": actual_audit["dependency_edges"],
        "packages": locked_packages,
        "package_count": len(locked_packages),
        "total_size_bytes": total_bytes,
        "input_evidence_sha256": evidence["evidence_sha256"],
        "input_audit_fingerprint": supplied_audit_fingerprint,
        "input_wheelhouse_fingerprint": manifest_fingerprint,
        "artifact_integrity": "wheel_bytes_verified_against_pypi_release_metadata",
        "publisher_identity_verified": False,
        "license_review_complete": False,
        "sbom_complete": False,
        "offline_install_tested": False,
        "runtime_installable": False,
    }
    canonical = json.dumps(
        lock, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    lock["lock_fingerprint"] = hashlib.sha256(canonical).hexdigest()

    if output.exists() or output.is_symlink():
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_OUTPUT_ALREADY_EXISTS")
    parent = output.parent
    if not parent.is_dir() or parent.is_symlink():
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_OUTPUT_DIRECTORY_INVALID")
    temporary = parent / f".{output.name}.{lock['lock_fingerprint']}.tmp"
    descriptor = None
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            descriptor = None
            json.dump(lock, stream, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, output)
        temporary.unlink()
        directory_fd = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except FileExistsError as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_OUTPUT_ALREADY_EXISTS") from exc
    except OSError as exc:
        raise ComfyUICanonicalLockError("COMFYUI_LOCK_WRITE_FAILED") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
    return lock


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = build_canonical_lock(
            args.evidence, args.audit, args.wheelhouse, args.output
        )
    except ComfyUICanonicalLockError as exc:
        print(f"ComfyUI canonical lock rejected: {exc}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "status": "canonical_lock_created_integrity_only",
                "lock_fingerprint": result["lock_fingerprint"],
                "package_count": result["package_count"],
                "total_size_bytes": result["total_size_bytes"],
                "publisher_identity_verified": False,
                "runtime_installable": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
