"""Bounded HTTPS downloader for explicitly consented runtime packages.

Redirects are rejected rather than followed. The caller must pass a package already
selected from a trusted, signature-verified manifest and obtain consent before calling.
"""
from __future__ import annotations

from http.client import HTTPResponse
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

from agent.inference.runtime_packages import RuntimePackage


class RuntimeDownloadError(RuntimeError):
    """A runtime package download failed a transport or size policy."""


class _RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RuntimePackageDownloader:
    """Download exactly the declared number of bytes over HTTPS without redirects."""

    def __init__(
        self,
        *,
        timeout_seconds: float = 20.0,
        chunk_size: int = 64 * 1024,
        opener_factory: Callable[..., object] = build_opener,
    ) -> None:
        if timeout_seconds <= 0 or chunk_size < 1:
            raise ValueError("invalid_download_limits")
        self.timeout_seconds = timeout_seconds
        self.chunk_size = chunk_size
        self._opener_factory = opener_factory

    def download(self, package: RuntimePackage, max_bytes: int) -> bytes:
        if max_bytes != package.size_bytes or max_bytes <= 0:
            raise RuntimeDownloadError("runtime_download_limit_mismatch")
        if not package.url.startswith("https://"):
            raise RuntimeDownloadError("runtime_download_https_required")
        opener = self._opener_factory(_RejectRedirects())
        request = Request(
            package.url,
            headers={"Accept": "application/octet-stream", "User-Agent": "MyAgent-Runtime-Updater/1"},
            method="GET",
        )
        try:
            response = opener.open(request, timeout=self.timeout_seconds)
        except HTTPError as exc:
            # HTTPError also represents redirects because the redirect handler refuses them.
            # It owns the response body; close it explicitly on this failure path.
            exc.close()
            raise RuntimeDownloadError("runtime_download_http_rejected") from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise RuntimeDownloadError("runtime_download_transport_failed") from exc

        try:
            status = getattr(response, "status", 200)
            if status != 200:
                raise RuntimeDownloadError("runtime_download_http_rejected")
            final_url = response.geturl() if hasattr(response, "geturl") else package.url
            if final_url != package.url:
                raise RuntimeDownloadError("runtime_download_redirect_rejected")
            headers = getattr(response, "headers", {})
            length = headers.get("Content-Length") if headers is not None else None
            if length is not None:
                try:
                    declared_length = int(length)
                except (TypeError, ValueError) as exc:
                    raise RuntimeDownloadError("runtime_download_content_length_invalid") from exc
                if declared_length != max_bytes:
                    raise RuntimeDownloadError("runtime_download_content_length_mismatch")

            chunks: list[bytes] = []
            received = 0
            while received <= max_bytes:
                chunk = response.read(min(self.chunk_size, max_bytes + 1 - received))
                if not chunk:
                    break
                received += len(chunk)
                if received > max_bytes:
                    raise RuntimeDownloadError("runtime_download_size_limit")
                chunks.append(chunk)
            if received != max_bytes:
                raise RuntimeDownloadError("runtime_download_size_mismatch")
            return b"".join(chunks)
        finally:
            close = getattr(response, "close", None)
            if callable(close):
                close()
