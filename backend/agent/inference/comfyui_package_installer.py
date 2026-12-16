"""Consent-gated immutable acquisition and publication of ComfyUI node packages.

Only exact, application-reviewed GitHub source files pinned to immutable commits
are acquired. Files are individually size/hash checked and atomically published
as inert package trees. This module never imports Python, launches ComfyUI, or
activates a Runtime.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import shutil
import stat
import tempfile
from collections.abc import Callable
from pathlib import Path
from threading import Event
from urllib.parse import quote, urlsplit

import httpx

from agent.inference.comfyui_catalog import (
    ComfyUICatalogError,
    ComfyUINodeAdmissionCatalog,
    ComfyUINodePackageAdmission,
    ComfyUINodePackageSetPlan,
)
from agent.inference.comfyui_package_verifier import (
    ComfyUINodePackageVerificationError,
    ComfyUINodePackageVerifier,
)
from agent.inference.comfyui_umrp_binding import (
    ComfyUIRuntimeNodeSetPlanBinding,
    ComfyUIUMRPBindingError,
    build_comfyui_node_set_consent_review,
)
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecisionStore,
    RuntimeConsentReview,
)

_MAX_TOTAL_BYTES = 4 * 1024**3
_MAX_FILE_BYTES = 512 * 1024**2
_MAX_FILES = 20_000
_CHUNK_BYTES = 1024 * 1024


class ComfyUINodePackageInstallError(RuntimeError):
    """Stable failure from reviewed node-package acquisition/publication."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _source_parts(package: ComfyUINodePackageAdmission) -> tuple[str, str]:
    try:
        parsed = urlsplit(package.source_repository)
        port = parsed.port
    except ValueError:
        raise ComfyUINodePackageInstallError(
            "COMFYUI_NODE_PACKAGE_SOURCE_INVALID"
        ) from None
    parts = parsed.path.strip("/").split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
        or len(parts) != 2
        or any(
            not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", item)
            or item in {".", ".."}
            for item in parts
        )
        or parts[1].endswith(".git")
    ):
        raise ComfyUINodePackageInstallError(
            "COMFYUI_NODE_PACKAGE_SOURCE_INVALID"
        )
    return parts[0], parts[1]


def _raw_file_url(package: ComfyUINodePackageAdmission, relative_path: str) -> str:
    owner, repository = _source_parts(package)
    path = "/".join(quote(part, safe="") for part in relative_path.split("/"))
    return (
        f"https://raw.githubusercontent.com/{owner}/{repository}/"
        f"{package.source_revision}/{path}"
    )


def _cancelled(cancel_event: Event | None) -> bool:
    return cancel_event is not None and cancel_event.is_set()


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise OSError("short_write")
        view = view[written:]


