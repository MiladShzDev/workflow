"""Read-only Hugging Face metadata review for a pinned model file.

This module contacts only the fixed Hugging Face metadata API. It never downloads
model artifacts, installs runtimes, loads models, or enables generation.
"""
from __future__ import annotations

import json
import re

import httpx

from agent.inference.model_sources import (
    ModelSourceKind,
    ModelSourceReference,
    ModelSourceValidationError,
    ModelTrustTier,
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
    validate_sha256,
)

_HF_API_ROOT = "https://huggingface.co/api/models"
_HF_WEB_ROOT = "https://huggingface.co"
_MAX_METADATA_BYTES = 2 * 1024 * 1024
_LICENSE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,127}$")


class HuggingFaceReviewError(RuntimeError):
    """Pinned Hugging Face metadata could not be safely reviewed."""


class HuggingFaceMetadataReviewService:
    """Resolve review metadata for one explicitly selected file at an immutable revision."""

    def __init__(self, *, timeout_seconds: float = 5.0):
        if not 0.1 <= timeout_seconds <= 15:
            raise ValueError("timeout_seconds must be between 0.1 and 15 seconds")
        self.timeout_seconds = timeout_seconds
        self._payload_cache: dict[tuple[str, str], dict] = {}
        # The package API reviews many files at one pinned revision. Cache the
        # bounded metadata response for this service instance to avoid fetching
        # the same full Hub listing once per file.

    async def review(
        self, repo_id: str, revision: str, filename: str, *, hf_token: str | None = None,
    ) -> dict[str, object]:
        try:
            repo_id = validate_hugging_face_repo_id(repo_id)
            revision = validate_hugging_face_revision(revision)
            if not isinstance(filename, str) or not filename.strip() or len(filename) > 512:
                raise ModelSourceValidationError("invalid package filename")
            filename = filename.strip()
            if (
                filename.startswith(("/", ".")) or "\\" in filename
                or any(part in {"", ".", ".."} for part in filename.split("/"))
                or any(ord(ch) < 32 for ch in filename)
            ):
                raise ModelSourceValidationError("invalid package filename")
        except ModelSourceValidationError as exc:
            raise HuggingFaceReviewError("Invalid Hugging Face review request") from exc

        cache_key = (repo_id, revision)
        payload = self._payload_cache.get(cache_key)
        if payload is None:
            url = f"{_HF_API_ROOT}/{repo_id}/revision/{revision}?blobs=true"
            headers = {"Accept": "application/json"}
            if hf_token is not None:
                if not isinstance(hf_token, str) or not re.fullmatch(r"hf_[A-Za-z0-9._~+/-]{10,4096}={0,2}", hf_token):
                    raise HuggingFaceReviewError("invalid_hugging_face_token")
                headers["Authorization"] = f"Bearer {hf_token}"
            try:
                async with (
                    httpx.AsyncClient(timeout=self.timeout_seconds, trust_env=False, follow_redirects=False) as client,
                    client.stream("GET", url, headers=headers) as response,
                ):
                    if response.status_code == 401:
                        raise HuggingFaceReviewError("hugging_face_authentication_required")
                    if response.status_code == 403:
                        raise HuggingFaceReviewError("hugging_face_access_denied")
                    response.raise_for_status()
                    declared_length = response.headers.get("content-length")
                    if declared_length is not None:
                        try:
                            if int(declared_length) > _MAX_METADATA_BYTES:
                                raise HuggingFaceReviewError(
                                    "Hugging Face metadata response exceeded size limit"
                                )
                        except ValueError:
                            raise HuggingFaceReviewError(
                                "Hugging Face metadata response had invalid length"
                            )
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(body) + len(chunk) > _MAX_METADATA_BYTES:
                            raise HuggingFaceReviewError(
                                "Hugging Face metadata response exceeded size limit"
                            )
                        body.extend(chunk)
                payload = json.loads(body.decode("utf-8"))
            except HuggingFaceReviewError:
                raise
            except (httpx.HTTPError, UnicodeDecodeError, ValueError) as exc:
                raise HuggingFaceReviewError("Hugging Face metadata is unavailable") from exc
            if not isinstance(payload, dict):
                raise HuggingFaceReviewError("Hugging Face metadata shape is invalid")
            self._payload_cache[cache_key] = payload
        except HuggingFaceReviewError:
            raise
        except (httpx.HTTPError, UnicodeDecodeError, ValueError) as exc:
            raise HuggingFaceReviewError("Hugging Face metadata is unavailable") from exc

        if not isinstance(payload, dict) or payload.get("sha") != revision:
            raise HuggingFaceReviewError("Hugging Face response did not confirm the pinned revision")
        siblings = payload.get("siblings")
        if not isinstance(siblings, list):
            raise HuggingFaceReviewError("Hugging Face response omitted the file listing")

        matches = [item for item in siblings if isinstance(item, dict) and item.get("rfilename") == filename]
        if len(matches) != 1:
            raise HuggingFaceReviewError("Selected file is absent or ambiguous at the pinned revision")

        expected_sha256 = None
        lfs = matches[0].get("lfs")
        if isinstance(lfs, dict):
            # Hub API representations vary: Git-LFS pointer metadata may expose
            # the content digest as "sha256", while older responses expose
            # "oid" (sometimes prefixed with "sha256:"). Never treat xet_hash
            # itself as a SHA-256 content digest.
            raw_digests = [lfs.get("sha256"), lfs.get("oid")]
            for raw_digest in raw_digests:
                if not isinstance(raw_digest, str):
                    continue
                digest = raw_digest.removeprefix("sha256:")
                if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                    continue
                try:
                    expected_sha256 = validate_sha256(digest)
                except ModelSourceValidationError:
                    continue
                break

        raw_blob_id = matches[0].get("blobId")
        git_sha1 = raw_blob_id.lower() if isinstance(raw_blob_id, str) and re.fullmatch(r"[0-9a-fA-F]{40}", raw_blob_id) else None

        card_data = payload.get("cardData")
        if not isinstance(card_data, dict):
            card_data = {}
        raw_license = card_data.get("license")
        license_id = raw_license.strip() if isinstance(raw_license, str) else None
        if license_id and not _LICENSE_RE.fullmatch(license_id):
            license_id = None

        source_url = f"{_HF_WEB_ROOT}/{repo_id}"
        provenance_url = f"{source_url}/commit/{revision}"
        reference = ModelSourceReference(
            source_kind=ModelSourceKind.HUGGING_FACE,
            trust_tier=ModelTrustTier.USER_SUPPLIED,
            model_id=repo_id,
            revision=revision,
            artifact_filename=filename,
            expected_sha256=expected_sha256,
            license_id=license_id,
            source_url=source_url,
            provenance_url=provenance_url,
            expected_git_sha1=git_sha1,
        )
        config = payload.get("config") if isinstance(payload.get("config"), dict) else {}
        raw_pipeline = payload.get("pipeline_tag")
        pipeline_tag = (
            raw_pipeline.strip().lower().replace("-", "_")
            if isinstance(raw_pipeline, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", raw_pipeline.strip())
            else None
        )
        raw_architectures = config.get("architectures")
        architectures = (
            [
                item.strip()
                for item in raw_architectures[:16]
                if isinstance(item, str)
                and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", item.strip())
            ]
            if isinstance(raw_architectures, list)
            else []
        )
        raw_model_type = config.get("model_type")
        model_type = (
            raw_model_type.strip()
            if isinstance(raw_model_type, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", raw_model_type.strip())
            else None
        )
        raw_library = payload.get("library_name")
        library_name = (
            raw_library.strip().lower()
            if isinstance(raw_library, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", raw_library.strip())
            else None
        )
        raw_tags = payload.get("tags")
        tags = [
            item[:100] for item in raw_tags[:64]
            if isinstance(item, str) and item.strip()
            and all(ord(char) >= 32 for char in item)
        ] if isinstance(raw_tags, list) else []
        return {
            "model_id": reference.model_id,
            "revision": reference.revision,
            "artifact_filename": reference.artifact_filename,
            "model_metadata": {
                "pipeline_tag": pipeline_tag,
                "architectures": architectures,
                "model_type": model_type,
                "library_name": library_name,
                "tags": tags,
                "metadata_source": "hugging_face_pinned_revision",
            },
            "source_kind": reference.source_kind.value,
            "trust_tier": reference.trust_tier.value,
            "expected_sha256": reference.expected_sha256,
            "expected_git_sha1": git_sha1,
            "license_id": reference.license_id,
            "source_url": reference.source_url,
            "provenance_url": reference.provenance_url,
            "review_metadata_complete": reference.review_metadata_complete,
            "download_started": False,
            "generation_enabled": False,
        }
