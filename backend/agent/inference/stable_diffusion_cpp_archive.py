"""Safe extraction primitives for official stable-diffusion.cpp native release archives.

Regular files and directories are admitted. Safe in-root TAR symlink aliases are
validated and materialized as independent regular files; hard links, special files,
path traversal, duplicate paths and oversized archives are rejected.
"""
from __future__ import annotations

import os
import stat
import struct
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

_MAX_MEMBERS = 50_000
_MAX_UNPACKED_BYTES = 8 * 1024**3
_MAX_PATH_BYTES = 1024
_EXECUTABLE = "sd-cli"


class StableDiffusionCppArchiveError(ValueError):
    """An upstream llama.cpp archive is unsafe or lacks its CLI entrypoint."""


def _safe_member_path(raw: str) -> PurePosixPath:
    if (
        not isinstance(raw, str)
        or not raw
        or len(raw.encode("utf-8", errors="strict")) > _MAX_PATH_BYTES
        or "\x00" in raw
        or "\\" in raw
    ):
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_path_invalid")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in raw.split("/")):
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_path_traversal_rejected")
    if not path.parts:
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_path_invalid")
    return path



def _safe_symlink_target(member_path: PurePosixPath, raw_target: str) -> PurePosixPath:
    """Resolve a TAR symlink lexically and keep its target inside the archive root."""
    if (
        not isinstance(raw_target, str)
        or not raw_target
        or len(raw_target.encode("utf-8", errors="strict")) > _MAX_PATH_BYTES
        or raw_target.startswith("/")
        or "\x00" in raw_target
        or "\\" in raw_target
    ):
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_symlink_target_invalid")
    parts = list(member_path.parent.parts)
    for part in raw_target.split("/"):
        if part in {"", "."}:
            raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_symlink_target_invalid")
        if part == "..":
            if not parts:
                raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_symlink_target_invalid")
            parts.pop()
        else:
            parts.append(part)
    if not parts:
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_symlink_target_invalid")
    return PurePosixPath(*parts)


def _prepare_destination(root: Path, relative: PurePosixPath) -> Path:
    destination = root.joinpath(*relative.parts)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    current = root
    for part in relative.parts[:-1]:
        current = current / part
        if current.is_symlink() or not current.is_dir():
            raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_parent_unsafe")
    if destination.exists() or destination.is_symlink():
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_duplicate_path")
    return destination


def _macho_has_arm64(path: Path) -> bool:
    """Validate arm64 CPU type for Mach-O and universal Mach-O files."""
    with path.open("rb") as stream:
        header = stream.read(8)
        if len(header) < 8:
            return False
        magic = header[:4]
        if magic == b"\xcf\xfa\xed\xfe":
            return struct.unpack("<I", header[4:8])[0] == 0x0100000C
        if magic == b"\xfe\xed\xfa\xcf":
            return struct.unpack(">I", header[4:8])[0] == 0x0100000C
        if magic not in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
            return False
        is_64 = magic == b"\xca\xfe\xba\xbf"
        count = struct.unpack(">I", header[4:8])[0]
        if not 1 <= count <= 64:
            return False
        entry_size = 32 if is_64 else 20
        table = stream.read(count * entry_size)
        if len(table) != count * entry_size:
            return False
        for index in range(count):
            offset = index * entry_size
            if struct.unpack(">I", table[offset:offset + 4])[0] == 0x0100000C:
                return True
        return False