class ComfyUINodePackageSetInstaller:
    """Acquire and publish an exact UMRP-consented package-set plan."""

    def __init__(
        self,
        package_store_root: Path,
        *,
        client: httpx.AsyncClient | None = None,
        request_timeout_seconds: float = 30.0,
    ) -> None:
        if (
            not isinstance(package_store_root, Path)
            or isinstance(request_timeout_seconds, bool)
            or not isinstance(request_timeout_seconds, (int, float))
            or not 1 <= request_timeout_seconds <= 120
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_INSTALLER_INPUT_INVALID"
            )
        try:
            root_stat = package_store_root.lstat()
            if (
                not stat.S_ISDIR(root_stat.st_mode)
                or stat.S_IMODE(root_stat.st_mode) & 0o022
                or (
                    hasattr(os, "getuid")
                    and root_stat.st_uid != os.getuid()
                )
            ):
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STORE_INVALID"
                )
            if not all(
                hasattr(os, flag)
                for flag in ("O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC")
            ):
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_NOFOLLOW_UNAVAILABLE"
                )
            self._root = package_store_root.resolve(strict=True)
            resolved_stat = self._root.stat()
            self._root_identity = (resolved_stat.st_dev, resolved_stat.st_ino)
            if not self._root.is_dir():
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STORE_INVALID"
                )
        except ComfyUINodePackageInstallError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_STORE_INVALID"
            ) from exc
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(float(request_timeout_seconds)),
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
            headers={"Accept-Encoding": "identity"},
        )
        self._closed = False

    @staticmethod
    def _ordered_packages(
        catalog: ComfyUINodeAdmissionCatalog,
        plan: ComfyUINodePackageSetPlan,
    ) -> tuple[ComfyUINodePackageAdmission, ...]:
        if (
            not isinstance(catalog, ComfyUINodeAdmissionCatalog)
            or not isinstance(plan, ComfyUINodePackageSetPlan)
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_SET_PLAN_INVALID"
            )
        try:
            current = catalog.resolve_package_set(plan.root_package_ids)
        except ComfyUICatalogError as exc:
            raise ComfyUINodePackageInstallError(exc.code) from exc
        if current != plan:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_SET_PLAN_DRIFT"
            )
        records = {item.package_id: item for item in catalog.packages}
        ordered: list[ComfyUINodePackageAdmission] = []
        visited: set[str] = set()
        visiting: set[str] = set()

        def visit(package_id: str) -> None:
            if package_id in visiting:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_DEPENDENCY_CYCLE"
                )
            if package_id in visited:
                return
            package = records.get(package_id)
            if package is None or package.review_status != "approved":
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_NOT_ADMITTED"
                )
            visiting.add(package_id)
            for dependency in package.dependencies:
                visit(dependency.package_id)
            visiting.remove(package_id)
            visited.add(package_id)
            ordered.append(package)

        for identity in plan.packages:
            visit(identity.package_id)
        if (
            {item.package_id for item in ordered}
            != {item.package_id for item in plan.packages}
            or len(ordered) != len(plan.packages)
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID"
            )
        return tuple(ordered)

    async def _acquire_file(
        self,
        package: ComfyUINodePackageAdmission,
        relative_path: str,
        destination: Path,
        *,
        expected_size: int,
        expected_sha256: str,
        cancel_event: Event | None,
    ) -> None:
        if (
            not 0 <= expected_size <= _MAX_FILE_BYTES
            or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_FILE_MANIFEST_INVALID"
            )
        url = _raw_file_url(package, relative_path)
        fd = -1
        digest = hashlib.sha256()
        received = 0
        try:
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(
                destination,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_CLOEXEC", 0),
                0o600,
            )
            async with self._client.stream("GET", url) as response:
                if response.is_redirect or response.status_code != 200:
                    raise ComfyUINodePackageInstallError(
                        "COMFYUI_NODE_PACKAGE_SOURCE_FETCH_FAILED"
                    )
                content_length = response.headers.get("content-length")
                if content_length is not None and (
                    not content_length.isdigit()
                    or int(content_length) != expected_size
                ):
                    raise ComfyUINodePackageInstallError(
                        "COMFYUI_NODE_PACKAGE_SOURCE_SIZE_MISMATCH"
                    )
                async for chunk in response.aiter_bytes(_CHUNK_BYTES):
                    if _cancelled(cancel_event):
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                        )
                    received += len(chunk)
                    if received > expected_size:
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_SOURCE_SIZE_MISMATCH"
                        )
                    digest.update(chunk)
                    await asyncio.to_thread(_write_all, fd, chunk)
            if received != expected_size or digest.hexdigest() != expected_sha256:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_SOURCE_DIGEST_MISMATCH"
                )
            os.fsync(fd)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size != expected_size:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STAGED_FILE_INVALID"
                )
        except ComfyUINodePackageInstallError:
            raise
        except (httpx.HTTPError, OSError, TimeoutError) as exc:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_SOURCE_FETCH_FAILED"
            ) from exc
        finally:
            if fd >= 0:
                os.close(fd)

    @staticmethod
    def _try_acquire_store_lock(root: Path) -> int | None:
        try:
            import fcntl
            flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(root / ".comfyui-package-install.lock", flags, 0o600)
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) & 0o077
                or (
                    hasattr(os, "getuid")
                    and info.st_uid != os.getuid()
                )
            ):
                os.close(fd)
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STORE_LOCK_INVALID"
                )
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                return None
            return fd
        except ComfyUINodePackageInstallError:
            raise
        except (ImportError, OSError) as exc:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_STORE_LOCK_UNAVAILABLE"
            ) from exc

    async def _acquire_store_lock(self, cancel_event: Event | None) -> int:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 300
        while True:
            if _cancelled(cancel_event):
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                )
            fd = self._try_acquire_store_lock(self._root)
            if fd is not None:
                return fd
            if loop.time() >= deadline:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STORE_BUSY"
                )
            await asyncio.sleep(0.1)

    @staticmethod
    def _release_store_lock(fd: int) -> None:
        import fcntl
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    @staticmethod
    def _cleanup_stale_stages(root: Path) -> None:
        owner = os.getuid() if hasattr(os, "getuid") else None
        try:
            entries = tuple(os.scandir(root))
        except OSError as exc:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_STORE_UNAVAILABLE"
            ) from exc
        for entry in entries:
            if not entry.name.startswith(".comfyui-stage-"):
                continue
            try:
                info = entry.stat(follow_symlinks=False)
                if (
                    stat.S_ISDIR(info.st_mode)
                    and not stat.S_ISLNK(info.st_mode)
                    and stat.S_IMODE(info.st_mode) & 0o077 == 0
                    and (owner is None or info.st_uid == owner)
                ):
                    shutil.rmtree(entry.path)
            except FileNotFoundError:
                continue
            except OSError as exc:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STAGE_RECOVERY_FAILED"
                ) from exc

    @staticmethod
    def _fsync_directory_tree(root: Path) -> None:
        directories = [root]
        for current, child_dirs, _files in os.walk(root, topdown=True):
            for name in child_dirs:
                directories.append(Path(current) / name)
        for directory in reversed(directories):
            fd = os.open(
                directory,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
            )
            try:
                os.fsync(fd)
            finally:
                os.close(fd)

    @staticmethod
    def _cleanup_stage(stage: Path) -> None:
        try:
            info = stage.lstat()
            if stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode):
                shutil.rmtree(stage)
        except FileNotFoundError:
            pass

    async def install_approved(
        self,
        *,
        catalog: ComfyUINodeAdmissionCatalog,
        binding: ComfyUIRuntimeNodeSetPlanBinding,
        reviewed: RuntimeConsentReview,
        current: RuntimeConsentReview,
        decision_id: str,
        decision_store: RuntimeConsentDecisionStore,
        cancel_event: Event | None = None,
        progress: Callable[[dict[str, object]], None] | None = None,
    ) -> dict[str, object]:
        """Consume one exact UMRP approval, then acquire and publish its node set."""
        if self._closed:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_INSTALLER_CLOSED"
            )
        if (
            not isinstance(catalog, ComfyUINodeAdmissionCatalog)
            or not isinstance(binding, ComfyUIRuntimeNodeSetPlanBinding)
            or not isinstance(reviewed, RuntimeConsentReview)
            or not isinstance(current, RuntimeConsentReview)
            or not isinstance(decision_store, RuntimeConsentDecisionStore)
            or not isinstance(decision_id, str)
            or not re.fullmatch(r"[0-9a-f]{32}", decision_id)
            or progress is not None and not callable(progress)
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_INSTALL_INPUT_INVALID"
            )
        expected_review = build_comfyui_node_set_consent_review(binding, catalog)
        if reviewed != expected_review or current != expected_review:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_CONSENT_REVIEW_STALE"
            )
        try:
            consumed = decision_store.consume_approval(
                decision_id,
                identity=expected_review.identity,
                installed_version=expected_review.installed_version,
            )
        except Exception as exc:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_CONSENT_UNAVAILABLE"
            ) from exc
        if consumed is None:
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_CONSENT_REQUIRED"
            )
        packages = self._ordered_packages(
            catalog, binding.node_package_set_plan
        )
        total_files = sum(len(item.files) for item in packages)
        total_bytes = sum(
            file.size_bytes for package in packages for file in package.files
        )
        if (
            not 1 <= total_files <= _MAX_FILES
            or total_bytes < 1
            or total_bytes > _MAX_TOTAL_BYTES
        ):
            raise ComfyUINodePackageInstallError(
                "COMFYUI_NODE_PACKAGE_SET_SIZE_LIMIT"
            )

        lock_fd = await self._acquire_store_lock(cancel_event)
        stage: Path | None = None
        completed_files = 0
        completed_bytes = 0
        try:
            root_info = self._root.stat()
            if (root_info.st_dev, root_info.st_ino) != self._root_identity:
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_STORE_CHANGED"
                )
            self._cleanup_stale_stages(self._root)
            stage = Path(tempfile.mkdtemp(prefix=".comfyui-stage-", dir=self._root))
            if _cancelled(cancel_event):
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                )
            # Existing package directories are immutable: reuse only an exact
            # verifier match; never overwrite a package with a different identity.
            verifier = ComfyUINodePackageVerifier(self._root)
            reusable: set[str] = set()
            for package in packages:
                package_path = self._root / package.package_id
                if package_path.exists() or package_path.is_symlink():
                    try:
                        measured = await asyncio.to_thread(
                            verifier.verify_closure, catalog, (package.package_id,)
                        )
                    except ComfyUINodePackageVerificationError as exc:
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_EXISTING_CONTENT_INVALID"
                        ) from exc
                    if measured.get(package.package_id) is None:
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_EXISTING_CONTENT_INVALID"
                        )
                    reusable.add(package.package_id)

            for package in packages:
                if package.package_id in reusable:
                    continue
                if _cancelled(cancel_event):
                    raise ComfyUINodePackageInstallError(
                        "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                    )
                package_stage = stage / package.package_id
                package_stage.mkdir(mode=0o700)
                for item in package.files:
                    await self._acquire_file(
                        package,
                        item.relative_path,
                        package_stage / item.relative_path,
                        expected_size=item.size_bytes,
                        expected_sha256=item.sha256,
                        cancel_event=cancel_event,
                    )
                    completed_files += 1
                    completed_bytes += item.size_bytes
                    if progress is not None:
                        progress({
                            "stage": "downloading",
                            "completed": completed_bytes,
                            "total": total_bytes,
                        })
            if _cancelled(cancel_event):
                raise ComfyUINodePackageInstallError(
                    "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                )

            root_fd = os.open(
                self._root,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
            )
            stage_fd = os.open(
                stage,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
            )
            try:
                root_opened = os.fstat(root_fd)
                if (
                    root_opened.st_dev,
                    root_opened.st_ino,
                ) != self._root_identity:
                    raise ComfyUINodePackageInstallError(
                        "COMFYUI_NODE_PACKAGE_STORE_CHANGED"
                    )
                for package in packages:
                    if package.package_id in reusable:
                        continue
                    if _cancelled(cancel_event):
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
                        )
                    try:
                        os.stat(
                            package.package_id,
                            dir_fd=root_fd,
                            follow_symlinks=False,
                        )
                    except FileNotFoundError:
                        pass
                    else:
                        raise ComfyUINodePackageInstallError(
                            "COMFYUI_NODE_PACKAGE_PUBLICATION_CONFLICT"
                        )
                    self._fsync_directory_tree(
                        stage / package.package_id
                    )
                    os.rename(
                        package.package_id,
                        package.package_id,
                        src_dir_fd=stage_fd,
                        dst_dir_fd=root_fd,
                    )
                    if progress is not None:
                        progress({
                            "stage": "installing",
                            "completed": completed_bytes,
                            "total": total_bytes,
                        })
                os.fsync(root_fd)
            finally:
                os.close(stage_fd)
                os.close(root_fd)

            measured = await asyncio.to_thread(
                verifier.verify_closure,
                catalog,
                binding.node_package_set_plan.root_package_ids,
            )
            binding.verify_installed_packages(measured)
            binding.node_package_set_plan.verify_installed(measured)
            if progress is not None:
                progress({
                    "stage": "complete",
                    "completed": total_bytes,
                    "total": total_bytes,
                })
            return {
                "status": "installed",
                "runtime_id": binding.runtime_id,
                "version": binding.runtime_version,
                "candidate_fingerprint": binding.binding_fingerprint,
                "installed_packages": [
                    {
                        "package_id": item.package_id,
                        "version": item.version,
                        "fingerprint": item.package_fingerprint,
                    }
                    for item in binding.node_package_set_plan.packages
                ],
                "download_started": completed_files > 0,
                "installation_enabled": False,
                "generation_enabled": False,
            }
        except ComfyUIUMRPBindingError as exc:
            raise ComfyUINodePackageInstallError(exc.code) from exc
        finally:
            try:
                if stage is not None:
                    self._cleanup_stage(stage)
            finally:
                self._release_store_lock(lock_fd)

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._owns_client:
            await self._client.aclose()
