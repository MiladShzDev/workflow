"""Resolve verified external dependencies from manifests and curated architecture rules."""
from __future__ import annotations

import json
import re
from urllib.parse import quote, urljoin, urlsplit

import httpx

from agent.inference.model_sources import (
    validate_hugging_face_repo_id,
    validate_hugging_face_revision,
)

_REPOSITORY_RULES = {
    "off-grid-ai/Wan2.2-TI2V-5B-GGUF": ("vae", "text_encoder"),
}
_ARCHITECTURE_RULES = {
    "wan2.2_ti2v": ("vae", "text_encoder"),
    "wan2.2-ti2v": ("vae", "text_encoder"),
}


def architecture_rule_names(repo_id: str, architecture: str | None) -> tuple[str, ...]:
    if repo_id in _REPOSITORY_RULES:
        return _REPOSITORY_RULES[repo_id]
    normalized = (architecture or "").strip().casefold().replace(" ", "_")
    if normalized in _ARCHITECTURE_RULES:
        return _ARCHITECTURE_RULES[normalized]
    if "wan2.2" in repo_id.casefold() and "ti2v" in repo_id.casefold():
        return ("vae", "text_encoder")
    return ()

_SHA1 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_HF_API = "https://huggingface.co/api/models"
_HF_RAW = "https://huggingface.co"


class ModelDependencyResolutionError(RuntimeError):
    """A safe, stable reason for why verified dependency resolution failed."""

    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


def _http_failure_code(status_code: int, operation: str) -> str:
    if status_code in {401, 403}:
        return f"{operation}_access_denied"
    if status_code == 404:
        return f"{operation}_not_found"
    if status_code == 429:
        return f"{operation}_rate_limited"
    if 300 <= status_code < 400:
        return f"{operation}_unexpected_redirect"
    if status_code >= 500:
        return f"{operation}_upstream_error"
    return f"{operation}_http_error"


async def _metadata(repo_id: str, revision: str | None = None):
    repo_id = validate_hugging_face_repo_id(repo_id)
    suffix = f"/revision/{revision}" if revision else "/revision/main"
    url = f"{_HF_API}/{repo_id}{suffix}?blobs=true"
    try:
        async with (
            httpx.AsyncClient(timeout=20, trust_env=False, follow_redirects=False) as client,
            client.stream("GET", url, headers={"Accept": "application/json"}) as response,
        ):
            if response.status_code != 200:
                raise ModelDependencyResolutionError(_http_failure_code(response.status_code, "metadata"))
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body) > 2 * 1024 * 1024:
                    raise ModelDependencyResolutionError("metadata_too_large")
        payload = json.loads(body)
    except ModelDependencyResolutionError:
        raise
    except httpx.TimeoutException as exc:
        raise ModelDependencyResolutionError("metadata_timeout") from exc
    except httpx.NetworkError as exc:
        raise ModelDependencyResolutionError("metadata_network_error") from exc
    except httpx.HTTPError as exc:
        raise ModelDependencyResolutionError("metadata_request_failed") from exc
    except ValueError as exc:
        raise ModelDependencyResolutionError("metadata_invalid_json") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("sha"), str) or not _SHA1.fullmatch(payload["sha"]):
        raise ModelDependencyResolutionError("metadata_invalid")
    if revision is not None and payload["sha"] != revision:
        raise ModelDependencyResolutionError("revision_mismatch")
    if not isinstance(payload.get("siblings"), list):
        raise ModelDependencyResolutionError("file_listing_missing")
    return payload


def _digest_entry(payload, path):
    matches = [item for item in payload["siblings"] if isinstance(item, dict) and item.get("rfilename") == path]
    if len(matches) != 1:
        raise ModelDependencyResolutionError("dependency_file_missing_or_ambiguous")
    entry = matches[0]
    lfs = entry.get("lfs") if isinstance(entry.get("lfs"), dict) else {}
    digest = str(lfs.get("sha256") or lfs.get("oid") or "").removeprefix("sha256:").lower()
    size = entry.get("size") or lfs.get("size")
    if not _SHA256.fullmatch(digest) or type(size) is not int or size <= 0:
        raise ModelDependencyResolutionError("dependency_digest_or_size_missing")
    return digest, size


