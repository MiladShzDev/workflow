"""Bounded read-only discovery for public Hugging Face and Ollama model catalogs."""
from __future__ import annotations
import asyncio
import json
import re
from html.parser import HTMLParser
from urllib.parse import quote
import httpx

_HF_API = "https://huggingface.co/api/models"
_HF_WEB = "https://huggingface.co"
_OLLAMA_SEARCH = "https://registry.ollama.com/search"
_MAX_BODY = 2 * 1024 * 1024
_REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
_SHA = re.compile(r"^[0-9a-fA-F]{40}$")
_GGUF = re.compile(r"^[^/\\]{1,255}\.gguf$", re.IGNORECASE)
_DIGEST = re.compile(r"^(?:sha256:)?([0-9a-fA-F]{64})$")


class ModelCatalogError(RuntimeError):
    """An upstream catalog is unavailable or returned malformed metadata."""


def _limit(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 20:
        raise ValueError("limit must be between 1 and 20")
    return value


def _text(value: object, limit: int = 500) -> str | None:
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    return value[:limit] or None


async def _json_get(url: str, params: dict | None = None) -> object:
    try:
        async with httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client:
            async with client.stream("GET", url, params=params, headers={"Accept": "application/json"}) as response:
                response.raise_for_status()
                declared = response.headers.get("content-length")
                if declared is not None and int(declared) > _MAX_BODY:
                    raise ModelCatalogError("catalog_response_too_large")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > _MAX_BODY:
                        raise ModelCatalogError("catalog_response_too_large")
                    body.extend(chunk)
                return json.loads(body.decode("utf-8"))
    except ModelCatalogError:
        raise
    except (httpx.HTTPError, UnicodeDecodeError, ValueError, TypeError) as exc:
        raise ModelCatalogError("catalog_unavailable_or_invalid") from exc


def _sha256(item: dict) -> str | None:
    lfs = item.get("lfs")
    if not isinstance(lfs, dict):
        return None
    for raw in (lfs.get("sha256"), lfs.get("oid")):
        if isinstance(raw, str):
            match = _DIGEST.fullmatch(raw)
            if match:
                return match.group(1).lower()
    return None


def _size(item: dict) -> int | None:
    lfs = item.get("lfs")
    for value in (item.get("size"), lfs.get("size") if isinstance(lfs, dict) else None):
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return None


class HuggingFaceModelCatalog:
    """Search and inspect public GGUF model metadata without downloading artifacts."""

    async def search(self, query: str, limit: int = 10, *, offset: int = 0) -> list[dict[str, object]]:
        limit = _limit(limit)
        if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 10000:
            raise ValueError("offset must be between 0 and 10000")
        query = _text(query, 120)
        if query is None or len(query) < 2:
            raise ValueError("query must contain at least two characters")
        payload = await _json_get(_HF_API, {
            "search": query, "filter": "gguf", "sort": "downloads", "direction": "-1", "limit": limit, "offset": offset,
        })
        if not isinstance(payload, list):
            raise ModelCatalogError("hugging_face_catalog_shape_invalid")
        results, seen = [], set()
        for item in payload:
            if not isinstance(item, dict):
                continue
            repo, revision = item.get("id"), item.get("sha")
            if not isinstance(repo, str) or not _REPO.fullmatch(repo):
                continue
            # Search responses can omit expanded revision metadata. Keep the
            # discoverable model visible; detail/download still pin and verify
            # a concrete revision before any artifact transfer.
            pinned_revision = revision.lower() if isinstance(revision, str) and _SHA.fullmatch(revision) else None
            if repo in seen:
                continue
            seen.add(repo)
            card = item.get("cardData") if isinstance(item.get("cardData"), dict) else {}
            tags = item.get("tags") if isinstance(item.get("tags"), list) else []
            downloads, likes = item.get("downloads"), item.get("likes")
            results.append({
                "model_id": repo, "revision": pinned_revision,
                "downloads": downloads if isinstance(downloads, int) and not isinstance(downloads, bool) and downloads >= 0 else None,
                "likes": likes if isinstance(likes, int) and not isinstance(likes, bool) and likes >= 0 else None,
                "pipeline_tag": _text(item.get("pipeline_tag"), 100),
                "license_id": _text(card.get("license"), 128),
                "tags": [t[:100] for t in tags if isinstance(t, str)][:40],
                "last_modified": _text(item.get("lastModified"), 64),
                "source_url": f"{_HF_WEB}/{repo}",
                "provenance_url": f"{_HF_WEB}/{repo}/commit/{pinned_revision}" if pinned_revision else None,
                "trust_tier": "user_supplied", "download_started": False, "generation_enabled": False,
            })
        return results

    async def detail(self, repo_id: str) -> dict[str, object]:
        if not isinstance(repo_id, str) or not _REPO.fullmatch(repo_id.strip()):
            raise ValueError("invalid_repository_id")
        repo_id = repo_id.strip()
        payload = await _json_get(f"{_HF_API}/{quote(repo_id, safe='/')}?blobs=true")
        if not isinstance(payload, dict):
            raise ModelCatalogError("hugging_face_detail_shape_invalid")
        revision, siblings = payload.get("sha"), payload.get("siblings")
        if not isinstance(revision, str) or not _SHA.fullmatch(revision) or not isinstance(siblings, list):
            raise ModelCatalogError("hugging_face_detail_missing_revision_or_files")
        card = payload.get("cardData") if isinstance(payload.get("cardData"), dict) else {}
        files = []
        for item in siblings:
            if not isinstance(item, dict):
                continue
            name = item.get("rfilename")
            if not isinstance(name, str) or not _GGUF.fullmatch(name):
                continue
            size, digest = _size(item), _sha256(item)
            files.append({"filename": name, "size_bytes": size, "sha256": digest, "downloadable": size is not None and digest is not None})
        files.sort(key=lambda f: (f["size_bytes"] is None, f["size_bytes"] or 0, f["filename"].lower()))
        tags = payload.get("tags") if isinstance(payload.get("tags"), list) else []
        return {
            "model_id": repo_id, "revision": revision.lower(),
            "license_id": _text(card.get("license"), 128),
            "pipeline_tag": _text(payload.get("pipeline_tag"), 100),
            "description": _text(card.get("description") or card.get("summary"), 2000),
            "downloads": payload.get("downloads") if isinstance(payload.get("downloads"), int) else None,
            "likes": payload.get("likes") if isinstance(payload.get("likes"), int) else None,
            "tags": [t[:100] for t in tags if isinstance(t, str)][:60],
            "source_url": f"{_HF_WEB}/{repo_id}",
            "provenance_url": f"{_HF_WEB}/{repo_id}/commit/{revision.lower()}",
            "gguf_files": files[:100], "trust_tier": "user_supplied",
            "download_started": False, "generation_enabled": False,
        }

    async def recommendations(
        self, query: str, *, total_ram_bytes: int, available_ram_bytes: int,
        available_storage_bytes: int | None = None, limit: int = 8,
    ) -> list[dict[str, object]]:
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (total_ram_bytes, available_ram_bytes)) or total_ram_bytes <= 0 or available_ram_bytes > total_ram_bytes:
            raise ValueError("invalid_system_memory")
        if available_storage_bytes is not None and (
            isinstance(available_storage_bytes, bool)
            or not isinstance(available_storage_bytes, int)
            or available_storage_bytes < 0
        ):
            raise ValueError("invalid_available_storage")
        candidates = await self.search(query, min(_limit(limit), 8))
        usable = min(available_ram_bytes, int(total_ram_bytes * 0.75))
        reserve = min(2 * 1024**3, max(512 * 1024**2, total_ram_bytes // 8))
        semaphore = asyncio.Semaphore(3)

        async def load_detail(candidate: dict[str, object]) -> dict[str, object] | None:
            try:
                async with semaphore:
                    return await self.detail(str(candidate["model_id"]))
            except (ModelCatalogError, ValueError):
                return None

        details = await asyncio.gather(*(load_detail(candidate) for candidate in candidates))
        results = []
        for candidate, detail in zip(candidates, details):
            if detail is None:
                continue
            files = []
            for artifact in detail["gguf_files"]:
                if not isinstance(artifact, dict) or not isinstance(artifact.get("size_bytes"), int) or artifact.get("downloadable") is not True:
                    continue
                size = artifact["size_bytes"]
                required = int(size * 1.25) + reserve
                storage_reserve = min(2 * 1024**3, max(512 * 1024**2, size // 20))
                required_storage = size + storage_reserve
                fits_storage = available_storage_bytes is None or required_storage <= available_storage_bytes
                files.append({
                    **artifact,
                    "estimated_required_ram_bytes": required,
                    "fits_available_ram": required <= usable,
                    "estimated_required_storage_bytes": required_storage,
                    "fits_available_storage": fits_storage,
                })
            files.sort(key=lambda f: (
                not (f["fits_available_ram"] and f["fits_available_storage"]),
                not f["fits_available_ram"], f["size_bytes"],
            ))
            best = files[0] if files else None
            downloads = candidate.get("downloads")
            fits_device = bool(best and best["fits_available_ram"] and best["fits_available_storage"])
            results.append({
                **candidate, "recommended_artifact": best, "resource_estimate_advisory": True,
                "available_usable_ram_bytes": usable,
                "available_storage_bytes": available_storage_bytes,
                "recommended": fits_device,
                "recommendation_reason": (
                    "Estimated RAM and storage requirements fit this device."
                    if fits_device else
                    "No size-verified GGUF file fits the current RAM and storage budget."
                ),
                "popularity_rank_signal": downloads if isinstance(downloads, int) else 0,
            })
        results.sort(key=lambda item: (not item["recommended"], -(item["popularity_rank_signal"] or 0)))
        return results


class _OllamaModelLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.models: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        href = dict(attrs).get("href")
        if isinstance(href, str):
            match = re.fullmatch(
                r"(?:https://ollama\.com)?/library/([A-Za-z0-9][A-Za-z0-9._-]{0,127})/?",
                href,
            )
            if match:
                name = match.group(1)
                self.models.setdefault(name, f"https://ollama.com/library/{name}")

    def handle_data(self, data: str) -> None:
        # Search results may also be embedded in serialized page data.
        for match in re.finditer(
            r"(?:https://ollama\.com)?/library/([A-Za-z0-9][A-Za-z0-9._-]{0,127})(?![A-Za-z0-9._-])",
            data,
        ):
            name = match.group(1)
            self.models.setdefault(name, f"https://ollama.com/library/{name}")


class OllamaPublicCatalog:
    """Read-only search of Ollama's public library page; never contacts local Ollama."""

    async def search(self, query: str, limit: int = 10, *, offset: int = 0) -> list[dict[str, object]]:
        limit, query = _limit(limit), _text(query, 100)
        if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 10000:
            raise ValueError("offset must be between 0 and 10000")
        if query is None or len(query) < 2:
            raise ValueError("query must contain at least two characters")
        try:
            async with httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client:
                async with client.stream("GET", _OLLAMA_SEARCH, params={"q": query}, headers={"Accept": "text/html"}) as response:
                    response.raise_for_status()
                    declared = response.headers.get("content-length")
                    if declared is not None and int(declared) > _MAX_BODY:
                        raise ModelCatalogError("ollama_catalog_response_too_large")
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(body) + len(chunk) > _MAX_BODY:
                            raise ModelCatalogError("ollama_catalog_response_too_large")
                        body.extend(chunk)
            parser = _OllamaModelLinks()
            parser.feed(body.decode("utf-8", errors="strict"))
            parser.close()
        except ModelCatalogError:
            raise
        except (httpx.HTTPError, UnicodeDecodeError, ValueError) as exc:
            raise ModelCatalogError("ollama_catalog_unavailable_or_invalid") from exc
        return [{"model_id": name, "source_kind": "ollama_catalog", "source_url": url,
                 "trust_tier": "user_supplied", "download_started": False,
                 "generation_enabled": False, "details_available": True}
                for name, url in list(parser.models.items())[offset:offset + limit]]
