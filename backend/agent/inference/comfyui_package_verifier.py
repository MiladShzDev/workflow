"""Verify installed ComfyUI node-package trees against reviewed catalog manifests.

This module measures package contents only. It does not install, import, execute,
activate, or sandbox Custom Nodes and does not create a trust or Runtime authority.
"""
from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType

from agent.inference.comfyui_catalog import (
    ComfyUIInstalledNodePackageIdentity,
    ComfyUINodeAdmissionCatalog,
    ComfyUINodePackageAdmission,
)

_CHUNK_BYTES = 1024 * 1024
_MAX_ENTRIES = 40_000
_MAX_CLOSURE_BYTES = 8 * 1024**3


class ComfyUINodePackageVerificationError(ValueError):
    """Stable fail-closed error for measured installed package contents."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _same_object(before: os.stat_result, after: os.stat_result) -> bool:
    return (
        before.st_dev == after.st_dev
        and before.st_ino == after.st_ino
        and before.st_mode == after.st_mode
        and before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
        and before.st_nlink == after.st_nlink
    )


class ComfyUINodePackageVerifier:
    """Measure exact package trees beneath one application-owned package root."""

    def __init__(self, package_store_root: Path) -> None:
        if not isinstance(package_store_root, Path):
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_STORE_INVALID"
            )
        try:
            root_stat = package_store_root.lstat()
            if not stat.S_ISDIR(root_stat.st_mode):
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_STORE_INVALID"
                )
            self._root = package_store_root.resolve(strict=True)
            if not self._root.is_dir():
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_STORE_INVALID"
                )
        except ComfyUINodePackageVerificationError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_STORE_INVALID"
            ) from exc
        if not all(
            hasattr(os, flag)
            for flag in (
                "O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC", "O_NONBLOCK"
            )
        ):
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_NOFOLLOW_UNAVAILABLE"
            )

    def verify_closure(
        self,
        catalog: ComfyUINodeAdmissionCatalog,
        package_ids: Iterable[str],
    ) -> Mapping[str, ComfyUIInstalledNodePackageIdentity]:
        """Verify the approved dependency closure and return measured identities."""
        if (
            not isinstance(catalog, ComfyUINodeAdmissionCatalog)
            or isinstance(package_ids, (str, bytes))
            or not isinstance(package_ids, Iterable)
        ):
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_VERIFICATION_INPUT_INVALID"
            )
        requested = tuple(package_ids)
        if (
            not requested
            or len(requested) > 256
            or any(not isinstance(item, str) or not item for item in requested)
            or len(set(requested)) != len(requested)
        ):
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_VERIFICATION_INPUT_INVALID"
            )

        package_map = {item.package_id: item for item in catalog.packages}
        closure: dict[str, ComfyUINodePackageAdmission] = {}
        visiting: set[str] = set()

        def include(package_id: str) -> None:
            if package_id in visiting:
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_DEPENDENCY_CYCLE"
                )
            existing = closure.get(package_id)
            package = package_map.get(package_id)
            if package is None or package.review_status != "approved":
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_NOT_ADMITTED"
                )
            if existing is not None:
                if existing.fingerprint != package.fingerprint:
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_DEPENDENCY_CONFLICT"
                    )
                return
            visiting.add(package_id)
            closure[package_id] = package
            for dependency in package.dependencies:
                dependency_package = package_map.get(dependency.package_id)
                if (
                    dependency_package is None
                    or dependency_package.version != dependency.version
                    or dependency_package.fingerprint
                    != dependency.package_fingerprint
                ):
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID"
                    )
                include(dependency.package_id)
            visiting.remove(package_id)

        for package_id in requested:
            include(package_id)

        root_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        try:
            root_fd = os.open(self._root, root_flags)
        except OSError as exc:
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_STORE_UNAVAILABLE"
            ) from exc

        identities: dict[str, ComfyUIInstalledNodePackageIdentity] = {}
        try:
            root_stat = os.fstat(root_fd)
            if not stat.S_ISDIR(root_stat.st_mode):
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_STORE_INVALID"
                )
            verified_bytes = 0
            for package_id, package in sorted(closure.items()):
                verified_bytes += self._verify_package(
                    root_fd,
                    package,
                    remaining_bytes=_MAX_CLOSURE_BYTES - verified_bytes,
                )
                identities[package_id] = ComfyUIInstalledNodePackageIdentity(
                    package_id, package.version, package.fingerprint
                )
        finally:
            os.close(root_fd)
        return MappingProxyType(identities)

    def _verify_package(
        self,
        store_fd: int,
        package: ComfyUINodePackageAdmission,
        *,
        remaining_bytes: int,
    ) -> int:
        package_id = package.package_id
        try:
            before = os.stat(package_id, dir_fd=store_fd, follow_symlinks=False)
            if not stat.S_ISDIR(before.st_mode):
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_DIRECTORY_INVALID"
                )
            package_fd = os.open(
                package_id,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=store_fd,
            )
        except ComfyUINodePackageVerificationError:
            raise
        except OSError as exc:
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_DIRECTORY_INVALID"
            ) from exc

        try:
            opened = os.fstat(package_fd)
            if not stat.S_ISDIR(opened.st_mode) or not _same_object(before, opened):
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_DIRECTORY_CHANGED"
                )
            verified_bytes = self._verify_tree(
                package_fd, package, remaining_bytes=remaining_bytes
            )
            after = os.stat(package_id, dir_fd=store_fd, follow_symlinks=False)
            if not _same_object(opened, after):
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_DIRECTORY_CHANGED"
                )
            return verified_bytes
        finally:
            os.close(package_fd)

    def _verify_tree(
        self,
        package_fd: int,
        package: ComfyUINodePackageAdmission,
        *,
        remaining_bytes: int,
    ) -> int:
        expected = {item.relative_path: item for item in package.files}
        expected_directories: set[str] = set()
        for relative_path in expected:
            parts = relative_path.split("/")
            for index in range(1, len(parts)):
                expected_directories.add("/".join(parts[:index]))

        found_files: set[str] = set()
        entry_count = 0
        total_bytes = 0

        def visit(directory_fd: int, prefix: str) -> None:
            nonlocal entry_count, total_bytes
            try:
                names = []
                with os.scandir(directory_fd) as entries:
                    for entry in entries:
                        names.append(entry.name)
                        entry_count += 1
                        if entry_count > _MAX_ENTRIES:
                            raise ComfyUINodePackageVerificationError(
                                "COMFYUI_NODE_PACKAGE_TREE_TOO_LARGE"
                            )
                names.sort()
            except ComfyUINodePackageVerificationError:
                raise
            except OSError as exc:
                raise ComfyUINodePackageVerificationError(
                    "COMFYUI_NODE_PACKAGE_TREE_UNREADABLE"
                ) from exc
            for name in names:
                if (
                    not name
                    or name in {".", ".."}
                    or "/" in name
                    or "\\" in name
                    or "\x00" in name
                ):
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH"
                    )
                relative_path = f"{prefix}/{name}" if prefix else name
                try:
                    entry_stat = os.stat(
                        name, dir_fd=directory_fd, follow_symlinks=False
                    )
                except OSError as exc:
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_TREE_UNREADABLE"
                    ) from exc

                if stat.S_ISDIR(entry_stat.st_mode):
                    if relative_path not in expected_directories:
                        raise ComfyUINodePackageVerificationError(
                            "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH"
                        )
                    try:
                        child_fd = os.open(
                            name,
                            os.O_RDONLY
                            | os.O_DIRECTORY
                            | os.O_NOFOLLOW
                            | os.O_CLOEXEC,
                            dir_fd=directory_fd,
                        )
                    except OSError as exc:
                        raise ComfyUINodePackageVerificationError(
                            "COMFYUI_NODE_PACKAGE_DIRECTORY_INVALID"
                        ) from exc
                    try:
                        child_stat = os.fstat(child_fd)
                        if (
                            not stat.S_ISDIR(child_stat.st_mode)
                            or not _same_object(entry_stat, child_stat)
                        ):
                            raise ComfyUINodePackageVerificationError(
                                "COMFYUI_NODE_PACKAGE_DIRECTORY_CHANGED"
                            )
                        visit(child_fd, relative_path)
                        after = os.stat(
                            name, dir_fd=directory_fd, follow_symlinks=False
                        )
                        if not _same_object(child_stat, after):
                            raise ComfyUINodePackageVerificationError(
                                "COMFYUI_NODE_PACKAGE_DIRECTORY_CHANGED"
                            )
                    finally:
                        os.close(child_fd)
                    continue

                record = expected.get(relative_path)
                if record is None:
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH"
                    )
                if (
                    not stat.S_ISREG(entry_stat.st_mode)
                    or entry_stat.st_nlink != 1
                    or entry_stat.st_size != record.size_bytes
                ):
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_FILE_INVALID"
                    )
                try:
                    file_fd = os.open(
                        name,
                        os.O_RDONLY
                        | os.O_NOFOLLOW
                        | os.O_CLOEXEC
                        | os.O_NONBLOCK,
                        dir_fd=directory_fd,
                    )
                except OSError as exc:
                    raise ComfyUINodePackageVerificationError(
                        "COMFYUI_NODE_PACKAGE_FILE_INVALID"
                    ) from exc
                try:
                    opened = os.fstat(file_fd)
                    if (
                        not stat.S_ISREG(opened.st_mode)
                        or opened.st_nlink != 1
                        or not _same_object(entry_stat, opened)
                    ):
                        raise ComfyUINodePackageVerificationError(
                            "COMFYUI_NODE_PACKAGE_FILE_CHANGED"
                        )
                    digest = hashlib.sha256()
                    read_bytes = 0
                    while True:
                        chunk = os.read(file_fd, _CHUNK_BYTES)
                        if not chunk:
                            break
                        read_bytes += len(chunk)
                        total_bytes += len(chunk)
                        if (
                            read_bytes > record.size_bytes
                            or total_bytes > min(4 * 1024**3, remaining_bytes)
                        ):
                            raise ComfyUINodePackageVerificationError(
                                "COMFYUI_NODE_PACKAGE_SIZE_LIMIT"
                            )
                        digest.update(chunk)
                    after = os.fstat(file_fd)
                    if (
                        not _same_object(opened, after)
                        or read_bytes != record.size_bytes
                        or digest.hexdigest() != record.sha256
                    ):
                        raise ComfyUINodePackageVerificationError(
                            "COMFYUI_NODE_PACKAGE_DIGEST_MISMATCH"
                        )
                finally:
                    os.close(file_fd)
                found_files.add(relative_path)

        visit(package_fd, "")
        if found_files != set(expected):
            raise ComfyUINodePackageVerificationError(
                "COMFYUI_NODE_PACKAGE_FILE_INVENTORY_MISMATCH"
            )
        return total_bytes
