"""Bounded, digest-verified Hugging Face artifact download into a chosen model store.

This service is an explicit download primitive only. It does not install runtimes,
load models, mark a model trusted, or enable generation.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import tempfile
from urllib.parse import quote, urljoin, urlsplit

import httpx

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
    validate_sha256,
)

_HF_ROOT = "https://huggingface.co"
_ALLOWED_REDIRECT_SUFFIXES = (".huggingface.co", ".xethub.hf.co")
_ALLOWED_EXACT_HOSTS = {"huggingface.co"}
_DEFAULT_MAX_ARTIFACT_BYTES = 8 * 1024**3
_CHUNK_BYTES = 1024 * 1024
_REDIRECT_CODES = {301, 302, 303, 307, 308}


class ModelArtifactDownloadError(RuntimeError):
    """The selected model artifact could not be downloaded safely."""


def _allowed_download_url(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        host = (parsed.hostname or "").lower().rstrip(".")
        is_allowed_host = (
            host in _ALLOWED_EXACT_HOSTS
            or any(host.endswith(suffix) for suffix in _ALLOWED_REDIRECT_SUFFIXES)
            or host == "cdn.hf.co"
            or host.endswith(".cdn.hf.co")
        )
        return (
            parsed.scheme == "https"
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and not parsed.fragment
            and is_allowed_host
        )
    except ValueError:
        return False


class HuggingFaceModelArtifactDownloader:
    """Download one file pinned to an immutable commit, requiring an expected SHA-256."""

    def __init__(self, *, timeout_seconds: float = 30.0, max_artifact_bytes: int = _DEFAULT_MAX_ARTIFACT_BYTES):
        if not 0.1 <= timeout_seconds <= 300:
            raise ValueError("timeout_seconds must be between 0.1 and 300 seconds")
        if isinstance(max_artifact_bytes, bool) or not isinstance(max_artifact_bytes, int) or not 1 <= max_artifact_bytes <= _DEFAULT_MAX_ARTIFACT_BYTES:
            raise ValueError("invalid_max_artifact_bytes")
        self.timeout_seconds = timeout_seconds
        self.max_artifact_bytes = max_artifact_bytes

    async def download(
        self,
        *,
        repo_id: str,
        revision: str,
        filename: str,
        expected_sha256: str,
        model_store_root: str | Path,
        consent_granted: bool,
        progress_callback=None,
        source_path: str | None = None,
    ) -> dict[str, object]:
        """``source_path`` is the file's repository path when it is not at the root."""
        if consent_granted is not True:
            raise ModelArtifactDownloadError("explicit_download_consent_required")
        try:
            repo_id = validate_hugging_face_repo_id(repo_id)
            revision = validate_hugging_face_revision(revision)
            expected_sha256 = validate_sha256(expected_sha256)
            if (
                not isinstance(filename, str) or not filename or len(filename) > 255
                or filename in {".", ".."} or "/" in filename or "\\" in filename
                or filename.startswith(".") or any(ord(ch) < 32 for ch in filename)
            ):
                raise ModelSourceValidationError("filename must be a simple artifact filename")
            if source_path is not None and (
                not isinstance(source_path, str) or len(source_path) > 512
                or "\\" in source_path or any(ord(ch) < 32 for ch in source_path)
                or any(part in {"", ".", ".."} for part in source_path.split("/"))
                or source_path.split("/")[-1] != filename
            ):
                raise ModelSourceValidationError("invalid repository path")
        except ModelSourceValidationError as exc:
            raise ModelArtifactDownloadError("invalid_model_artifact_reference") from exc

        try:
            root_input = Path(model_store_root).expanduser()
            if not root_input.is_absolute() or root_input.is_symlink():
                raise ValueError("unsafe_model_store_root")
            root = root_input.resolve(strict=True)
            if not root.is_dir() or root.is_symlink():
                raise ValueError("unsafe_model_store_root")
            destination = root / filename
            if destination.exists() or destination.is_symlink():
                raise FileExistsError("model_artifact_already_exists")
        except (OSError, TypeError, ValueError) as exc:
            raise ModelArtifactDownloadError("model_store_unavailable_or_destination_exists") from exc

        encoded_repo = "/".join(quote(part, safe="") for part in repo_id.split("/"))
        encoded_filename = quote(source_path or filename, safe="/")
        url = f"{_HF_ROOT}/{encoded_repo}/resolve/{revision}/{encoded_filename}?download=true"
        if not _allowed_download_url(url):
            raise ModelArtifactDownloadError("model_download_url_rejected")

        fd = -1
        temp_path: Path | None = None
        try:
            fd, temp_name = tempfile.mkstemp(prefix=".myagent-model-", suffix=".partial", dir=root)
            temp_path = Path(temp_name)
            digest = hashlib.sha256()
            total = 0
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                trust_env=False,
                follow_redirects=False,
            ) as client:
                for _ in range(6):
                    async with client.stream("GET", url, headers={"Accept-Encoding": "identity"}) as response:
                        if response.status_code in _REDIRECT_CODES:
                            location = response.headers.get("location")
                            if not location:
                                raise ModelArtifactDownloadError("download_redirect_missing_location")
                            next_url = urljoin(str(response.url), location)
                            if not _allowed_download_url(next_url):
                                # Include only the normalized hostname to support
                                # diagnosing legitimate CDN changes. Never emit
                                # the full redirect URL, which may contain a
                                # time-limited signed query string.
                                rejected_host = (urlsplit(next_url).hostname or "<missing>").lower().rstrip(".")
                                raise ModelArtifactDownloadError(
                                    f"download_redirect_host_rejected:{rejected_host}"
                                )
                            url = next_url
                            continue
                        response.raise_for_status()
                        declared_length = response.headers.get("content-length")
                        total_bytes = None
                        if declared_length is not None:
                            try:
                                total_bytes = int(declared_length)
                                if total_bytes > self.max_artifact_bytes:
                                    raise ModelArtifactDownloadError("model_artifact_exceeds_size_limit")
                            except ValueError as exc:
                                raise ModelArtifactDownloadError("invalid_download_content_length") from exc
                        with os.fdopen(fd, "wb") as output:
                            fd = -1
                            async for chunk in response.aiter_bytes(_CHUNK_BYTES):
                                if not chunk:
                                    continue
                                total += len(chunk)
                                if total > self.max_artifact_bytes:
                                    raise ModelArtifactDownloadError("model_artifact_exceeds_size_limit")
                                digest.update(chunk)
                                output.write(chunk)
                                if progress_callback is not None:
                                    progress_callback(total, total_bytes)
                            output.flush()
                            os.fsync(output.fileno())
                        break
                else:
                    raise ModelArtifactDownloadError("too_many_download_redirects")

            if total == 0:
                raise ModelArtifactDownloadError("empty_model_artifact")
            actual_sha256 = digest.hexdigest()
            if actual_sha256 != expected_sha256:
                raise ModelArtifactDownloadError("model_artifact_digest_mismatch")
            # Publish with an atomic no-overwrite operation. os.replace() would
            # overwrite a destination created by a concurrent download/process
            # after the earlier existence checks.
            try:
                os.link(temp_path, destination)
            except FileExistsError as exc:
                raise ModelArtifactDownloadError("model_artifact_destination_changed") from exc
            temp_path.unlink()
            temp_path = None
            return {
                "status": "downloaded_and_digest_verified",
                "model_id": repo_id,
                "revision": revision,
                "artifact_filename": filename,
                "path": str(destination),
                "size_bytes": total,
                "sha256": actual_sha256,
                "download_started": True,
                "generation_enabled": False,
                "model_loaded": False,
                "installation_enabled": False,
            }
        except ModelArtifactDownloadError:
            raise
        except (httpx.HTTPError, OSError, ValueError) as exc:
            raise ModelArtifactDownloadError("model_artifact_download_failed") from exc
        finally:
            if fd >= 0:
                os.close(fd)
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
