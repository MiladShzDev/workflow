"""Consent-gated Diffusers wheel download with byte-level SHA-256 verification.

A matching PyPI digest proves byte consistency with the fetched PyPI metadata only.
It does not establish publisher identity, signed-candidate authorization, or installability.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import re
import shutil
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
from agent.inference.diffusers_wheelhouse_contract import (
    MAX_WHEEL_BYTES,
    MAX_WHEELHOUSE_BYTES,
    DiffusersWheelhouseContract,
    DiffusersWheelhouseContractError,
    DiffusersWheelhousePackage,
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SAFE_WHEEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.+-]{0,254}\.whl$")
_MAX_ACQUISITION_SECONDS = 1800


class DiffusersWheelhouseAcquisitionError(RuntimeError):
    """Wheel download or byte verification failed closed with safe diagnostics."""

    def __init__(
        self, code: str, *, diagnostics: dict[str, object] | None = None
    ) -> None:
        super().__init__(code)
        self.diagnostics = diagnostics


class DiffusersWheelhouseAcquirer:
    """Download one reviewed metadata wheelhouse into private quarantine storage."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 30.0,
        max_wheel_bytes: int = MAX_WHEEL_BYTES,
    ) -> None:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 0 < timeout_seconds <= 120
        ):
            raise ValueError("diffusers_wheelhouse_timeout_invalid")
        if (
            isinstance(max_wheel_bytes, bool)
            or not isinstance(max_wheel_bytes, int)
            or not 1 <= max_wheel_bytes <= MAX_WHEEL_BYTES
        ):
            raise ValueError("diffusers_wheelhouse_size_limit_invalid")
        self._client = client
        self._timeout = float(timeout_seconds)
        self._max_wheel_bytes = max_wheel_bytes

    async def acquire(
        self,
        release_set: DiffusersPyPiReleaseSet,
        *,
        destination_root: str | os.PathLike[str],
        consent: bool,
        progress_callback: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, object]:
        if consent is not True:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_explicit_consent_required"
            )
        if not isinstance(release_set, DiffusersPyPiReleaseSet):
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_release_set_invalid"
            )
        if (
            not _SHA256.fullmatch(release_set.wheelhouse_fingerprint)
            or not release_set.wheels
            or len(release_set.wheels) > 128
        ):
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_release_set_invalid"
            )

        try:
            contract = DiffusersWheelhouseContract.validate(
                python_version=release_set.python_version,
                packages=tuple(
                    DiffusersWheelhousePackage.from_mapping({
                        "project": wheel.project,
                        "version": wheel.version,
                        "filename": wheel.filename,
                        "url": wheel.url,
                        "size_bytes": wheel.size_bytes,
                        "sha256": wheel.sha256,
                        "requires_python": wheel.requires_python,
                        "requires_dist": list(wheel.requires_dist),
                    })
                    for wheel in release_set.wheels
                ),
            )
        except (DiffusersWheelhouseContractError, TypeError, ValueError) as exc:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_contract_invalid"
            ) from exc
        if not hmac.compare_digest(
            contract.wheelhouse_fingerprint, release_set.wheelhouse_fingerprint
        ):
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_fingerprint_mismatch"
            )

        total_expected = 0
        for wheel in release_set.wheels:
            parsed = urlsplit(wheel.url)
            if (
                not _SAFE_WHEEL_NAME.fullmatch(wheel.filename)
                or isinstance(wheel.size_bytes, bool)
                or not isinstance(wheel.size_bytes, int)
                or not 1 <= wheel.size_bytes <= self._max_wheel_bytes
                or not _SHA256.fullmatch(wheel.sha256)
                or parsed.scheme != "https"
                or parsed.hostname != "files.pythonhosted.org"
                or parsed.username or parsed.password
                or parsed.port not in (None, 443)
                or not parsed.path.startswith("/packages/")
                or parsed.path.rsplit("/", 1)[-1] != wheel.filename
                or parsed.query or parsed.fragment
            ):
                raise DiffusersWheelhouseAcquisitionError(
                    "diffusers_wheelhouse_wheel_identity_invalid"
                )
            total_expected += wheel.size_bytes
            if total_expected > MAX_WHEELHOUSE_BYTES:
                raise DiffusersWheelhouseAcquisitionError(
                    "diffusers_wheelhouse_total_size_limit"
                )

        root = Path(destination_root).expanduser()
        if not root.is_absolute() or ".." in root.parts or root.is_symlink():
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_storage_unsafe"
            )
        try:
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            if root.is_symlink() or not root.is_dir():
                raise DiffusersWheelhouseAcquisitionError(
                    "diffusers_wheelhouse_storage_unsafe"
                )
            if os.name != "nt" and root.stat().st_mode & 0o077:
                raise DiffusersWheelhouseAcquisitionError(
                    "diffusers_wheelhouse_storage_permissions_rejected"
                )
        except DiffusersWheelhouseAcquisitionError:
            raise
        except OSError as exc:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_storage_unavailable"
            ) from exc

        destination = root / release_set.wheelhouse_fingerprint
        if destination.is_symlink():
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_destination_unsafe"
            )
        if destination.exists():
            from agent.inference.diffusers_runtime_candidate import (
                DiffusersDirectUpstreamCandidate,
                DiffusersRuntimeCandidateError,
            )

            try:
                DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                    release_set,
                    wheelhouse_root=root,
                    acquisition_result={
                        "wheelhouse_id": release_set.wheelhouse_fingerprint,
                        "byte_verification_status": "verified_against_pypi_release_metadata",
                        "trust_status": "pypi_release_metadata_only",
                        "publisher_identity_verified": False,
                        "signed_candidate_bound": False,
                        "installable": False,
                        "installation_status": "not_installed",
                    },
                )
            except (DiffusersRuntimeCandidateError, OSError, ValueError) as exc:
                raise DiffusersWheelhouseAcquisitionError(
                    "diffusers_wheelhouse_existing_artifact_invalid"
                ) from exc
            verified = [
                {
                    "project": wheel.project,
                    "version": wheel.version,
                    "filename": wheel.filename,
                    "size_bytes": wheel.size_bytes,
                    "expected_sha256": wheel.sha256,
                    "actual_sha256": wheel.sha256,
                    "digest_match": True,
                }
                for wheel in release_set.wheels
            ]
            return {
                "wheelhouse_id": release_set.wheelhouse_fingerprint,
                "packages": verified,
                "package_count": len(verified),
                "total_size_bytes": sum(wheel.size_bytes for wheel in release_set.wheels),
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
        staging = Path(tempfile.mkdtemp(prefix=".diffusers-wheelhouse-", dir=root))
        if os.name != "nt":
            os.chmod(staging, 0o700)

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            trust_env=False,
            headers={
                "User-Agent": "MYAGENT-Diffusers-Wheelhouse",
                "Accept-Encoding": "identity",
            },
        )
        verified: list[dict[str, object]] = []
        started_at = time.monotonic()
        progress: dict[str, object] = {
            "current_project": None,
            "current_expected_bytes": 0,
            "current_received_bytes": 0,
            "completed_packages": 0,
            "downloaded_bytes": 0,
            "total_packages": len(release_set.wheels),
        }
        try:
            async with asyncio.timeout(_MAX_ACQUISITION_SECONDS):
                for wheel in release_set.wheels:
                    if cancelled is not None and cancelled():
                        raise DiffusersWheelhouseAcquisitionError(
                            "runtime_install_cancelled"
                        )
                    progress.update({
                        "current_project": wheel.project,
                        "current_expected_bytes": wheel.size_bytes,
                        "current_received_bytes": 0,
                    })
                    item = await self._download_one(
                        client, wheel=wheel, staging=staging, progress=progress,
                        progress_callback=progress_callback, cancelled=cancelled,
                    )
                    verified.append(item)
                    progress["completed_packages"] = len(verified)
                    progress["downloaded_bytes"] = (
                        int(progress["downloaded_bytes"]) + int(item["size_bytes"])
                    )
                    progress["current_project"] = None
                    progress["current_expected_bytes"] = 0
                    progress["current_received_bytes"] = 0
                    if progress_callback is not None:
                        progress_callback(
                            {
                                "stage": "downloading",
                                **progress,
                                "completed": int(progress["completed_packages"]),
                                "total": int(progress["total_packages"]),
                            }
                        )
            verification = {
                "schema": "myagent.diffusers-wheelhouse-byte-verification.v1",
                "wheelhouse_fingerprint": release_set.wheelhouse_fingerprint,
                "python_version": release_set.python_version,
                "packages": verified,
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            marker = staging / "verification.json"
            descriptor = os.open(
                marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
            )
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(verification, stream, sort_keys=True, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            os.rename(staging, destination)
        except TimeoutError as exc:
            diagnostics: dict[str, object] = {
                **progress,
                "package_count": len(release_set.wheels),
                "total_expected_bytes": total_expected,
                "elapsed_seconds": round(time.monotonic() - started_at, 3),
                "deadline_seconds": _MAX_ACQUISITION_SECONDS,
            }
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_acquisition_timeout",
                diagnostics=diagnostics,
            ) from exc
        except DiffusersWheelhouseAcquisitionError:
            raise
        except (httpx.HTTPError, OSError, ValueError, TypeError) as exc:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_acquisition_failed"
            ) from exc
        finally:
            if owns_client:
                await client.aclose()
            if staging.exists() and not staging.is_symlink():
                shutil.rmtree(staging, ignore_errors=True)

        return {
            "wheelhouse_id": release_set.wheelhouse_fingerprint,
            "packages": verified,
            "package_count": len(verified),
            "total_size_bytes": sum(int(item["size_bytes"]) for item in verified),
            "byte_verification_status": "verified_against_pypi_release_metadata",
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
        }

    @staticmethod
    def _flush_file(stream) -> None:
        stream.flush()
        os.fsync(stream.fileno())

    async def _download_one(
        self,
        client: httpx.AsyncClient,
        *,
        wheel,
        staging: Path,
        progress: dict[str, object] | None = None,
        progress_callback: Callable[[dict[str, object]], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, object]:
        destination = staging / wheel.filename
        digest = hashlib.sha256()
        received = 0
        try:
            async with client.stream("GET", wheel.url) as response:
                if (
                    response.status_code != 200
                    or str(response.url) != wheel.url
                    or response.history
                    or response.headers.get("Content-Encoding", "identity").lower()
                    != "identity"
                ):
                    raise DiffusersWheelhouseAcquisitionError(
                        "diffusers_wheelhouse_download_response_rejected"
                    )
                content_length = response.headers.get("Content-Length")
                if content_length is not None and (
                    not content_length.isdigit()
                    or int(content_length) != wheel.size_bytes
                ):
                    raise DiffusersWheelhouseAcquisitionError(
                        "diffusers_wheelhouse_download_size_mismatch"
                    )
                descriptor = await asyncio.to_thread(
                    os.open,
                    destination,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                    0o600,
                )
                with os.fdopen(descriptor, "wb") as stream:
                    async def response_chunks():
                        # Mock transports may return an already-buffered response;
                        # production network streams remain incremental.
                        if response.is_stream_consumed:
                            if response.content:
                                yield response.content
                            return
                        async for response_chunk in response.aiter_raw(1024 * 1024):
                            yield response_chunk

                    async for chunk in response_chunks():
                        received += len(chunk)
                        if progress is not None:
                            progress["current_received_bytes"] = received
                        if cancelled is not None and cancelled():
                            raise DiffusersWheelhouseAcquisitionError(
                                "runtime_install_cancelled"
                            )
                        if progress_callback is not None and progress is not None:
                            progress_callback(
                                {
                                    "stage": "downloading",
                                    **progress,
                                    "completed": int(progress["completed_packages"]),
                                    "total": int(progress["total_packages"]),
                                }
                            )
                        if received > wheel.size_bytes or received > self._max_wheel_bytes:
                            raise DiffusersWheelhouseAcquisitionError(
                                "diffusers_wheelhouse_download_size_limit"
                            )
                        digest.update(chunk)
                        await asyncio.to_thread(stream.write, chunk)
                    await asyncio.to_thread(self._flush_file, stream)
        except DiffusersWheelhouseAcquisitionError:
            raise
        except httpx.HTTPError as exc:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_download_failed"
            ) from exc

        actual_digest = digest.hexdigest()
        if received != wheel.size_bytes:
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_download_size_mismatch"
            )
        if not hmac.compare_digest(actual_digest, wheel.sha256):
            raise DiffusersWheelhouseAcquisitionError(
                "diffusers_wheelhouse_digest_mismatch"
            )
        return {
            "project": wheel.project,
            "version": wheel.version,
            "filename": wheel.filename,
            "size_bytes": received,
            "expected_sha256": wheel.sha256,
            "actual_sha256": actual_digest,
            "digest_match": True,
        }