async def _manifest_dependencies(repo_id: str, revision: str, payload=None):
    if payload is None:
        payload = await _metadata(repo_id, revision)
    names = ("myagent_dependencies.json", ".myagent-dependencies.json")
    manifest = next((name for name in names if any(
        isinstance(item, dict) and item.get("rfilename") == name for item in payload["siblings"]
    )), None)
    if manifest is None:
        return []
    encoded = "/".join(quote(part, safe="") for part in repo_id.split("/"))
    url = f"{_HF_RAW}/{encoded}/resolve/{revision}/{manifest}"
    try:
        async with httpx.AsyncClient(timeout=15, trust_env=False, follow_redirects=False) as client:
            for _ in range(6):
                async with client.stream("GET", url) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            raise ModelDependencyResolutionError("manifest_redirect_invalid")
                        next_url = urljoin(url, location)
                        parsed = urlsplit(next_url)
                        if parsed.scheme != "https" or parsed.hostname not in {
                            "huggingface.co", "cdn-lfs.huggingface.co",
                            "cas-bridge.xethub.hf.co", "cdn-lfs-us-1.huggingface.co",
                        }:
                            raise ModelDependencyResolutionError("manifest_redirect_rejected")
                        url = next_url
                        continue
                    if response.status_code != 200:
                        raise ModelDependencyResolutionError(_http_failure_code(response.status_code, "manifest"))
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > 256 * 1024:
                            raise ModelDependencyResolutionError("manifest_too_large")
                    data = json.loads(body)
                    break
            else:
                raise ModelDependencyResolutionError("manifest_too_many_redirects")
    except ModelDependencyResolutionError:
        raise
    except httpx.TimeoutException as exc:
        raise ModelDependencyResolutionError("manifest_timeout") from exc
    except httpx.NetworkError as exc:
        raise ModelDependencyResolutionError("manifest_network_error") from exc
    except httpx.HTTPError as exc:
        raise ModelDependencyResolutionError("manifest_request_failed") from exc
    except ValueError as exc:
        raise ModelDependencyResolutionError("manifest_invalid_json") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("dependencies"), list) or len(data["dependencies"]) > 64:
        raise ModelDependencyResolutionError("manifest_invalid")
    result = []
    for item in data["dependencies"]:
        if not isinstance(item, dict) or set(item) - {"repo_id", "path", "role"}:
            raise ModelDependencyResolutionError("manifest_entry_invalid")
        dep_repo = validate_hugging_face_repo_id(item.get("repo_id"))
        path = item.get("path")
        role = item.get("role", "dependency")
        if not isinstance(path, str) or not path or len(path) > 512 or path.startswith("/") or "\\" in path or any(part in {"", ".", ".."} for part in path.split("/")):
            raise ModelDependencyResolutionError("manifest_entry_invalid")
        if not isinstance(role, str) or not role.strip() or len(role) > 80:
            raise ModelDependencyResolutionError("manifest_entry_invalid")
        dep_payload = await _metadata(dep_repo)
        digest, size = _digest_entry(dep_payload, path)
        result.append({
            "repo_id": dep_repo, "revision": dep_payload["sha"],
            "filename": path.rsplit("/", 1)[-1], "source_path": path,
            "role": role, "sha256": digest, "size_bytes": size,
        })
    return result


async def resolve_dependency_sources(repo_id: str, revision: str, architecture: str | None):
    repo_id = validate_hugging_face_repo_id(repo_id)
    revision = validate_hugging_face_revision(revision)
    model_payload = await _metadata(repo_id, revision)
    resolved = await _manifest_dependencies(repo_id, revision, payload=model_payload)
    names = architecture_rule_names(repo_id, architecture)
    if names:
        from agent.inference.video_component_sources import resolve_component_sources
        sources = await resolve_component_sources(
            list(names),
            model_repo_id=repo_id,
            model_revision=revision,
            model_payload=model_payload,
        )
        for source in sources:
            resolved.append({
                "repo_id": source["repo_id"], "revision": source["revision"],
                "filename": source["filename"], "source_path": source["source_path"],
                "role": source["name"], "sha256": source["sha256"],
                "size_bytes": source["size_bytes"],
            })
    unique = {}
    for item in resolved:
        key = (item["repo_id"], item["revision"], item["source_path"])
        if key in unique and unique[key]["sha256"] != item["sha256"]:
            raise ModelDependencyResolutionError("dependency_identity_conflict")
        unique[key] = item
    return list(unique.values())