def extract_stable_diffusion_cpp_archive(
    archive_path: str | os.PathLike[str],
    destination: str | os.PathLike[str],
) -> str:
    """Extract a tar.gz/zip archive and return the unique relative sd-cli path."""
    archive = Path(archive_path)
    root = Path(destination)
    if (
        not archive.is_absolute()
        or archive.is_symlink()
        or not archive.is_file()
        or not root.is_absolute()
        or root.is_symlink()
        or not root.is_dir()
        or any(root.iterdir())
    ):
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_storage_unsafe")

    seen: set[str] = set()
    total = 0
    count = 0
    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as source:
                entries = source.infolist()
                if len(entries) > _MAX_MEMBERS:
                    raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_limit")
                for item in entries:
                    count += 1
                    relative = _safe_member_path(item.filename.rstrip("/"))
                    key = relative.as_posix()
                    if key in seen:
                        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_duplicate_path")
                    seen.add(key)
                    mode = (item.external_attr >> 16) & 0xFFFF
                    kind = stat.S_IFMT(mode)
                    is_dir = item.is_dir()
                    if kind not in (0, stat.S_IFDIR, stat.S_IFREG) or (is_dir and kind == stat.S_IFREG):
                        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_link_or_special_file_rejected")
                    if is_dir:
                        target = root.joinpath(*relative.parts)
                        target.mkdir(parents=True, exist_ok=True, mode=0o700)
                        continue
                    total += item.file_size
                    if item.file_size < 0 or total > _MAX_UNPACKED_BYTES:
                        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_unpacked_size_limit")
                    target = _prepare_destination(root, relative)
                    with source.open(item, "r") as stream, target.open("xb") as output:
                        remaining = item.file_size
                        while chunk := stream.read(1024 * 1024):
                            remaining -= len(chunk)
                            if remaining < 0:
                                raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_size_mismatch")
                            output.write(chunk)
                        if remaining != 0:
                            raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_size_mismatch")
                    target.chmod(0o755 if mode & 0o111 else 0o644)
        else:
            with tarfile.open(archive, mode="r:gz") as source:
                entries = []
                for item in source:
                    entries.append(item)
                    if len(entries) > _MAX_MEMBERS:
                        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_member_limit")

                members: dict[str, tarfile.TarInfo] = {}
                relative_paths: dict[str, PurePosixPath] = {}
                symlink_targets: dict[str, str] = {}
                for item in entries:
                    relative = _safe_member_path(item.name.rstrip("/"))
                    key = relative.as_posix()
                    if key in seen:
                        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_duplicate_path")
                    seen.add(key)
                    members[key] = item
                    relative_paths[key] = relative
                    if not (item.isdir() or item.isfile() or item.issym()):
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_link_or_special_file_rejected"
                        )

                for key, item in members.items():
                    if not item.issym():
                        continue
                    target = _safe_symlink_target(relative_paths[key], item.linkname)
                    target_key = target.as_posix()
                    target_item = members.get(target_key)
                    if target_item is None or not (
                        target_item.isfile() or target_item.issym()
                    ):
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_symlink_target_invalid"
                        )
                    symlink_targets[key] = target_key

                # A symlink may never become a parent directory for another entry.
                for key in members:
                    for parent in PurePosixPath(key).parents:
                        if parent.as_posix() in symlink_targets:
                            raise StableDiffusionCppArchiveError(
                                "stable_diffusion_cpp_archive_link_or_special_file_rejected"
                            )

                def resolve_regular_target(key: str) -> str:
                    current = key
                    visited: set[str] = set()
                    while True:
                        if current in visited:
                            raise StableDiffusionCppArchiveError(
                                "stable_diffusion_cpp_archive_symlink_cycle_rejected"
                            )
                        visited.add(current)
                        item = members[current]
                        if item.isfile():
                            return current
                        if not item.issym():
                            raise StableDiffusionCppArchiveError(
                                "stable_diffusion_cpp_archive_symlink_target_invalid"
                            )
                        current = symlink_targets[current]

                resolved_symlinks = {
                    key: resolve_regular_target(target)
                    for key, target in symlink_targets.items()
                }

                # Extract only real directories and regular files first. Symlink
                # aliases are materialized as independent regular files below.
                for key, item in members.items():
                    relative = relative_paths[key]
                    if item.isdir():
                        target = root.joinpath(*relative.parts)
                        target.mkdir(parents=True, exist_ok=True, mode=0o700)
                        continue
                    if not item.isfile():
                        continue
                    total += item.size
                    if item.size < 0 or total > _MAX_UNPACKED_BYTES:
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_unpacked_size_limit"
                        )
                    stream = source.extractfile(item)
                    if stream is None:
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_member_unreadable"
                        )
                    target = _prepare_destination(root, relative)
                    with stream, target.open("xb") as output:
                        remaining = item.size
                        while chunk := stream.read(1024 * 1024):
                            remaining -= len(chunk)
                            if remaining < 0:
                                raise StableDiffusionCppArchiveError(
                                    "stable_diffusion_cpp_archive_member_size_mismatch"
                                )
                            output.write(chunk)
                        if remaining != 0:
                            raise StableDiffusionCppArchiveError(
                                "stable_diffusion_cpp_archive_member_size_mismatch"
                            )
                    target.chmod(0o755 if item.mode & 0o111 else 0o644)

                for key, resolved_key in resolved_symlinks.items():
                    resolved_item = members[resolved_key]
                    size = resolved_item.size
                    total += size
                    if size < 0 or total > _MAX_UNPACKED_BYTES:
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_unpacked_size_limit"
                        )
                    relative = relative_paths[key]
                    source_path = root.joinpath(
                        *relative_paths[resolved_key].parts
                    )
                    metadata = source_path.lstat()
                    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                        raise StableDiffusionCppArchiveError(
                            "stable_diffusion_cpp_archive_symlink_target_invalid"
                        )
                    target = _prepare_destination(root, relative)
                    with source_path.open("rb") as stream, target.open("xb") as output:
                        remaining = size
                        while chunk := stream.read(1024 * 1024):
                            remaining -= len(chunk)
                            if remaining < 0:
                                raise StableDiffusionCppArchiveError(
                                    "stable_diffusion_cpp_archive_member_size_mismatch"
                                )
                            output.write(chunk)
                        if remaining != 0:
                            raise StableDiffusionCppArchiveError(
                                "stable_diffusion_cpp_archive_member_size_mismatch"
                            )
                    target.chmod(
                        0o755 if resolved_item.mode & 0o111 else 0o644
                    )
    except StableDiffusionCppArchiveError:
        raise
    except (OSError, tarfile.TarError, zipfile.BadZipFile, UnicodeError, ValueError) as exc:
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_extract_failed") from exc

    executables = []
    for current, directories, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        if current_path.is_symlink():
            raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_link_or_special_file_rejected")
        for name in directories:
            if (current_path / name).is_symlink():
                raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_link_or_special_file_rejected")
        for name in files:
            candidate = current_path / name
            metadata = candidate.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_link_or_special_file_rejected")
            with candidate.open("rb") as stream:
                magic = stream.read(4)
            is_macho = magic in {
                b"\xcf\xfa\xed\xfe",
                b"\xfe\xed\xfa\xcf",
                b"\xca\xfe\xba\xbe",
                b"\xca\xfe\xba\xbf",
            }
            if is_macho and not _macho_has_arm64(candidate):
                raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_binary_architecture_invalid")
            if name == _EXECUTABLE and metadata.st_mode & 0o111:
                executables.append(candidate)
    if len(executables) != 1:
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_cli_entrypoint_ambiguous")
    if not _macho_has_arm64(executables[0]):
        raise StableDiffusionCppArchiveError("stable_diffusion_cpp_archive_cli_architecture_invalid")
    return executables[0].relative_to(root).as_posix()
