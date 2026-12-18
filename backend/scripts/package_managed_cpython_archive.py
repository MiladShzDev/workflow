#!/usr/bin/env python3
"""Verify and safely stage a pinned python-build-standalone macOS runtime."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import shutil
import tarfile
import tempfile
from pathlib import Path, PurePosixPath


MAX_ARCHIVE_MEMBERS = 20_000
MAX_EXPANDED_BYTES = 256 * 1024 * 1024


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--release", required=True)
    parser.add_argument("--asset", required=True)
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--asset-size", required=True, type=int)
    parser.add_argument("--asset-sha256", required=True)
    parser.add_argument("--python-version", required=True)
    return parser.parse_args()


def _validate_metadata(args: argparse.Namespace) -> tuple[str, str]:
    if args.python_version != "3.13.18":
        raise ValueError("managed_cpython_python_version_unsupported")
    if (
        not args.release
        or len(args.release) > 64
        or not args.asset
        or len(args.asset) > 256
        or not args.asset_id.isdecimal()
        or not 1 <= args.asset_size <= MAX_EXPANDED_BYTES
        or len(args.asset_sha256) != 64
        or any(char not in "0123456789abcdef" for char in args.asset_sha256)
    ):
        raise ValueError("managed_cpython_asset_metadata_invalid")
    return "python3.13", "libpython3.13.dylib"


def _verified_archive(path: Path, expected_size: int, expected_sha256: str) -> None:
    if path.is_symlink() or not path.is_file() or path.stat().st_size != expected_size:
        raise ValueError("managed_cpython_archive_invalid")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected_sha256:
        raise ValueError("managed_cpython_archive_digest_mismatch")


def _members(archive: tarfile.TarFile) -> list[tarfile.TarInfo]:
    members: list[tarfile.TarInfo] = []
    seen: set[str] = set()
    total_size = 0
    for member in archive:
        normalized = member.name[:-1] if member.name.endswith("/") else member.name
        parts = normalized.split("/")
        if (
            not normalized
            or normalized.startswith("/")
            or "\\" in normalized
            or any(part in {"", ".", ".."} for part in parts)
            or parts[0] != "python"
            or normalized in seen
            or not (member.isdir() or member.isfile() or member.issym())
        ):
            raise ValueError("managed_cpython_archive_member_invalid")
        seen.add(normalized)
        if len(seen) > MAX_ARCHIVE_MEMBERS:
            raise ValueError("managed_cpython_archive_member_limit_exceeded")
        if member.isfile():
            if member.size < 0:
                raise ValueError("managed_cpython_archive_member_size_invalid")
            total_size += member.size
            if total_size > MAX_EXPANDED_BYTES:
                raise ValueError("managed_cpython_archive_expanded_size_exceeded")
        if member.issym():
            target = member.linkname
            resolved = posixpath.normpath(
                posixpath.join(posixpath.dirname(normalized), target)
            )
            if (
                not target
                or target.startswith("/")
                or "\\" in target
                or resolved == ".."
                or resolved.startswith("../")
                or not resolved.startswith("python/")
            ):
                raise ValueError("managed_cpython_archive_symlink_invalid")
        members.append(member)

    for member in members:
        if not member.issym():
            continue
        resolved = posixpath.normpath(
            posixpath.join(posixpath.dirname(member.name.rstrip("/")), member.linkname)
        )
        if resolved not in seen and not any(
            name.startswith(resolved.rstrip("/") + "/") for name in seen
        ):
            raise ValueError("managed_cpython_archive_symlink_target_missing")

    required = {
        "python/bin/python3.13",
        "python/lib/python3.13/LICENSE.txt",
        "python/lib/python3.13/__future__.py",
        "python/lib/libpython3.13.dylib",
    }
    files = {member.name.rstrip("/") for member in members if member.isfile()}
    if not required.issubset(files):
        raise ValueError("managed_cpython_archive_layout_invalid")
    return members


def package_archive(args: argparse.Namespace) -> Path:
    interpreter_name, _shared_library_name = _validate_metadata(args)
    archive_path = args.archive
    destination = args.destination
    _verified_archive(archive_path, args.asset_size, args.asset_sha256)
    if destination.exists() or destination.is_symlink():
        raise ValueError("managed_cpython_destination_exists")
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".managed-cpython-", dir=parent))
    os.chmod(temporary, 0o700)
    try:
        with tarfile.open(archive_path, mode="r:gz") as archive:
            members = _members(archive)
            for member in members:
                if member.isdir():
                    path = temporary.joinpath(
                        *PurePosixPath(member.name.rstrip("/")).parts
                    )
                    path.mkdir(mode=0o700, parents=True, exist_ok=True)
            for member in members:
                if not member.isfile():
                    continue
                path = temporary.joinpath(*PurePosixPath(member.name).parts)
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError("managed_cpython_archive_member_unreadable")
                descriptor = os.open(
                    path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                    0o600,
                )
                written = 0
                with source, os.fdopen(descriptor, "wb") as output:
                    while chunk := source.read(1024 * 1024):
                        written += len(chunk)
                        if written > member.size:
                            raise ValueError("managed_cpython_archive_member_size_invalid")
                        output.write(chunk)
                if written != member.size:
                    raise ValueError("managed_cpython_archive_member_size_invalid")
                os.chmod(path, member.mode & 0o755)
            for member in members:
                if not member.issym():
                    continue
                path = temporary.joinpath(*PurePosixPath(member.name).parts)
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                if path.exists() or path.is_symlink():
                    raise ValueError("managed_cpython_archive_symlink_collision")
                os.symlink(member.linkname, path)

        runtime = temporary / "python"
        interpreter = runtime / "bin" / interpreter_name
        standard_library = runtime / "lib" / "python3.13"
        shared_library = runtime / "lib" / "libpython3.13.dylib"
        if (
            interpreter.is_symlink()
            or not interpreter.is_file()
            or not os.access(interpreter, os.X_OK)
            or not standard_library.is_dir()
            or not (standard_library / "LICENSE.txt").is_file()
            or shared_library.is_symlink()
            or not shared_library.is_file()
        ):
            raise ValueError("managed_cpython_extracted_layout_invalid")

        provenance = {
            "schema_version": 1,
            "upstream": "astral-sh/python-build-standalone",
            "release": args.release,
            "asset": args.asset,
            "asset_id": args.asset_id,
            "asset_size_bytes": args.asset_size,
            "asset_sha256": args.asset_sha256,
            "python_version": args.python_version,
            "target": "macos-arm64",
            "gil_enabled": True,
            "verification": "sha256_verified_before_extraction",
        }
        provenance_path = temporary / "PROVENANCE.json"
        descriptor = os.open(
            provenance_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(provenance, output, sort_keys=True, indent=2)
            output.write("\n")
        os.replace(temporary, destination)
    except BaseException:
        if temporary.exists() and not temporary.is_symlink():
            shutil.rmtree(temporary)
        raise
    return destination


def main() -> int:
    try:
        destination = package_archive(_arguments())
    except (OSError, tarfile.TarError, ValueError) as exc:
        print(f"ERROR: {exc}", file=os.sys.stderr)
        return 1
    print(f"Packaged managed CPython 3.13: {destination / 'python/bin/python3.13'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
