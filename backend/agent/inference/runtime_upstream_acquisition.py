"""Direct, consent-gated acquisition of official GitHub Runtime release assets.

This adapter is intentionally limited to curated upstream repositories. It resolves
only assets whose names explicitly identify the requested host target, downloads
from GitHub's release endpoints/CDN, and verifies publisher SHA-256 when supplied.
It does not claim that a locally computed digest is an upstream authenticity proof.
"""
from __future__ import annotations

import asyncio
import errno
import hashlib
import json
import os
import re
import tempfile
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from agent.inference.runtime_discovery import _OFFICIAL_BY_REPOSITORY

_OLLAMA_REPOSITORY = "ollama/ollama"
_OLLAMA_WINDOWS_X64_ASSET = "ollama-windows-amd64.zip"
_GITHUB_RELEASE_ASSET_ADAPTERS = frozenset({"ggml-org/llama.cpp", "leejet/stable-diffusion.cpp", _OLLAMA_REPOSITORY})
# The GitHub releases-list endpoint embeds asset metadata for every release.
# Keep the response bounded, but allow the 30-release window used to find the
# newest platform-specific llama.cpp archive.
_MAX_RELEASE_JSON_BYTES = 16 * 1024 * 1024
_MAX_ASSET_BYTES = 2 * 1024**3
_GITHUB_ASSET_HOSTS = frozenset({
    "github.com",
    "release-assets.githubusercontent.com",
    "objects.githubusercontent.com",
    "github-releases.githubusercontent.com",
})
_TARGET_PATTERNS = {
    ("darwin", "arm64"): re.compile(r"(?:macos|darwin).*(?:arm64|aarch64)|(?:arm64|aarch64).*(?:macos|darwin)", re.IGNORECASE),
    ("darwin", "x86_64"): re.compile(r"(?:macos|darwin).*(?:x86_64|amd64|x64)|(?:x86_64|amd64|x64).*(?:macos|darwin)", re.IGNORECASE),
    ("windows", "x86_64"): re.compile(r"(?:windows|win(?:32|64)?[-_.]).*(?:x86_64|amd64|x64)|(?:x86_64|amd64|x64).*(?:windows|win(?:32|64)?[-_.])", re.IGNORECASE),
    ("windows", "arm64"): re.compile(r"(?:windows|win(?:32|64)?[-_.]).*(?:arm64|aarch64)|(?:arm64|aarch64).*(?:windows|win(?:32|64)?[-_.])", re.IGNORECASE),
}


def _matches_release_asset(repository: str, target: tuple[str, str], name: object) -> bool:
    """Apply source-specific asset identity rules; filenames are not generic evidence."""
    if not isinstance(name, str):
        return False
    if repository == "leejet/stable-diffusion.cpp":
        return (
            target == ("darwin", "arm64")
            and re.fullmatch(
                r"sd-[A-Za-z0-9._-]+-bin-Darwin-macOS-[0-9.]+-arm64\\.zip",
                name,
            ) is not None
        )
    if repository == _OLLAMA_REPOSITORY:
        # Admit only the standalone Windows x64 archive. Other Ollama packages
        # require separate host and installation contracts.
        return target == ("windows", "x86_64") and name == _OLLAMA_WINDOWS_X64_ASSET
    pattern = _TARGET_PATTERNS.get(target)
    return pattern is not None and pattern.search(name) is not None


class RuntimeUpstreamAcquisitionError(RuntimeError):
    """An official upstream release asset could not be resolved or downloaded."""


def _download_failure_code(error: BaseException) -> str:
    """Classify transport and local I/O failures without exposing exception text."""
    if isinstance(error, httpx.TimeoutException):
        return "runtime_upstream_download_timeout"
    if isinstance(error, httpx.ConnectError):
        return "runtime_upstream_download_connect_failed"
    if isinstance(error, httpx.ReadError):
        return "runtime_upstream_download_read_failed"
    if isinstance(error, httpx.WriteError):
        return "runtime_upstream_download_write_failed"
    if isinstance(error, httpx.RemoteProtocolError):
        return "runtime_upstream_download_protocol_failed"
    if isinstance(error, httpx.ProxyError):
        return "runtime_upstream_download_proxy_failed"
    if isinstance(error, httpx.HTTPError):
        return "runtime_upstream_download_network_failed"
    if isinstance(error, OSError):
        if error.errno in {errno.EACCES, errno.EPERM}:
            return "runtime_upstream_download_storage_permission_denied"
        if error.errno == errno.ENOSPC:
            return "runtime_upstream_download_storage_full"
        if error.errno == errno.EIO:
            return "runtime_upstream_download_storage_io_failed"
        return "runtime_upstream_download_storage_failed"
    return "runtime_upstream_download_io_failed"


