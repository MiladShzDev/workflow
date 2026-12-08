"""Resumable, digest-verified Hugging Face model package acquisition.

A package is pinned to one immutable revision and a reviewed file manifest.
Partial bytes are retained across cancellation/restart and are never inventory
entries. Only digest-verified files are atomically published.
"""
from __future__ import annotations

import asyncio
import errno
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlsplit

import httpx

from agent.inference.gguf_compatibility_inspector import (
    GGML_TYPES,
    GGUFArrayFingerprint,
    GGUFCompatibilityInspector,
    GGUFCompatibilityInventory,
)
from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
    validate_sha256,
)

_HF_ROOT = "https://huggingface.co"
_ALLOWED_SUFFIXES = (".huggingface.co", ".xethub.hf.co", ".cdn.hf.co")
_CHUNK = 1024 * 1024
_MAX_FILE_BYTES = 64 * 1024**3
_MAX_PACKAGE_BYTES = 64 * 1024**3
_MAX_FILES = 256
_REDIRECTS = {301, 302, 303, 307, 308}


class ModelPackageDownloadError(RuntimeError):
    """A package could not be acquired safely."""


def _safe_url(url: str) -> bool:
    try:
        p = urlsplit(url)
        host = (p.hostname or "").lower().rstrip(".")
        return (
            p.scheme == "https" and p.username is None and p.password is None
            and p.port in (None, 443) and not p.fragment
            and (host == "huggingface.co" or any(host.endswith(s) for s in _ALLOWED_SUFFIXES))
        )
    except ValueError:
        return False


