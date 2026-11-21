"""Resumable, host-pinned downloader for trusted Runtime Manifest v2 artifacts."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import threading
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from agent.inference.runtime_manifest_contract import RuntimeContractPackage


_DOWNLOAD_LOCK = threading.RLock()


class RuntimeV2DownloadError(RuntimeError):
    """A v2 artifact download failed its transport or integrity contract."""


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RuntimeV2ResumableDownloader:
    """Resume exact byte ranges and publish only a complete SHA-256-verified artifact.

    Partial bytes are retained after transport interruption. A private sidecar binds
    them to the exact signed URL, expected size and digest; mismatched partial state
    is rejected rather than reused for another candidate.
    """

    def __init__(
        self,
        *,
        allowed_hosts: set[str] | frozenset[str],
        timeout_seconds: float = 30.0,
        chunk_size: int = 256 * 1024,
        opener_factory: Callable[..., object] = build_opener,
    ) -> None:
        if (
            not isinstance(timeout_seconds, (int, float))
            or isinstance(timeout_seconds, bool)
            or not 0 < timeout_seconds <= 300
            or isinstance(chunk_size, bool)
            or not isinstance(chunk_size, int)
            or not 1 <= chunk_size <= 4 * 1024 * 1024
        ):
            raise ValueError("invalid_runtime_download_limits")
        hosts = frozenset(allowed_hosts)
        if not hosts or any(not isinstance(host, str) or host != host.lower() or not host for host in hosts):
            raise ValueError("runtime_download_hosts_required")
        self._allowed_hosts = hosts
        self._timeout = float(timeout_seconds)
        self._chunk_size = chunk_size
        self._opener_factory = opener_factory
        self._lock = _DOWNLOAD_LOCK

    def download(
        self,
        package: RuntimeContractPackage,
        destination: str | os.PathLike[str],
        *,
        checkpoint: Callable[[], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
    ) -> Path:
        if not isinstance(package, RuntimeContractPackage):
            raise RuntimeV2DownloadError("trusted_runtime_package_required")
        url = package.artifact_url
        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError as exc:
            raise RuntimeV2DownloadError("runtime_artifact_url_rejected") from exc
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.hostname.lower() not in self._allowed_hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or port not in (None, 443)
        ):
            raise RuntimeV2DownloadError("runtime_artifact_url_rejected")

        target = Path(destination).expanduser()
        if not target.is_absolute():
            raise RuntimeV2DownloadError("runtime_download_path_must_be_absolute")
        parent = target.parent
        if parent.is_symlink():
            raise RuntimeV2DownloadError("runtime_download_directory_symlink_rejected")
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if parent.is_symlink() or not parent.is_dir():
            raise RuntimeV2DownloadError("runtime_download_directory_unsafe")
        if target.is_symlink():
            raise RuntimeV2DownloadError("runtime_download_destination_symlink_rejected")

        partial = target.with_name(target.name + ".partial")
        sidecar = target.with_name(target.name + ".partial.json")
        expected = {
            "schema_version": 1,
            "runtime_id": package.runtime_id,
            "version": package.version,
            "release_id": package.release_id,
            "target": list(package.target),
            "url": url,
            "size_bytes": package.archive.size_bytes,
            "sha256": package.archive.sha256,
        }
        with self._lock:
            if partial.is_symlink() or sidecar.is_symlink():
                raise RuntimeV2DownloadError("runtime_partial_symlink_rejected")
            if target.exists():
                if not target.is_file():
                    raise RuntimeV2DownloadError("runtime_download_destination_unsafe")
                if self._matches(target, package):
                    return target
                raise RuntimeV2DownloadError("runtime_existing_artifact_mismatch")
            if sidecar.exists():
                try:
                    metadata = json.loads(sidecar.read_text(encoding="utf-8"))
                except (OSError, UnicodeError, ValueError) as exc:
                    raise RuntimeV2DownloadError("runtime_partial_metadata_invalid") from exc
                if metadata != expected:
                    raise RuntimeV2DownloadError("runtime_partial_candidate_mismatch")
            else:
                if partial.exists() and partial.stat().st_size:
                    raise RuntimeV2DownloadError("runtime_partial_metadata_missing")
                self._write_sidecar(sidecar, expected)

            offset = partial.stat().st_size if partial.exists() else 0
            if offset > package.archive.size_bytes:
                raise RuntimeV2DownloadError("runtime_partial_size_invalid")
            if offset == package.archive.size_bytes:
                if self._matches(partial, package):
                    os.replace(partial, target)
                    sidecar.unlink(missing_ok=True)
                    if os.name != "nt":
                        os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
                    return target
                partial.unlink()
                offset = 0
            headers = {
                "Accept": "application/octet-stream",
                "Accept-Encoding": "identity",
                "User-Agent": "MyAgent-Runtime-v2/1",
            }
            if offset:
                headers["Range"] = f"bytes={offset}-"
            request = Request(url, headers=headers, method="GET")
            try:
                response = self._opener_factory(_RejectRedirects()).open(
                    request, timeout=self._timeout
                )
            except HTTPError as exc:
                exc.close()
                raise RuntimeV2DownloadError("runtime_download_http_rejected") from exc
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                raise RuntimeV2DownloadError("runtime_download_transport_failed") from exc

            try:
                status = getattr(response, "status", 200)
                final_url = response.geturl() if hasattr(response, "geturl") else url
                if final_url != url:
                    raise RuntimeV2DownloadError("runtime_download_redirect_rejected")
                if offset and status == 200:
                    # The origin ignored Range. Restart from byte zero, never append.
                    offset = 0
                elif status != (206 if offset else 200):
                    raise RuntimeV2DownloadError("runtime_download_http_rejected")
                response_headers = getattr(response, "headers", {})
                if offset:
                    content_range = response_headers.get("Content-Range", "")
                    if content_range != f"bytes {offset}-{package.archive.size_bytes - 1}/{package.archive.size_bytes}":
                        raise RuntimeV2DownloadError("runtime_download_content_range_invalid")
                content_length = response_headers.get("Content-Length")
                if content_length is not None:
                    try:
                        declared = int(content_length)
                    except (TypeError, ValueError) as exc:
                        raise RuntimeV2DownloadError("runtime_download_content_length_invalid") from exc
                    if declared != package.archive.size_bytes - offset:
                        raise RuntimeV2DownloadError("runtime_download_content_length_mismatch")

                mode = "ab" if offset else "wb"
                flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if offset else os.O_TRUNC)
                if hasattr(os, "O_NOFOLLOW"):
                    flags |= os.O_NOFOLLOW
                descriptor = os.open(partial, flags, 0o600)
                received = offset
                try:
                    with os.fdopen(descriptor, mode) as output:
                        while received < package.archive.size_bytes:
                            self._check_cancelled(cancelled)
                            chunk = response.read(min(self._chunk_size, package.archive.size_bytes - received))
                            if not chunk:
                                break
                            received += len(chunk)
                            if received > package.archive.size_bytes:
                                raise RuntimeV2DownloadError("runtime_download_size_limit")
                            output.write(chunk)
                            if checkpoint is not None:
                                checkpoint()
                        if received == package.archive.size_bytes and response.read(1):
                            raise RuntimeV2DownloadError("runtime_download_size_limit")
                        output.flush()
                        os.fsync(output.fileno())
                except Exception:
                    raise
                if received != package.archive.size_bytes:
                    raise RuntimeV2DownloadError("runtime_download_incomplete")
            finally:
                close = getattr(response, "close", None)
                if callable(close):
                    close()

            if not self._matches(partial, package):
                raise RuntimeV2DownloadError("runtime_download_digest_mismatch")
            if target.exists() or target.is_symlink():
                raise RuntimeV2DownloadError("runtime_download_destination_conflict")
            os.replace(partial, target)
            sidecar.unlink(missing_ok=True)
            if os.name != "nt":
                os.chmod(target, stat.S_IRUSR | stat.S_IWUSR)
            return target

    @staticmethod
    def _check_cancelled(cancelled: Callable[[], bool] | None) -> None:
        if cancelled is not None:
            try:
                if cancelled() is True:
                    raise RuntimeV2DownloadError("runtime_download_cancelled")
            except RuntimeV2DownloadError:
                raise
            except Exception as exc:
                raise RuntimeV2DownloadError("runtime_download_cancellation_check_failed") from exc

    @staticmethod
    def _matches(path: Path, package: RuntimeContractPackage) -> bool:
        if path.is_symlink() or not path.is_file() or path.stat().st_size != package.archive.size_bytes:
            return False
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest() == package.archive.sha256

    @staticmethod
    def _write_sidecar(path: Path, document: dict[str, object]) -> None:
        descriptor, temporary = tempfile.mkstemp(prefix=".runtime-partial-", dir=path.parent)
        try:
            if os.name != "nt":
                os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(document, stream, sort_keys=True, separators=(",", ":"))
                stream.flush()
                os.fsync(stream.fileno())
            if path.is_symlink() or path.exists():
                raise RuntimeV2DownloadError("runtime_partial_metadata_conflict")
            os.replace(temporary, path)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