@dataclass(frozen=True, slots=True)
class OfficialReleaseAsset:
    repository: str
    tag_name: str
    release_url: str
    name: str
    download_url: str
    size_bytes: int
    publisher_sha256: str | None
    target_os: str
    target_architecture: str
    is_prerelease: bool = False


class OfficialGitHubRuntimeAcquirer:
    """Resolve and download one exact asset from an allowlisted official GitHub release."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 30.0,
        max_asset_bytes: int = _MAX_ASSET_BYTES,
    ) -> None:
        if not 0 < timeout_seconds <= 300:
            raise ValueError("runtime_upstream_timeout_invalid")
        if isinstance(max_asset_bytes, bool) or not isinstance(max_asset_bytes, int) or not 1 <= max_asset_bytes <= _MAX_ASSET_BYTES:
            raise ValueError("runtime_upstream_asset_limit_invalid")
        self._client = client
        self._timeout = timeout_seconds
        self._max_asset_bytes = max_asset_bytes

    async def resolve_latest(
        self, repository: str, *, os_name: str, architecture: str
    ) -> OfficialReleaseAsset:
        if (
            not isinstance(repository, str)
            or repository.casefold() not in _OFFICIAL_BY_REPOSITORY
            or repository != _OFFICIAL_BY_REPOSITORY[repository.casefold()]["repository"]
        ):
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_repository_not_allowlisted")
        if repository not in _GITHUB_RELEASE_ASSET_ADAPTERS:
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_source_adapter_not_registered")
        if not isinstance(os_name, str) or not isinstance(architecture, str):
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_target_invalid")
        target = (os_name.strip().lower(), architecture.strip().lower())
        if target not in _TARGET_PATTERNS or (
            repository == _OLLAMA_REPOSITORY and target != ("windows", "x86_64")
        ):
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_target_unsupported")

        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "MYAGENT-Runtime-Acquisition",
            },
        )
        try:
            endpoint = (
                f"https://api.github.com/repos/{repository}/releases?per_page=30"
                if repository == "ggml-org/llama.cpp"
                else f"https://api.github.com/repos/{repository}/releases/latest"
            )
            async with client.stream("GET", endpoint) as response:
                if response.status_code != 200:
                    remaining = response.headers.get("X-RateLimit-Remaining")
                    if response.status_code == 429 or (
                        response.status_code == 403 and remaining == "0"
                    ):
                        reason_code = "runtime_upstream_github_rate_limited"
                    elif response.status_code == 403:
                        reason_code = "runtime_upstream_github_access_denied"
                    elif response.status_code == 404:
                        reason_code = "runtime_upstream_release_endpoint_not_found"
                    else:
                        reason_code = f"runtime_upstream_github_http_{response.status_code}"
                    raise RuntimeUpstreamAcquisitionError(reason_code)
                content_length = response.headers.get("Content-Length")
                if content_length is not None and (
                    not content_length.isdigit() or int(content_length) > _MAX_RELEASE_JSON_BYTES
                ):
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_release_size_limit")
                chunks: list[bytes] = []
                received = 0
                async for chunk in response.aiter_bytes():
                    received += len(chunk)
                    if received > _MAX_RELEASE_JSON_BYTES:
                        raise RuntimeUpstreamAcquisitionError("runtime_upstream_release_size_limit")
                    chunks.append(chunk)
            payload = json.loads(b"".join(chunks).decode("utf-8", errors="strict"))
            if repository == "ggml-org/llama.cpp":
                if not isinstance(payload, list) or not payload:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_release_invalid")
                releases = payload[:30]
            else:
                releases = [payload]
            for release in releases:
                if (
                    not isinstance(release, dict)
                    or release.get("draft") is True
                    or type(release.get("prerelease")) is not bool
                ):
                    continue
                tag = release.get("tag_name")
                release_url = release.get("html_url")
                if (
                    not isinstance(tag, str) or not tag or len(tag) > 128
                    or release_url != f"https://github.com/{repository}/releases/tag/{tag}"
                ):
                    continue

                matches: list[OfficialReleaseAsset] = []
                assets = release.get("assets")
                if not isinstance(assets, list):
                    continue
                for item in assets[:100]:
                    if not isinstance(item, dict):
                        continue
                    name = item.get("name")
                    url = item.get("browser_download_url")
                    size = item.get("size")
                    if (
                        not isinstance(name, str) or not name or len(name) > 256
                        or not isinstance(url, str)
                        or isinstance(size, bool) or not isinstance(size, int)
                        or not 1 <= size <= self._max_asset_bytes
                        or not _matches_release_asset(repository, target, name)
                    ):
                        continue
                    parsed = urlsplit(url)
                    if (
                        parsed.scheme != "https" or parsed.hostname != "github.com"
                        or parsed.username or parsed.password or parsed.port not in (None, 443)
                        or parsed.query or parsed.fragment
                        or not parsed.path.startswith(f"/{repository}/releases/download/{tag}/")
                        or parsed.path.rsplit("/", 1)[-1] != name
                    ):
                        continue
                    raw_digest = item.get("digest")
                    publisher_digest = None
                    if isinstance(raw_digest, str) and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", raw_digest):
                        publisher_digest = raw_digest.split(":", 1)[1].lower()
                    matches.append(OfficialReleaseAsset(
                        repository=repository,
                        tag_name=tag,
                        release_url=release_url,
                        name=name,
                        download_url=url,
                        size_bytes=size,
                        publisher_sha256=publisher_digest,
                        target_os=target[0],
                        target_architecture=target[1],
                        is_prerelease=release["prerelease"],
                    ))
                if len(matches) > 1:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_asset_ambiguous")
                if len(matches) == 1:
                    return matches[0]
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_asset_not_found")
        except RuntimeUpstreamAcquisitionError:
            raise
        except httpx.TimeoutException as exc:
            raise RuntimeUpstreamAcquisitionError(
                "runtime_upstream_github_timeout"
            ) from exc
        except httpx.HTTPError as exc:
            raise RuntimeUpstreamAcquisitionError(
                "runtime_upstream_github_network_error"
            ) from exc
        except (ValueError, TypeError) as exc:
            raise RuntimeUpstreamAcquisitionError(
                "runtime_upstream_release_invalid"
            ) from exc
        finally:
            if owns_client:
                await client.aclose()

    async def download(
        self,
        asset: OfficialReleaseAsset,
        *,
        destination_root: str | os.PathLike[str],
        consent: bool,
        progress=None,
        cancelled=None,
    ) -> dict[str, object]:
        if consent is not True:
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_explicit_consent_required")
        if not isinstance(asset, OfficialReleaseAsset):
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_asset_invalid")
        parsed = urlsplit(asset.download_url)
        if (
            asset.repository not in _GITHUB_RELEASE_ASSET_ADAPTERS
            or asset.repository not in _OFFICIAL_BY_REPOSITORY
            or asset.repository != _OFFICIAL_BY_REPOSITORY[asset.repository]["repository"]
            or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", asset.tag_name)
            or type(asset.is_prerelease) is not bool
            or asset.target_os not in {"darwin", "windows"}
            or asset.target_architecture not in {"arm64", "x86_64"}
            or isinstance(asset.size_bytes, bool) or not isinstance(asset.size_bytes, int)
            or not 1 <= asset.size_bytes <= self._max_asset_bytes
            or parsed.scheme != "https" or parsed.hostname != "github.com"
            or parsed.username or parsed.password or parsed.port not in (None, 443)
            or not parsed.path.startswith(f"/{asset.repository}/releases/download/{asset.tag_name}/")
            or parsed.query or parsed.fragment
            or asset.release_url != f"https://github.com/{asset.repository}/releases/tag/{asset.tag_name}"
            or (asset.publisher_sha256 is not None and (not isinstance(asset.publisher_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", asset.publisher_sha256)))
            or not isinstance(asset.name, str) or not asset.name.lower().endswith((".zip", ".tar.gz"))
            or not _matches_release_asset(
                asset.repository,
                (asset.target_os, asset.target_architecture),
                asset.name,
            )
        ):
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_asset_url_rejected")

        root = Path(destination_root).expanduser()
        if not root.is_absolute() or root.is_symlink():
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_storage_unsafe")
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        if root.is_symlink() or not root.is_dir():
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_storage_unsafe")
        if os.name != "nt" and root.stat().st_mode & 0o077:
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_storage_permissions_rejected")
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", asset.name)[:180]
        destination = root / f"{asset.repository.replace('/', '--')}--{asset.tag_name}--{safe_name}"
        if destination.exists() or destination.is_symlink():
            raise RuntimeUpstreamAcquisitionError("runtime_upstream_destination_exists")
        fd, temp_name = tempfile.mkstemp(prefix=".upstream-", suffix=".partial", dir=root)
        temp_path = Path(temp_name)
        os.close(fd)
        digest = hashlib.sha256()
        received = 0
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            follow_redirects=False,
            headers={"User-Agent": "MYAGENT-Runtime-Acquisition", "Accept-Encoding": "identity"},
        )
        redirect_response = None
        try:
            async with client.stream("GET", asset.download_url) as response:
                if response.status_code not in (301, 302, 303, 307, 308):
                    download_response = response
                    stream_url = str(response.url)
                else:
                    location = response.headers.get("Location")
                    if not location:
                        raise RuntimeUpstreamAcquisitionError("runtime_upstream_redirect_invalid")
                    redirect_url = response.url.join(location)
                    if (
                        redirect_url.scheme != "https"
                        or redirect_url.host not in _GITHUB_ASSET_HOSTS
                        or redirect_url.username or redirect_url.password
                        or redirect_url.port not in (None, 443)
                    ):
                        raise RuntimeUpstreamAcquisitionError("runtime_upstream_redirect_rejected")
                    download_response = await client.send(
                        client.build_request("GET", redirect_url, headers={"Accept-Encoding": "identity"}),
                        stream=True,
                    )
                    redirect_response = download_response
                    stream_url = str(redirect_url)
                if download_response.status_code != 200:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_http_error")
                final = urlsplit(stream_url)
                if final.scheme != "https" or final.hostname not in _GITHUB_ASSET_HOSTS:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_host_rejected")
                content_length = download_response.headers.get("Content-Length")
                if content_length is not None and (
                    not content_length.isdigit() or int(content_length) != asset.size_bytes
                ):
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_size_mismatch")
                output = await asyncio.to_thread(temp_path.open, "wb")
                try:
                    async for chunk in download_response.aiter_bytes(1024 * 1024):
                        if callable(cancelled) and cancelled():
                            raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_cancelled")
                        received += len(chunk)
                        if received > asset.size_bytes or received > self._max_asset_bytes:
                            raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_size_limit")
                        digest.update(chunk)
                        await asyncio.to_thread(output.write, chunk)
                        if callable(progress):
                            progress({"stage": "downloading", "completed": received, "total": asset.size_bytes})
                    await asyncio.to_thread(output.flush)
                    await asyncio.to_thread(os.fsync, output.fileno())
                finally:
                    await asyncio.to_thread(output.close)
                if received != asset.size_bytes:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_download_size_mismatch")
                actual_digest = digest.hexdigest()
                if asset.publisher_sha256 is not None and actual_digest != asset.publisher_sha256:
                    raise RuntimeUpstreamAcquisitionError("runtime_upstream_publisher_digest_mismatch")
                os.replace(temp_path, destination)
                if os.name != "nt":
                    os.chmod(destination, 0o600)
                return {
                    "repository": asset.repository,
                    "version": asset.tag_name,
                    "asset_name": asset.name,
                    "path": str(destination),
                    "size_bytes": received,
                    "sha256": actual_digest,
                    "publisher_digest_status": "verified" if asset.publisher_sha256 else "not_provided",
                    "source_url": asset.release_url,
                    "download_url": asset.download_url,
                    "target": {"os": asset.target_os, "architecture": asset.target_architecture},
                }
        except RuntimeUpstreamAcquisitionError:
            raise
        except (httpx.HTTPError, OSError, ValueError) as exc:
            raise RuntimeUpstreamAcquisitionError(
                _download_failure_code(exc)
            ) from exc
        finally:
            with suppress(OSError):
                temp_path.unlink(missing_ok=True)
            if redirect_response is not None:
                await redirect_response.aclose()
            if owns_client:
                await client.aclose()
