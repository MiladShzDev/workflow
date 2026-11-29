#!/usr/bin/env python3
"""Inspect a reviewed llama.cpp runtime archive without extracting or executing it.

The report supplies measured size/digest/archive metadata for a manifest draft.
It is not a provenance verifier and never marks an artifact trusted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
import tarfile
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile


class ArtifactInspectionError(ValueError):
    """An artifact archive is malformed or violates release packaging policy."""


def _safe_member_name(name: str) -> str:
    if not isinstance(name, str) or not name or "\\" in name or name.startswith("/"):
        raise ArtifactInspectionError("unsafe_archive_member_path")
    path = PurePosixPath(name)
    if any(part in ("", ".", "..") for part in name.rstrip("/").split("/")):
        raise ArtifactInspectionError("unsafe_archive_member_path")
    if path.is_absolute() or (path.parts and ":" in path.parts[0]):
        raise ArtifactInspectionError("unsafe_archive_member_path")
    return name.rstrip("/")


def inspect_runtime_artifact(
    archive_path: Path,
    *,
    archive_format: str,
    entrypoint: str,
    max_entries: int = 20_000,
    max_unpacked_bytes: int = 8 * 1024**3,
    require_entrypoint: bool = True,
) -> dict[str, object]:
    """Return measured artifact metadata after validating archive members."""
    if archive_format not in ("zip", "tar.gz"):
        raise ArtifactInspectionError("unsupported_archive_format")
    if max_entries < 1 or max_unpacked_bytes < 1:
        raise ArtifactInspectionError("invalid_archive_limits")
    if not archive_path.is_file() or archive_path.is_symlink():
        raise ArtifactInspectionError("artifact_must_be_regular_non_symlink_file")
    safe_entrypoint = _safe_member_name(entrypoint)
    size_bytes = archive_path.stat().st_size
    if size_bytes <= 0:
        raise ArtifactInspectionError("empty_artifact")

    seen: set[str] = set()
    regular_files: set[str] = set()
    unpacked_bytes = 0
    count = 0

    def add_member(name: str, size: int, kind: str) -> None:
        nonlocal count, unpacked_bytes
        normalized = _safe_member_name(name)
        if normalized in seen:
            raise ArtifactInspectionError("duplicate_archive_member")
        seen.add(normalized)
        count += 1
        if count > max_entries:
            raise ArtifactInspectionError("archive_entry_limit_exceeded")
        if kind == "file":
            if size < 0:
                raise ArtifactInspectionError("invalid_archive_member_size")
            unpacked_bytes += size
            if unpacked_bytes > max_unpacked_bytes:
                raise ArtifactInspectionError("archive_unpacked_size_limit_exceeded")
            regular_files.add(normalized)
        elif kind != "directory":
            raise ArtifactInspectionError("archive_special_file_rejected")

    try:
        if archive_format == "zip":
            with ZipFile(archive_path) as archive:
                for info in archive.infolist():
                    mode = (info.external_attr >> 16) & 0xFFFF
                    if stat.S_ISLNK(mode):
                        add_member(info.filename, info.file_size, "symlink")
                    elif info.is_dir():
                        add_member(info.filename, 0, "directory")
                    elif stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                        add_member(info.filename, info.file_size, "special")
                    else:
                        add_member(info.filename, info.file_size, "file")
        else:
            with tarfile.open(archive_path, mode="r:gz") as archive:
                for info in archive:
                    if info.isdir():
                        add_member(info.name, 0, "directory")
                    elif info.isfile():
                        add_member(info.name, info.size, "file")
                    else:
                        add_member(info.name, info.size, "special")
    except (BadZipFile, tarfile.TarError, OSError, EOFError) as exc:
        raise ArtifactInspectionError("invalid_or_unreadable_archive") from exc

    entrypoint_present = safe_entrypoint in regular_files
    if require_entrypoint and not entrypoint_present:
        raise ArtifactInspectionError("runtime_entrypoint_missing_from_archive")

    digest = hashlib.sha256()
    with archive_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return {
        "archive_format": archive_format,
        "size_bytes": size_bytes,
        "unpacked_size_bytes": unpacked_bytes,
        "sha256": digest.hexdigest(),
        "max_entries": max_entries,
        "entry_count": count,
        "entrypoint": safe_entrypoint,
        "entrypoint_present": entrypoint_present,
        "provenance_verified": False,
        "trust_established": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--format", required=True, choices=("zip", "tar.gz"))
    parser.add_argument("--entrypoint", required=True, help="Path relative to archive root")
    parser.add_argument("--max-entries", type=int, default=20_000)
    parser.add_argument("--max-unpacked-bytes", type=int, default=8 * 1024**3)
    args = parser.parse_args(argv)
    try:
        result = inspect_runtime_artifact(
            args.archive,
            archive_format=args.format,
            entrypoint=args.entrypoint,
            max_entries=args.max_entries,
            max_unpacked_bytes=args.max_unpacked_bytes,
        )
    except (ArtifactInspectionError, OSError) as exc:
        print(f"runtime artifact inspection failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