def _validate_file(item: dict[str, Any]) -> tuple[str, str, int | None]:
    if not isinstance(item, dict) or set(item) - {"filename", "sha256", "git_sha1", "size_bytes"}:
        raise ModelPackageDownloadError("invalid_package_file")
    name = item.get("filename")
    if (not isinstance(name, str) or not name or len(name) > 512 or name.startswith("/")
            or "\\" in name or any(part in {"", ".", ".."} for part in name.split("/"))
            or any(ord(ch) < 32 for ch in name)):
        raise ModelPackageDownloadError("invalid_package_filename")
    digest = item.get("sha256")
    git_sha1 = item.get("git_sha1")
    if digest is not None:
        try:
            digest = validate_sha256(digest)
        except (ModelSourceValidationError, TypeError) as exc:
            raise ModelPackageDownloadError("invalid_package_digest") from exc
    if git_sha1 is not None and (
        not isinstance(git_sha1, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", git_sha1)
    ):
        raise ModelPackageDownloadError("invalid_package_git_digest")
    if digest is None and git_sha1 is None:
        raise ModelPackageDownloadError("missing_package_digest")
    selected_digest = digest if digest is not None else "git-sha1:" + git_sha1.lower()
    size = item.get("size_bytes")
    if isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= _MAX_FILE_BYTES:
        raise ModelPackageDownloadError("invalid_package_size")
    return name, selected_digest, size


def _validate_model_metadata(value: object) -> dict[str, object]:
    """Bound and normalize source-pinned, non-executable model metadata."""
    if not isinstance(value, dict) or set(value) - {
        "pipeline_tag", "architectures", "model_type", "library_name",
        "tags", "metadata_source",
    }:
        raise ModelPackageDownloadError("invalid_model_metadata")
    pipeline_tag = value.get("pipeline_tag")
    if pipeline_tag is not None and (
        not isinstance(pipeline_tag, str)
        or not re.fullmatch(r"[a-z][a-z0-9._-]{0,99}", pipeline_tag)
    ):
        raise ModelPackageDownloadError("invalid_model_metadata")
    architectures = value.get("architectures", [])
    if (
        not isinstance(architectures, list)
        or len(architectures) > 16
        or any(
            not isinstance(item, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", item)
            for item in architectures
        )
        or len(set(architectures)) != len(architectures)
    ):
        raise ModelPackageDownloadError("invalid_model_metadata")
    normalized = {"pipeline_tag": pipeline_tag, "architectures": architectures}
    for key in ("model_type", "library_name"):
        item = value.get(key)
        if item is not None and (
            not isinstance(item, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", item)
        ):
            raise ModelPackageDownloadError("invalid_model_metadata")
        normalized[key] = item
    tags = value.get("tags", [])
    if (
        not isinstance(tags, list)
        or len(tags) > 64
        or any(
            not isinstance(item, str) or not item or len(item) > 100
            or any(ord(char) < 32 for char in item)
            for item in tags
        )
    ):
        raise ModelPackageDownloadError("invalid_model_metadata")
    normalized["tags"] = tags
    normalized["metadata_source"] = "hugging_face_pinned_revision"
    return normalized


class HuggingFaceModelPackageDownloader:
    """Download a reviewed set of files into a revision-specific model directory."""

    def __init__(
        self, *, timeout_seconds: float = 30.0, max_file_bytes: int = _MAX_FILE_BYTES,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not 0.1 <= timeout_seconds <= 300 or not 1 <= max_file_bytes <= _MAX_FILE_BYTES:
            raise ValueError("invalid_downloader_limits")
        self.timeout_seconds = timeout_seconds
        self.max_file_bytes = max_file_bytes
        self._transport = transport

    @staticmethod
    def model_directory(root: str | Path, repo_id: str, revision: str, *, create: bool = True) -> Path:
        repo = validate_hugging_face_repo_id(repo_id)
        rev = validate_hugging_face_revision(revision)
        identity = hashlib.sha256(f"{repo}@{rev}".encode()).hexdigest()[:20]
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", repo.replace("/", "--")).strip(".-")[:72] or "model"
        base = Path(root).expanduser()
        if not base.is_absolute() or base.is_symlink():
            raise ModelPackageDownloadError("unsafe_model_store_root")
        base = base.resolve(strict=True)
        if not base.is_dir() or base.is_symlink():
            raise ModelPackageDownloadError("unsafe_model_store_root")
        target = base / f"{slug}-{identity}"
        if create:
            target.mkdir(mode=0o700, parents=False, exist_ok=True)
        resolved = target.resolve(strict=True)
        if resolved.parent != base or target.is_symlink() or not resolved.is_dir():
            raise ModelPackageDownloadError("unsafe_model_directory")
        return resolved

    async def download(
        self, *, repo_id: str, revision: str, files: list[dict[str, Any]],
        model_store_root: str | Path, consent_granted: bool,
        hf_token: str | None = None,
        progress_callback: Callable[[int, int | None, str], None] | None = None,
        package_type: str = "gguf",
        model_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not isinstance(package_type, str) or package_type not in {"gguf", "mlx_image", "model_package", "whisper_cpp"}:
            raise ModelPackageDownloadError("unsupported_model_package_type")
        if model_metadata is None:
            model_metadata = {}
        model_metadata = _validate_model_metadata(model_metadata)
        if consent_granted is not True:
            raise ModelPackageDownloadError("explicit_download_consent_required")
        if hf_token is not None and (not isinstance(hf_token, str) or not re.fullmatch(r"hf_[A-Za-z0-9._~+/-]{10,4096}={0,2}", hf_token)):
            raise ModelPackageDownloadError("invalid_hugging_face_token")
        repo_id = validate_hugging_face_repo_id(repo_id)
        revision = validate_hugging_face_revision(revision)
        if not isinstance(files, list) or not 1 <= len(files) <= _MAX_FILES:
            raise ModelPackageDownloadError("invalid_package_file_count")
        validated = [_validate_file(item) for item in files]
        if (
            package_type == "whisper_cpp"
            and (
                repo_id != "ggerganov/whisper.cpp"
                or model_metadata.get("pipeline_tag") != "automatic_speech_recognition"
                or len(validated) != 1
                or re.fullmatch(r"ggml-[a-z0-9][a-z0-9._-]{0,80}\.bin", validated[0][0]) is None
            )
        ):
            raise ModelPackageDownloadError("invalid_whisper_cpp_model_package")
        if len({name for name, _, _ in validated}) != len(validated):
            raise ModelPackageDownloadError("duplicate_package_filename")
        folder = self.model_directory(model_store_root, repo_id, revision)
        manifest = folder / ".myagent-package.json"
        manifest_data = {
            "repo_id": repo_id, "revision": revision, "package_type": package_type,
            "model_metadata": model_metadata,
            "files": [
                {"filename": n, "sha256": h if not h.startswith("git-sha1:") else None,
                 "git_sha1": h.removeprefix("git-sha1:") if h.startswith("git-sha1:") else None,
                 "size_bytes": s}
                for n, h, s in validated
            ],
        }
        if manifest.is_symlink():
            raise ModelPackageDownloadError("unsafe_resume_manifest")
        if manifest.exists():
            try:
                prior = json.loads(manifest.read_text("utf-8"))
            except (OSError, ValueError) as exc:
                raise ModelPackageDownloadError("invalid_resume_manifest") from exc
            # Journals/manifests written before package typing represent the
            # original GGUF-only lifecycle; preserve their resumability.
            if isinstance(prior, dict):
                prior.setdefault("package_type", "gguf")
                prior.setdefault("model_metadata", model_metadata)
                if isinstance(prior.get("files"), list):
                    for prior_file in prior["files"]:
                        if isinstance(prior_file, dict):
                            prior_file.setdefault("git_sha1", None)
            if prior != manifest_data:
                # Complete Download may extend an older verified package. Every
                # existing entry must be an exact subset of the new pinned set.
                prior_files = prior.get("files") if isinstance(prior, dict) else None
                incoming_by_name = {
                    item["filename"]: item for item in manifest_data["files"]
                }
                compatible_subset = (
                    isinstance(prior, dict)
                    and prior.get("repo_id") == repo_id
                    and prior.get("revision") == revision
                    and prior.get("package_type") == package_type
                    and prior.get("model_metadata") in ({}, model_metadata)
                    and isinstance(prior_files, list)
                    and len(prior_files) <= len(manifest_data["files"])
                    and all(
                        isinstance(item, dict)
                        and isinstance(item.get("filename"), str)
                        and item["filename"] in incoming_by_name
                        and {
                            "filename": item.get("filename"),
                            "sha256": item.get("sha256"),
                            "git_sha1": item.get("git_sha1"),
                            "size_bytes": item.get("size_bytes"),
                        } == incoming_by_name[item["filename"]]
                        for item in prior_files
                    )
                )
                if not compatible_subset:
                    raise ModelPackageDownloadError("resume_manifest_mismatch")
                fd, temp = tempfile.mkstemp(prefix=".manifest-", dir=folder)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as stream:
                        json.dump(manifest_data, stream, sort_keys=True)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temp, manifest)
                finally:
                    Path(temp).unlink(missing_ok=True)
        else:
            fd, temp = tempfile.mkstemp(prefix=".manifest-", dir=folder)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(manifest_data, stream, sort_keys=True)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp, manifest)
            finally:
                Path(temp).unlink(missing_ok=True)

        total_expected = sum(size for _, _, size in validated)
        if total_expected > _MAX_PACKAGE_BYTES:
            raise ModelPackageDownloadError("model_package_size_limit")
        try:
            retained = 0
            for filename, _, expected_size in validated:
                target = folder.joinpath(*filename.split("/"))
                partial_path = target.with_name(target.name + ".myagent.partial")
                if target.is_file() and not target.is_symlink():
                    retained += min(target.stat().st_size, expected_size or 0)
                elif partial_path.is_file() and not partial_path.is_symlink():
                    retained += min(partial_path.stat().st_size, expected_size or 0)
            if shutil.disk_usage(folder).free < max(0, total_expected - retained):
                raise ModelPackageDownloadError("insufficient_disk_space")
        except ModelPackageDownloadError:
            raise
        except OSError as exc:
            raise ModelPackageDownloadError(_storage_error_code(exc)) from None
        total_done = 0
        results = []
        for filename, expected_digest, expected_size in validated:
            destination = folder.joinpath(*filename.split("/"))
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            resolved_parent = destination.parent.resolve(strict=True)
            if folder not in (resolved_parent, *resolved_parent.parents) or destination.is_symlink():
                raise ModelPackageDownloadError("unsafe_package_destination")
            if destination.exists():
                if not destination.is_file():
                    raise ModelPackageDownloadError("existing_package_file_digest_mismatch")
                existing_sha = await asyncio.to_thread(_sha256_file, destination)
                if expected_digest.startswith("git-sha1:"):
                    existing_git = await asyncio.to_thread(_git_blob_sha1_file, destination)
                    valid_existing = existing_git == expected_digest.removeprefix("git-sha1:")
                else:
                    valid_existing = existing_sha == expected_digest
                if not valid_existing:
                    raise ModelPackageDownloadError("existing_package_file_digest_mismatch")
                size = destination.stat().st_size
                total_done += size
                results.append({"filename": filename, "path": str(destination), "size_bytes": size,
                                "sha256": existing_sha,
                                "git_sha1": await asyncio.to_thread(_git_blob_sha1_file, destination)})
                if progress_callback:
                    progress_callback(total_done, total_expected or None, filename)
                continue
            partial = destination.with_name(destination.name + ".myagent.partial")
            if partial.is_symlink() or (partial.exists() and not partial.is_file()):
                raise ModelPackageDownloadError("unsafe_partial_file")
            offset = partial.stat().st_size if partial.exists() else 0
            if offset > self.max_file_bytes or (expected_size is not None and offset > expected_size):
                partial.unlink(missing_ok=True)
                offset = 0
            digest = hashlib.sha256()
            git_digest = hashlib.sha1(f"blob {expected_size}\0".encode("ascii"))
            if offset:
                with partial.open("rb") as existing:
                    while True:
                        chunk = existing.read(_CHUNK)
                        if not chunk: break
                        digest.update(chunk)
                        git_digest.update(chunk)
            encoded_repo = "/".join(quote(part, safe="") for part in repo_id.split("/"))
            encoded_name = "/".join(quote(part, safe="") for part in filename.split("/"))
            url = f"{_HF_ROOT}/{encoded_repo}/resolve/{revision}/{encoded_name}?download=true"
            current = url
            received = offset
            headers = {"Accept-Encoding": "identity"}
            if offset:
                headers["Range"] = f"bytes={offset}-"
            if hf_token is not None and urlsplit(current).hostname == "huggingface.co":
                headers["Authorization"] = f"Bearer {hf_token}"
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds, trust_env=False, follow_redirects=False,
                transport=self._transport,
            ) as client:
                for _ in range(6):
                    async with client.stream("GET", current, headers=headers) as response:
                        if response.status_code in _REDIRECTS:
                            location = response.headers.get("location")
                            next_url = urljoin(str(response.url), location or "")
                            if not location or not _safe_url(next_url):
                                raise ModelPackageDownloadError("download_redirect_rejected")
                            current = next_url
                            headers.pop("Authorization", None)
                            continue
                        if not _safe_url(str(response.url)):
                            raise ModelPackageDownloadError("download_url_rejected")
                        if response.status_code >= 400:
                            raise ModelPackageDownloadError(_http_error_code(response.status_code))
                        if offset and response.status_code == 200:
                            # Server ignored Range: restart safely, never append a full body.
                            offset = received = 0
                            digest = hashlib.sha256()
                            git_digest = hashlib.sha1(f"blob {expected_size}\0".encode("ascii"))
                            mode = "wb"
                        elif offset and response.status_code == 206:
                            content_range = response.headers.get("content-range", "")
                            if not content_range.startswith(f"bytes {offset}-"):
                                raise ModelPackageDownloadError("invalid_resume_content_range")
                            mode = "ab"
                        elif not offset and response.status_code == 200:
                            mode = "wb"
                        else:
                            response.raise_for_status()
                            raise ModelPackageDownloadError("unexpected_download_status")
                        declared = response.headers.get("content-length")
                        if declared is not None:
                            try: declared_size = int(declared)
                            except ValueError as exc: raise ModelPackageDownloadError("invalid_download_content_length") from exc
                            if declared_size < 0 or received + declared_size > self.max_file_bytes:
                                raise ModelPackageDownloadError("model_artifact_exceeds_size_limit")
                        with partial.open(mode) as output:
                            async for chunk in response.aiter_bytes(_CHUNK):
                                if not chunk: continue
                                received += len(chunk)
                                if received > self.max_file_bytes or (expected_size is not None and received > expected_size):
                                    raise ModelPackageDownloadError("model_artifact_exceeds_size_limit")
                                output.write(chunk)
                                digest.update(chunk)
                                git_digest.update(chunk)
                                if progress_callback:
                                    progress_callback(total_done + received, total_expected or None, filename)
                            output.flush()
                            os.fsync(output.fileno())
                        break
                else:
                    raise ModelPackageDownloadError("too_many_download_redirects")
            if received == 0 or (expected_size is not None and received != expected_size):
                raise ModelPackageDownloadError("model_artifact_size_mismatch")
            actual = digest.hexdigest()
            actual_git = git_digest.hexdigest()
            if (
                (expected_digest.startswith("git-sha1:") and actual_git != expected_digest.removeprefix("git-sha1:"))
                or (not expected_digest.startswith("git-sha1:") and actual != expected_digest)
            ):
                partial.unlink(missing_ok=True)
                raise ModelPackageDownloadError("model_artifact_digest_mismatch")
            try:
                os.link(partial, destination)
            except FileExistsError as exc:
                raise ModelPackageDownloadError("package_destination_race") from exc
            partial.unlink()
            total_done += received
            results.append({"filename": filename, "path": str(destination), "size_bytes": received,
                            "sha256": actual, "git_sha1": actual_git})
        # GGUF packages retain their existing parser gate. MLX image packages
        # are source-model snapshots consumed by MLX-Gen; every file has already
        # passed the source-pinned LFS SHA-256 or Git blob SHA-1 and size verification above.
        prepared = []
        if package_type == "gguf":
            from agent.inference.gguf_parser import GGUFMetadataParser, GGUFParseError
            gguf_files = [item for item in results if item["filename"].lower().endswith(".gguf")]
            if not gguf_files:
                raise ModelPackageDownloadError("model_package_contains_no_gguf")
            parser = GGUFMetadataParser()
            for item in gguf_files:
                artifact = folder.joinpath(*item["filename"].split("/"))
                try:
                    metadata = await asyncio.to_thread(parser.parse, artifact)
                except (GGUFParseError, OSError, ValueError) as exc:
                    raise ModelPackageDownloadError("model_package_gguf_validation_failed") from exc
                try:
                    inventory = await asyncio.to_thread(
                        GGUFCompatibilityInspector().inspect, artifact
                    )
                    compatibility_inventory = _compatibility_inventory_payload(inventory)
                except (OSError, ValueError) as exc:
                    raise ModelPackageDownloadError(
                        "model_package_gguf_compatibility_inspection_failed"
                    ) from exc
                prepared.append({
                    "filename": item["filename"], "version": metadata.version,
                    "tensor_count": metadata.tensor_count, "metadata_kv_count": metadata.metadata_kv_count,
                    "architecture": metadata.architecture, "model_name": metadata.model_name,
                    "context_length": metadata.context_length, "block_count": metadata.block_count,
                    "embedding_length": metadata.embedding_length, "file_type": metadata.file_type,
                    "tokenizer_model": metadata.tokenizer_model,
                    "compatibility_inventory": compatibility_inventory,
                })

        completion = folder / ".myagent-package-complete.json"
        if completion.is_symlink():
            raise ModelPackageDownloadError("unsafe_package_completion_marker")
        completion_status = (
            "downloaded_digest_verified_and_gguf_validated"
            if package_type == "gguf" else "downloaded_and_digest_verified"
        )
        marker_data = {
            "repo_id": repo_id, "revision": revision, "package_type": package_type,
            "files": results, "gguf_metadata": prepared,
            "model_metadata": model_metadata, "status": completion_status,
            "package_complete": True,
        }
        fd, temp_marker = tempfile.mkstemp(prefix=".complete-", dir=folder)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(marker_data, stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_marker, completion)
        finally:
            Path(temp_marker).unlink(missing_ok=True)
        return {
            "status": completion_status, "package_type": package_type, "model_id": repo_id,
            "revision": revision, "model_directory": str(folder),
            "files": results, "gguf_metadata": prepared,
            "model_metadata": model_metadata, "bytes_received": total_done,
            "total_bytes": total_expected or None, "generation_enabled": False,
            "model_loaded": False, "ready": False,
        }



_MAX_COMPATIBILITY_REPORT_BYTES = 16 * 1024 * 1024


def _compatibility_inventory_payload(
    inventory: GGUFCompatibilityInventory,
) -> dict[str, Any]:
    """Serialize a bounded, non-authoritative GGUF compatibility inventory."""
    labels = {
        code: GGML_TYPES.get(code, f"UNKNOWN_{code}")
        for code, _ in inventory.tensor_type_counts
    }

    def fingerprint(value):
        if value is None:
            return None
        return {
            "element_count": value.element_count,
            "element_type": value.element_type,
            "sha256": value.sha256,
        }

    payload = {
        "version": inventory.version,
        "file_size_bytes": inventory.file_size_bytes,
        "architecture": inventory.architecture,
        "architecture_metadata_source_revision": inventory.architecture_metadata_source_revision,
        "architecture_metadata": {
            key: (
                fingerprint(value)
                if isinstance(value, GGUFArrayFingerprint) else value
            )
            for key, value in inventory.architecture_metadata
        },
        "model_name": inventory.model_name,
        "alignment": inventory.alignment,
        "tensor_data_offset": inventory.tensor_data_offset,
        "tensor_count": inventory.tensor_count,
        "tensor_payload_layout_complete": inventory.tensor_payload_layout_complete,
        "ggml_layout_source_revision": inventory.ggml_layout_source_revision,
        "tensor_payload_unknown_type_codes": list(
            inventory.tensor_payload_unknown_type_codes
        ),
        "tensors": [
            {
                "name": tensor.name,
                "dimensions": list(tensor.dimensions),
                "type_code": tensor.type_code,
                "type_label": labels.get(tensor.type_code, f"UNKNOWN_{tensor.type_code}"),
                "offset": tensor.offset,
                "storage_size_bytes": tensor.storage_size_bytes,
            }
            for tensor in inventory.tensors
        ],
        "tensor_type_counts": [
            {
                "type_code": code,
                "type_label": labels.get(code, f"UNKNOWN_{code}"),
                "count": count,
            }
            for code, count in inventory.tensor_type_counts
        ],
        "tokenizer": {
            "model": inventory.tokenizer_model,
            "pre": inventory.tokenizer_pre,
            "tokens": fingerprint(inventory.tokenizer_tokens),
            "scores": fingerprint(inventory.tokenizer_scores),
            "token_types": fingerprint(inventory.tokenizer_token_types),
            "merges": fingerprint(inventory.tokenizer_merges),
            "added_tokens": fingerprint(inventory.tokenizer_added_tokens),
            "special_token_ids": dict(inventory.special_token_ids),
            "arrays_consistent": inventory.tokenizer_arrays_consistent,
            "special_ids_in_range": inventory.tokenizer_special_ids_in_range,
            "add_bos_token": inventory.add_bos_token,
            "add_eos_token": inventory.add_eos_token,
            "chat_template_sha256": inventory.chat_template_sha256,
            "huggingface_tokenizer_json_sha256": inventory.huggingface_tokenizer_json_sha256,
        },
    }
    encoded = json.dumps(
        payload, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    if len(encoded) > _MAX_COMPATIBILITY_REPORT_BYTES:
        raise ModelPackageDownloadError(
            "model_package_gguf_compatibility_report_too_large"
        )
    return payload


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_blob_sha1_file(path: Path) -> str:
    size = path.stat().st_size
    digest = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()

def _http_error_code(status_code: int) -> str:
    return {
        401: "hugging_face_authentication_required",
        403: "hugging_face_access_denied",
        404: "hugging_face_file_not_found",
        408: "download_timeout",
        429: "hugging_face_rate_limited",
    }.get(status_code, "hugging_face_service_unavailable" if status_code >= 500 else "hugging_face_http_error")


def _storage_error_code(exc: OSError) -> str:
    if exc.errno in {errno.ENOSPC, getattr(errno, "EDQUOT", -1)}:
        return "insufficient_disk_space"
    if exc.errno in {errno.EACCES, errno.EPERM, errno.EROFS}:
        return "storage_permission_denied"
    return "storage_io_error"
