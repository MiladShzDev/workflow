"""Securely import an arbitrary local model file/package archive into managed storage.

The importer treats package contents as untrusted data. It does not infer runtime
compatibility, load weights, or enable inference.
"""
from __future__ import annotations

import asyncio
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import uuid
import zipfile
import zlib
from collections.abc import AsyncIterable
from pathlib import Path, PurePosixPath

_MAX_ARCHIVE_BYTES = 64 * 1024**3
_MAX_EXPANDED_BYTES = 64 * 1024**3
_MAX_FILES = 20_000
_MAX_PATH_LENGTH = 1024
_ARCHIVE_NAME = re.compile(r"^[^/\\:\x00-\x1f\x7f]{1,200}\.zip$", re.IGNORECASE)


class LocalModelPackageImportError(RuntimeError):
    def __init__(self, code: str, status_code: int = 422):
        super().__init__(code)
        self.code = code
        self.status_code = status_code


class LocalModelPackageImporter:
    """Stream a ZIP package, validate its entries, hash every file and publish atomically."""

    def __init__(self, *, max_archive_bytes: int = _MAX_ARCHIVE_BYTES):
        if (
            isinstance(max_archive_bytes, bool)
            or not isinstance(max_archive_bytes, int)
            or not 1 <= max_archive_bytes <= _MAX_ARCHIVE_BYTES
        ):
            raise ValueError("invalid_max_archive_bytes")
        self.max_archive_bytes = max_archive_bytes

    @staticmethod
    def _safe_entry(info: zipfile.ZipInfo) -> str | None:
        name = info.filename
        if not isinstance(name, str) or not name or len(name) > _MAX_PATH_LENGTH or "\x00" in name or "\\" in name:
            raise LocalModelPackageImportError("unsafe_package_entry")
        if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
            raise LocalModelPackageImportError("unsafe_package_entry")
        raw_parts = name.split("/")
        if info.is_dir() and raw_parts[-1] == "":
            raw_parts.pop()
        if any(part in {"", ".", ".."} for part in raw_parts):
            raise LocalModelPackageImportError("unsafe_package_entry")
        path = PurePosixPath(name)
        mode = (info.external_attr >> 16) & 0xFFFF
        entry_type = stat.S_IFMT(mode)
        if (
            entry_type not in {0, stat.S_IFREG, stat.S_IFDIR}
            or (entry_type == stat.S_IFDIR and not info.is_dir())
            or (entry_type == stat.S_IFREG and info.is_dir())
        ):
            raise LocalModelPackageImportError("unsupported_package_entry_type")
        if info.flag_bits & 0x1:
            raise LocalModelPackageImportError("encrypted_package_not_supported")
        return None if info.is_dir() else path.as_posix()

    @staticmethod
    def _extract_entry(
        archive: zipfile.ZipFile,
        info: zipfile.ZipInfo,
        destination: Path,
        relative: str,
    ) -> dict[str, object]:
        file_digest = hashlib.sha256()
        written = 0
        with archive.open(info, "r") as source, destination.open("xb") as target:
            os.chmod(destination, 0o600)
            while True:
                block = source.read(1024 * 1024)
                if not block:
                    break
                written += len(block)
                if written > info.file_size or written > _MAX_EXPANDED_BYTES:
                    raise LocalModelPackageImportError("package_entry_size_mismatch")
                file_digest.update(block)
                target.write(block)
            target.flush()
            os.fsync(target.fileno())
        if written != info.file_size:
            raise LocalModelPackageImportError("package_entry_size_mismatch")
        return {
            "path": relative,
            "size_bytes": written,
            "sha256": file_digest.hexdigest(),
        }

    async def import_stream(
        self,
        chunks: AsyncIterable[bytes],
        *,
        archive_name: str,
        model_store_root: str | Path,
        content_length: int | None = None,
    ) -> dict[str, object]:
        if (
            not isinstance(archive_name, str)
            or not _ARCHIVE_NAME.fullmatch(archive_name)
            or Path(archive_name).name != archive_name
        ):
            raise LocalModelPackageImportError("invalid_package_filename")
        if content_length is not None and (
            isinstance(content_length, bool)
            or not isinstance(content_length, int)
            or content_length < 1
        ):
            raise LocalModelPackageImportError("invalid_content_length")
        if content_length is not None and content_length > self.max_archive_bytes:
            raise LocalModelPackageImportError("package_archive_too_large", 413)

        root = Path(model_store_root)
        if root.is_symlink() or not root.is_dir():
            raise LocalModelPackageImportError("model_store_not_ready", 503)
        try:
            resolved_root = root.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise LocalModelPackageImportError("model_store_not_ready", 503) from exc
        if not resolved_root.is_dir():
            raise LocalModelPackageImportError("model_store_not_ready", 503)
        # macOS may expose safe temporary/home paths through aliases such as /var.
        # Reject a symlink at the managed root itself, but operate on its canonical path.
        root = resolved_root

        fd, archive_name_on_disk = tempfile.mkstemp(prefix=".myagent-package-", suffix=".partial.zip", dir=str(root))
        archive_path = Path(archive_name_on_disk)
        staging = root / (".myagent-package-staging-" + uuid.uuid4().hex)
        try:
            digest = hashlib.sha256()
            received = 0
            with os.fdopen(fd, "wb") as handle:
                os.chmod(archive_path, 0o600)
                async for chunk in chunks:
                    if not isinstance(chunk, bytes):
                        raise LocalModelPackageImportError("invalid_upload_stream")
                    if not chunk:
                        continue
                    received += len(chunk)
                    if received > self.max_archive_bytes or (content_length is not None and received > content_length):
                        raise LocalModelPackageImportError("package_archive_too_large", 413)
                    digest.update(chunk)
                    await asyncio.to_thread(handle.write, chunk)
                if received < 1 or (content_length is not None and received != content_length):
                    raise LocalModelPackageImportError("content_length_mismatch")
                await asyncio.to_thread(handle.flush)
                await asyncio.to_thread(os.fsync, handle.fileno())

            if not zipfile.is_zipfile(archive_path):
                raise LocalModelPackageImportError("invalid_model_package_archive")
            staging.mkdir(mode=0o700)
            payload_root = staging / "contents"
            payload_root.mkdir(mode=0o700)
            inventory: list[dict[str, object]] = []
            seen: set[str] = set()
            expanded = 0
            with zipfile.ZipFile(archive_path, "r") as archive:
                infos = archive.infolist()
                if not infos or len(infos) > _MAX_FILES:
                    raise LocalModelPackageImportError("package_file_count_out_of_bounds")
                safe_entries: list[tuple[zipfile.ZipInfo, str]] = []
                for info in infos:
                    relative = self._safe_entry(info)
                    if relative is None:
                        continue
                    normalized_relative = relative.casefold()
                    if normalized_relative in seen:
                        raise LocalModelPackageImportError("duplicate_package_entry")
                    seen.add(normalized_relative)
                    expanded += info.file_size
                    if expanded > _MAX_EXPANDED_BYTES:
                        raise LocalModelPackageImportError("package_expanded_size_too_large", 413)
                    if info.file_size < 0 or info.compress_size < 0:
                        raise LocalModelPackageImportError("invalid_package_entry_size")
                    if info.file_size > 1024 * 1024 and info.compress_size == 0:
                        raise LocalModelPackageImportError("invalid_package_compression_ratio")
                    if info.compress_size and info.file_size > max(1024 * 1024, info.compress_size * 1000):
                        raise LocalModelPackageImportError("package_compression_ratio_too_high")
                    safe_entries.append((info, relative))

                available_space = shutil.disk_usage(root).free
                reserve_space = min(256 * 1024**2, max(1024 * 1024, expanded // 100))
                required_space = expanded + reserve_space
                if available_space < required_space:
                    raise LocalModelPackageImportError("insufficient_model_store_space", 507)

                for info, relative in safe_entries:
                    destination = payload_root.joinpath(*PurePosixPath(relative).parts)
                    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    inventory.append(await asyncio.to_thread(
                        self._extract_entry, archive, info, destination, relative,
                    ))

            if not inventory or not any(int(item["size_bytes"]) > 0 for item in inventory):
                raise LocalModelPackageImportError("empty_model_package")
            inventory.sort(key=lambda item: str(item["path"]))
            manifest_payload = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode("utf-8")
            package_digest = hashlib.sha256(manifest_payload).hexdigest()
            package_id = "local-" + package_digest[:24]
            packages_root = root / "local-packages"
            packages_root.mkdir(mode=0o700, exist_ok=True)
            if packages_root.is_symlink():
                raise LocalModelPackageImportError("unsafe_model_store_root", 503)
            packages_root = packages_root.resolve(strict=True)
            if not packages_root.is_dir():
                raise LocalModelPackageImportError("unsafe_model_store_root", 503)
            destination = packages_root / package_id
            if destination.exists() or destination.is_symlink():
                raise LocalModelPackageImportError("model_package_already_exists", 409)
            marker = {
                "schema_version": 1,
                "package_id": package_id,
                "display_name": archive_name[:-4],
                "source_kind": "local_package",
                "status": "imported_digest_verified",
                "format": "unclassified",
                "archive_sha256": digest.hexdigest(),
                "manifest_sha256": package_digest,
                "file_count": len(inventory),
                "total_size_bytes": sum(int(item["size_bytes"]) for item in inventory),
                "files": inventory,
                "runtime_verified": False,
                "generation_enabled": False,
            }
            marker_path = staging / ".myagent-local-package.json"
            marker_path.write_text(json.dumps(marker, sort_keys=True, separators=(",", ":")), encoding="utf-8")
            os.chmod(marker_path, 0o600)
            try:
                os.rename(staging, destination)
            except OSError as exc:
                if exc.errno in {errno.EEXIST, errno.ENOTEMPTY}:
                    raise LocalModelPackageImportError("model_package_already_exists", 409) from exc
                raise
            return {
                "status": "imported_digest_verified",
                "package": {
                    **{key: value for key, value in marker.items() if key != "files"},
                    "path": str(destination),
                    "display_name": archive_name[:-4],
                },
                "generation_enabled": False,
                "model_loaded": False,
                "source_file_deleted": False,
            }
        except LocalModelPackageImportError:
            raise
        except (zipfile.BadZipFile, zlib.error) as exc:
            raise LocalModelPackageImportError("corrupt_model_package_archive") from exc
        except OSError as exc:
            if exc.errno in {errno.ENOSPC, getattr(errno, "EDQUOT", -1)}:
                raise LocalModelPackageImportError("insufficient_model_store_space", 507) from exc
            raise LocalModelPackageImportError("model_package_import_failed", 500) from exc
        except (RuntimeError, ValueError, shutil.Error) as exc:
            raise LocalModelPackageImportError("model_package_import_failed", 500) from exc
        finally:
            archive_path.unlink(missing_ok=True)
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
