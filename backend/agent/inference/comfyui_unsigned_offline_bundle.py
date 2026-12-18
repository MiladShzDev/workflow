"""Strict verifier for unsigned, portable ComfyUI offline bundles.

The manifest is untrusted input. Digests establish byte integrity relative to that
manifest only; this module does not authenticate a publisher or authorize install.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_MAX_ARCHIVE_BYTES = 12 * 1024**3
_MAX_MANIFEST_BYTES = 2 * 1024 * 1024
_MAX_ARTIFACTS = 128
_MAX_EXPANDED_BYTES = 16 * 1024**3
_MAX_COMPRESSION_RATIO = 200
_CHUNK_BYTES = 1024 * 1024
_TARGET = {"os": "darwin", "architecture": "arm64", "accelerator": "metal", "abi": "macos-arm64"}
_TOP_KEYS = {
    "schema_version", "runtime_id", "upstream_repository", "upstream_version",
    "upstream_commit", "target", "python_abi", "entrypoint", "artifacts",
}
_ARTIFACT_KEYS = {
    "path", "kind", "package_name", "package_version", "size_bytes", "sha256",
}


class ComfyUIUnsignedBundleError(ValueError):
    """An unsigned ComfyUI bundle failed strict validation."""


@dataclass(frozen=True, slots=True)
class VerifiedComfyUIUnsignedBundle:
    archive_path: Path
    archive_sha256: str
    archive_size_bytes: int
    bundle_fingerprint: str
    manifest: dict[str, Any]
    artifact_members: tuple[tuple[str, str, int], ...]
    publisher_identity_verified: bool = False
    signed_candidate_bound: bool = False


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ComfyUIUnsignedBundleError("comfyui_bundle_duplicate_json_key")
        result[key] = value
    return result


def _read_manifest(raw: bytes) -> dict[str, Any]:
    if not raw or len(raw) > _MAX_MANIFEST_BYTES:
        raise ComfyUIUnsignedBundleError("comfyui_bundle_manifest_size_invalid")
    try:
        value = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _v: (_ for _ in ()).throw(ValueError("constant")),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        if isinstance(exc, ComfyUIUnsignedBundleError):
            raise
        raise ComfyUIUnsignedBundleError("comfyui_bundle_manifest_invalid") from exc
    if not isinstance(value, dict) or set(value) != _TOP_KEYS:
        raise ComfyUIUnsignedBundleError("comfyui_bundle_manifest_schema_invalid")
    if (
        type(value["schema_version"]) is not int or value["schema_version"] != 1
        or value["runtime_id"] != "comfyui"
        or not isinstance(value["upstream_repository"], str)
        or value["upstream_repository"] != "comfyanonymous/ComfyUI"
        or not isinstance(value["upstream_version"], str)
        or not value["upstream_version"]
        or not isinstance(value["upstream_commit"], str)
        or not _COMMIT.fullmatch(value["upstream_commit"])
        or value["target"] != _TARGET
        or value["python_abi"] != "cp313"
        or value["entrypoint"] != "main.py"
        or not isinstance(value["artifacts"], list)
        or not 1 <= len(value["artifacts"]) <= _MAX_ARTIFACTS
    ):
        raise ComfyUIUnsignedBundleError("comfyui_bundle_manifest_identity_invalid")
    seen: set[str] = set()
    total = 0
    for item in value["artifacts"]:
        if not isinstance(item, dict) or set(item) != _ARTIFACT_KEYS:
            raise ComfyUIUnsignedBundleError("comfyui_bundle_artifact_schema_invalid")
        path = item["path"]
        if (
            not isinstance(path, str)
            or not path.startswith("artifacts/")
            or path.startswith("/")
            or "\\" in path
            or any(part in {"", ".", ".."} for part in path.split("/"))
            or path in seen
            or not isinstance(item["kind"], str)\n            or item["kind"] not in {"wheel", "source"}
            or not isinstance(item["package_name"], str)
            or not item["package_name"]
            or not isinstance(item["package_version"], str)
            or not item["package_version"]
            or type(item["size_bytes"]) is not int
            or not 1 <= item["size_bytes"] <= _MAX_ARCHIVE_BYTES
            or not isinstance(item["sha256"], str)
            or not _DIGEST.fullmatch(item["sha256"])
        ):
            raise ComfyUIUnsignedBundleError("comfyui_bundle_artifact_identity_invalid")
        seen.add(path)
        total += item["size_bytes"]
        if total > _MAX_EXPANDED_BYTES:
            raise ComfyUIUnsignedBundleError("comfyui_bundle_expanded_size_exceeded")
    return value


def verify_comfyui_unsigned_offline_bundle(
    archive_path: str | os.PathLike[str],
    *,
    expected_archive_sha256: str,
) -> VerifiedComfyUIUnsignedBundle:
    """Verify the exact ZIP inventory and all bytes without extracting anything."""
    path = Path(archive_path)
    if (
        not path.is_absolute()
        or not isinstance(expected_archive_sha256, str)
        or not _DIGEST.fullmatch(expected_archive_sha256)
        or path.is_symlink()
    ):
        raise ComfyUIUnsignedBundleError("comfyui_bundle_request_invalid")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_unavailable") from exc
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or not 1 <= before.st_size <= _MAX_ARCHIVE_BYTES:
            raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_invalid")
        digest = hashlib.sha256()
        offset = 0
        while offset < before.st_size:
            chunk = os.pread(fd, min(_CHUNK_BYTES, before.st_size - offset), offset)
            if not chunk:
                raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_read_failed")
            digest.update(chunk)
            offset += len(chunk)
        archive_sha = digest.hexdigest()
        if archive_sha != expected_archive_sha256:
            raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_digest_mismatch")
        with os.fdopen(os.dup(fd), "rb") as source, zipfile.ZipFile(source) as archive:
            infos = archive.infolist()
            if not 2 <= len(infos) <= _MAX_ARTIFACTS + 1:
                raise ComfyUIUnsignedBundleError("comfyui_bundle_member_count_invalid")
            members: dict[str, zipfile.ZipInfo] = {}
            expanded = 0
            for info in infos:
                name = info.filename
                mode = (info.external_attr >> 16) & 0xFFFF
                if (
                    not name or "\\x00" in name or name.endswith("/") or name.startswith("/")
                    or "\\" in name or any(p in {"", ".", ".."} for p in name.split("/"))
                    or info.is_dir() or info.flag_bits & (0x1 | 0x40)
                    or info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
                    or stat.S_IFMT(mode) not in {0, stat.S_IFREG}
                    or name in members or info.file_size < 0
                    or info.file_size > _MAX_ARCHIVE_BYTES
                    or (info.file_size and info.compress_size == 0)
                    or (info.compress_size and info.file_size / info.compress_size > _MAX_COMPRESSION_RATIO)
                ):
                    raise ComfyUIUnsignedBundleError("comfyui_bundle_zip_member_invalid")
                members[name] = info
                expanded += info.file_size
                if expanded > _MAX_EXPANDED_BYTES:
                    raise ComfyUIUnsignedBundleError("comfyui_bundle_expanded_size_exceeded")
            manifest_info = members.get("manifest.json")
            if manifest_info is None:
                raise ComfyUIUnsignedBundleError("comfyui_bundle_manifest_missing")
            with archive.open(manifest_info, "r") as stream:
                manifest = _read_manifest(stream.read(_MAX_MANIFEST_BYTES + 1))
            expected = {"manifest.json", *(item["path"] for item in manifest["artifacts"])}
            if set(members) != expected:
                raise ComfyUIUnsignedBundleError("comfyui_bundle_inventory_mismatch")
            artifact_members: list[tuple[str, str, int]] = []
            canonical_inventory = []
            for item in sorted(manifest["artifacts"], key=lambda entry: entry["path"]):
                info = members[item["path"]]
                if info.file_size != item["size_bytes"]:
                    raise ComfyUIUnsignedBundleError("comfyui_bundle_artifact_size_mismatch")
                actual = hashlib.sha256()
                received = 0
                with archive.open(info, "r") as stream:
                    while chunk := stream.read(_CHUNK_BYTES):
                        received += len(chunk)
                        if received > item["size_bytes"]:
                            raise ComfyUIUnsignedBundleError("comfyui_bundle_artifact_size_mismatch")
                        actual.update(chunk)
                if received != item["size_bytes"] or actual.hexdigest() != item["sha256"]:
                    raise ComfyUIUnsignedBundleError("comfyui_bundle_artifact_digest_mismatch")
                artifact_members.append((item["sha256"], item["path"], item["size_bytes"]))
                canonical_inventory.append(item)
        after = os.fstat(fd)
        if (
            before.st_dev != after.st_dev or before.st_ino != after.st_ino
            or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns
            or before.st_ctime_ns != after.st_ctime_ns
        ):
            raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_changed")
        canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        fingerprint = hashlib.sha256(
            b"MYAGENT-COMFYUI-UNSIGNED-BUNDLE-v1\0" + canonical + b"\0"
            + json.dumps(canonical_inventory, sort_keys=True, separators=(",", ":")).encode("ascii")
            + b"\0" + bytes.fromhex(archive_sha)
        ).hexdigest()
        return VerifiedComfyUIUnsignedBundle(
            archive_path=path,
            archive_sha256=archive_sha,
            archive_size_bytes=before.st_size,
            bundle_fingerprint=fingerprint,
            manifest=manifest,
            artifact_members=tuple(artifact_members),
        )
    except ComfyUIUnsignedBundleError:
        raise
    except (OSError, RuntimeError, zipfile.BadZipFile, ValueError, KeyError) as exc:
        raise ComfyUIUnsignedBundleError("comfyui_bundle_archive_invalid") from exc
    finally:
        os.close(fd)
