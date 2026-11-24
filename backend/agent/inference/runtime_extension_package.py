"""Bounded ZIP container for a user-selected signed Runtime Extension package."""
from __future__ import annotations

import io
import json
import stat
import struct
import zipfile
import zlib
from dataclasses import dataclass
from typing import Any

from agent.inference.runtime_extension_host import (
    MAX_EXTENSION_MANIFEST_BYTES,
    MAX_EXTENSION_MODULE_BYTES,
    RuntimeExtensionError,
)

MAX_EXTENSION_ARCHIVE_BYTES = 65 * 1024 * 1024
MAX_SIGNATURE_BYTES = 16 * 1024
_REQUIRED_FILES = frozenset({"manifest.json", "signature.json", "module.wasm"})


@dataclass(frozen=True, slots=True)
class RuntimeExtensionPackage:
    manifest_payload: bytes
    signature_envelope: dict[str, Any]
    module: bytes


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeExtensionError("extension_package_duplicate_json_key")
        result[key] = value
    return result


def _read_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> bytes:
    if info.file_size < 1 or info.file_size > limit:
        raise RuntimeExtensionError("extension_package_member_size_invalid")
    if info.flag_bits & 0x1:
        raise RuntimeExtensionError("extension_package_encryption_forbidden")
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise RuntimeExtensionError("extension_package_compression_unsupported")
    if info.compress_size == 0 or info.file_size > info.compress_size * 100:
        raise RuntimeExtensionError("extension_package_compression_ratio_invalid")
    mode = (info.external_attr >> 16) & 0xFFFF
    file_type = stat.S_IFMT(mode)
    if file_type not in (0, stat.S_IFREG):
        raise RuntimeExtensionError("extension_package_special_file_forbidden")
    try:
        with archive.open(info, "r") as stream:
            content = stream.read(limit + 1)
    except (OSError, RuntimeError, zipfile.BadZipFile, EOFError, zlib.error) as exc:
        raise RuntimeExtensionError("extension_package_member_unreadable") from exc
    if len(content) != info.file_size or len(content) > limit:
        raise RuntimeExtensionError("extension_package_member_size_mismatch")
    return content


def _validate_end_of_central_directory(payload: bytes) -> None:
    signature = b"PK\x05\x06"
    start = max(0, len(payload) - 65_557)
    offset = payload.rfind(signature, start)
    fields = None
    while offset >= start:
        if offset + 22 <= len(payload):
            candidate = struct.unpack_from("<4s4H2LH", payload, offset)
            if offset + 22 + candidate[-1] == len(payload):
                fields = candidate
                break
        offset = payload.rfind(signature, start, offset)
    if fields is None:
        raise RuntimeExtensionError("extension_package_directory_invalid")
    _, disk, central_disk, disk_entries, total_entries, directory_size, directory_offset, _comment = fields
    if (
        disk != 0
        or central_disk != 0
        or disk_entries != 3
        or total_entries != 3
        or (offset >= 20 and payload[offset - 20:offset - 16] == b"PK\x06\x07")
        or directory_size > 128 * 1024
        or directory_offset + directory_size != offset
        or total_entries == 0xFFFF
        or directory_size == 0xFFFFFFFF
        or directory_offset == 0xFFFFFFFF
    ):
        raise RuntimeExtensionError("extension_package_directory_invalid")


def parse_runtime_extension_package(payload: bytes) -> RuntimeExtensionPackage:
    if (
        not isinstance(payload, bytes)
        or not payload
        or len(payload) > MAX_EXTENSION_ARCHIVE_BYTES
    ):
        raise RuntimeExtensionError("extension_package_archive_size_invalid")
    _validate_end_of_central_directory(payload)
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload), mode="r")
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        raise RuntimeExtensionError("extension_package_archive_invalid") from exc
    with archive:
        infos = archive.infolist()
        names = [item.filename for item in infos]
        if (
            len(infos) != 3
            or len(set(names)) != 3
            or set(names) != _REQUIRED_FILES
            or any(
                "/" in name or "\\" in name or "\\x00" in name or name in (".", "..")
                for name in names
            )
            or any(item.is_dir() for item in infos)
        ):
            raise RuntimeExtensionError("extension_package_layout_invalid")
        by_name = {item.filename: item for item in infos}
        manifest = _read_member(
            archive, by_name["manifest.json"], MAX_EXTENSION_MANIFEST_BYTES
        )
        signature_raw = _read_member(
            archive, by_name["signature.json"], MAX_SIGNATURE_BYTES
        )
        module = _read_member(
            archive, by_name["module.wasm"], MAX_EXTENSION_MODULE_BYTES
        )
    try:
        signature = json.loads(
            signature_raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeExtensionError("extension_package_signature_nonfinite_number")
            ),
        )
    except RuntimeExtensionError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise RuntimeExtensionError("extension_package_signature_json_invalid") from exc
    if not isinstance(signature, dict):
        raise RuntimeExtensionError("extension_package_signature_schema_invalid")
    return RuntimeExtensionPackage(
        manifest_payload=manifest,
        signature_envelope=signature,
        module=module,
    )
