"""Bounded read-only discovery for public Hugging Face and Ollama model catalogs."""
from __future__ import annotations

import asyncio
import json
import math
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, urljoin, urlsplit

import httpx

_HF_API = "https://huggingface.co/api/models"
_HF_WEB = "https://huggingface.co"
_OLLAMA_SEARCH = "https://ollama.com/search"
_MAX_BODY = 2 * 1024 * 1024
_REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")
_SHA = re.compile(r"^[0-9a-fA-F]{40}$")
_GGUF = re.compile(r"^[^/\\]{1,255}\.gguf$", re.IGNORECASE)
_WHISPER_CPP_REPO = "ggerganov/whisper.cpp"
_WHISPER_CPP_ARTIFACT = re.compile(r"^ggml-[a-z0-9][a-z0-9._-]{0,80}\.bin$")
_DIGEST = re.compile(r"^(?:sha256:)?([0-9a-fA-F]{64})$")
_GIT_SHA1 = re.compile(r"^[0-9a-fA-F]{40}$")
_IMAGE_MODEL_EXTENSIONS = {".safetensors", ".json", ".txt", ".model", ".tiktoken", ".merges", ".vocab", ".yaml", ".yml", ".npz"}
_TRUSTED_HF_PUBLISHERS = {
    "meta-llama", "google", "microsoft", "mistralai", "qwen", "deepseek-ai",
    "nvidia", "ibm", "cohereforai", "stabilityai", "black-forest-labs",
    "tiiuae", "01-ai", "databricks", "baai", "openai", "apple", "amazon",
    "amazon-nova", "allenai", "huggingfacetb", "zai-org", "tencent",
    "bytedance", "upstage", "snowflake", "ai21labs", "arcee-ai", "nomic-ai",
    "jinaai", "sentence-transformers", "salesforce",
}
_TRUSTED_OLLAMA_MODELS = {"llama2", "llama3", "llama3.1", "llama3.2", "llama3.3", "llama4", "gemma", "gemma2", "gemma3", "qwen", "qwen2", "qwen2.5", "qwen3", "deepseek-r1", "deepseek-v3", "phi", "phi3", "phi4", "mistral", "mixtral", "command-r", "granite", "nemotron", "starcoder", "starcoder2", "llava", "bge-m3", "nomic-embed-text", "codestral", "devstral", "minimax", "glm4", "glm-4", "kimi"}

_DIFFUSION_LABELS = {
    "text-to-video", "image-to-video", "text-image-to-video", "video-generation",
    "text-to-image", "image-generation",
}
_COMPANION_WEIGHT = re.compile(
    r"(?:vae|t5|clip|text[-_]?encoder).*\.safetensors$|^ae\.safetensors$", re.IGNORECASE
)


def _infer_task_label(pipeline_tag, tags, model_id, description=None):
    """Display the source-declared task; never guess from names or tags."""
    if not isinstance(pipeline_tag, str):
        return "Task unspecified"
    normalized = pipeline_tag.strip().replace("_", "-")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", normalized):
        return "Task unspecified"
    return " ".join(part.capitalize() for part in normalized.split("-") if part)


def _is_gated(value: object) -> bool:
    """Normalize the Hub's gated flag without treating unknown values as gated."""
    return value is True or (
        isinstance(value, str) and value.strip().lower() in {"auto", "manual"}
    )


def _publisher_trust(model_id, trusted_publishers):
    publisher = model_id.split("/", 1)[0].casefold()
    return ("verified_publisher", model_id.split("/", 1)[0]) if publisher in trusted_publishers else ("community", None)


def _parse_compact_count(value):
    normalized = value.strip().replace(",", "").replace(" ", "").upper()
    suffix = normalized[-1:] if normalized and normalized[-1] in "KMB" else ""
    number = normalized[:-1] if suffix else normalized
    try:
        amount = float(number)
    except ValueError:
        return None
    if not math.isfinite(amount) or amount < 0:
        return None
    return int(amount * {"": 1, "K": 1000, "M": 1000000, "B": 1000000000}[suffix])


def _published_count(page_text, label):
    words = page_text.split()
    for index, word in enumerate(words):
        if word.casefold().rstrip(":") == label and index:
            candidate = words[index - 1].strip("()[]{}")
            parsed = _parse_compact_count(candidate)
            if parsed is not None:
                return parsed
    return None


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

def _https_image_url(value: object) -> str | None:
    """Accept only absolute HTTPS image URLs supplied by the upstream model card."""
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        return None
    candidate = value.strip()
    parsed = urlsplit(candidate)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return None
    return candidate

class _ModelCardImage(HTMLParser):
    """Find the first usable image declared in a model card's HTML or Markdown."""

    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.image_url: str | None = None

    def _accept(self, value: str | None) -> None:
        if self.image_url is not None or not isinstance(value, str):
            return
        candidate = urljoin(self.base_url, value.strip())
        self.image_url = _https_image_url(candidate)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag.lower() == "img":
            self._accept(values.get("src"))
        elif tag.lower() == "meta" and (values.get("property") or "").lower() in {
            "og:image", "twitter:image",
        }:
            self._accept(values.get("content"))


def _model_card_description(markdown: str) -> str | None:
    """Extract the first substantive prose paragraph from a public model README."""
    content = markdown.lstrip("\ufeff")
    if content.startswith("---"):
        frontmatter = re.match(r"(?s)^---\s*\n.*?\n---\s*\n", content)
        if frontmatter:
            content = content[frontmatter.end():]
    for block in re.split(r"\n\s*\n", content):
        value = block.strip()
        if not value or value.startswith(("#", "|", "<!--", "![", "<", "```")):
            continue
        value = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", value)
        value = re.sub(r"<[^>]+>", " ", value)
        value = re.sub(r"[*_>#]", "", value)
        value = _text(value, 2000)
        if value and len(value) >= 24:
            return value
    return None


async def _hugging_face_gguf_size_summary(
    repo: str, revision: str,
) -> tuple[int | None, int]:
    """Use the Hub tree API for exact per-file GGUF sizes at the pinned revision."""
    url = f"{_HF_API}/{quote(repo, safe='/')}/tree/{quote(revision)}"
    try:
        payload = await _json_get(url, {"recursive": "true"})
    except ModelCatalogError:
        return None, 0
    if not isinstance(payload, list):
        return None, 0
    sizes = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        path = entry.get("path")
        if not isinstance(path, str) or not path.lower().endswith(".gguf"):
            continue
        size = _size(entry)
        if size is not None:
            sizes.append(size)
    return (sum(sizes), len(sizes)) if sizes else (None, 0)


async def _hugging_face_model_card_description(repo: str, revision: str) -> str | None:
    """Read prose from the README pinned to the catalog result's immutable revision."""
    raw_url = (
        f"{_HF_WEB}/{quote(repo, safe='/')}/raw/{quote(revision)}/README.md"
    )
    try:
        async with (
            httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client,
            client.stream("GET", raw_url, headers={"Accept": "text/plain"}) as response,
        ):
            if response.status_code == 404:
                return None
            response.raise_for_status()
            declared = response.headers.get("content-length")
            if declared is not None and int(declared) > _MAX_BODY:
                return None
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > _MAX_BODY:
                    return None
                body.extend(chunk)
        return _model_card_description(body.decode("utf-8", errors="strict"))
    except (httpx.HTTPError, UnicodeDecodeError, ValueError):
        return None


async def _hugging_face_model_card_image(repo: str) -> str | None:
    """Read the public README only; image URLs are never fetched by the backend."""
    raw_url = f"{_HF_WEB}/{quote(repo, safe='/')}/raw/main/README.md"
    try:
        async with (
            httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client,
            client.stream("GET", raw_url, headers={"Accept": "text/plain"}) as response,
        ):
            if response.status_code == 404:
                return None
            response.raise_for_status()
            declared = response.headers.get("content-length")
            if declared is not None and int(declared) > _MAX_BODY:
                return None
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > _MAX_BODY:
                    return None
                body.extend(chunk)
        markdown = body.decode("utf-8", errors="strict")
        parser = _ModelCardImage(raw_url)
        parser.feed(markdown)
        parser.close()
        if parser.image_url:
            return parser.image_url
        # Markdown image syntax is not HTML, so inspect it separately.
        for match in re.finditer(r"!\[[^\]]*\]\((?:<([^>]+)>|([^\s)]+))", markdown):
            candidate = match.group(1) or match.group(2)
            image_url = _https_image_url(urljoin(raw_url, candidate))
            if image_url:
                return image_url
    except (httpx.HTTPError, UnicodeDecodeError, ValueError):
        return None
    return None


async def _json_get_response(
    url: str, params: dict | None = None, headers: dict[str, str] | None = None,
) -> tuple[object, dict[str, str]]:
    request_headers = {"Accept": "application/json"}
    if headers:
        request_headers.update(headers)
    try:
        async with (
            httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client,
            client.stream("GET", url, params=params, headers=request_headers) as response,
        ):
            if response.status_code == 401:
                raise ModelCatalogError("hugging_face_authentication_required")
            if response.status_code == 403:
                raise ModelCatalogError("hugging_face_access_denied")
            response.raise_for_status()
            headers = dict(response.headers)
            declared = response.headers.get("content-length")
            if declared is not None and int(declared) > _MAX_BODY:
                raise ModelCatalogError("catalog_response_too_large")
            body = bytearray()
            async for chunk in response.aiter_bytes():
                if len(body) + len(chunk) > _MAX_BODY:
                    raise ModelCatalogError("catalog_response_too_large")
                body.extend(chunk)
            return json.loads(body.decode("utf-8")), headers
    except ModelCatalogError:
        raise
    except (httpx.HTTPError, UnicodeDecodeError, ValueError, TypeError) as exc:
        raise ModelCatalogError("catalog_unavailable_or_invalid") from exc


async def _json_get(
    url: str, params: dict | None = None, headers: dict[str, str] | None = None,
) -> object:
    payload, _ = await _json_get_response(url, params, headers)
    return payload


def _hugging_face_next_cursor(headers: dict[str, str]) -> str | None:
    link = headers.get("link")
    if not isinstance(link, str):
        return None
    for entry in link.split(","):
        lower_entry = entry.lower()
        if 'rel="next"' not in lower_entry and "rel=next" not in lower_entry and "rel='next'" not in lower_entry:
            continue
        match = re.search(r"<([^>]+)>", entry)
        if not match:
            raise ModelCatalogError("hugging_face_catalog_pagination_invalid")
        next_url = urlsplit(match.group(1))
        if next_url.scheme != "https" or next_url.hostname != "huggingface.co" or next_url.path != "/api/models":
            raise ModelCatalogError("hugging_face_catalog_pagination_invalid")
        cursor_values = parse_qs(next_url.query).get("cursor", [])
        if not cursor_values:
            raise ModelCatalogError("hugging_face_catalog_cursor_missing")
        cursor = cursor_values[0]
        if not cursor or len(cursor) > 2048 or any(ord(char) < 32 for char in cursor):
            raise ModelCatalogError("hugging_face_catalog_cursor_invalid")
        return cursor
    return None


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


def _git_sha1(item: dict) -> str | None:
    raw = item.get("blobId")
    return raw.lower() if isinstance(raw, str) and _GIT_SHA1.fullmatch(raw) else None


def _size(item: dict) -> int | None:
    lfs = item.get("lfs")
    for value in (item.get("size"), lfs.get("size") if isinstance(lfs, dict) else None):
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return None


def _human_size_bytes(value: str) -> int | None:
    match = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(bytes?|kb|mb|gb|tb)", value)
    if not match:
        return None
    amount = float(match.group(1).replace(",", "."))
    unit = match.group(2).lower()
    power = 1 if unit.startswith("byte") else {"kb": 1, "mb": 2, "gb": 3, "tb": 4}[unit]
    multiplier = 1 if unit.startswith("byte") else 1024 ** power
    return int(amount * multiplier) if amount > 0 else None


class HuggingFaceModelCatalog:
    """Search and inspect public GGUF model metadata without downloading artifacts."""

    async def search(self, query: str, limit: int = 10, *, offset: int = 0) -> list[dict[str, object]]:
        # Retain offset support for internal callers. Discovery UI uses the
        # cursor-based search_page() method to avoid repeating earlier pages.
        if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 10000:
            raise ValueError("offset must be between 0 and 10000")
        results = []
        cursor = None
        remaining = offset + _limit(limit)
        while remaining > 0:
            page, cursor = await self.search_page(query, min(20, remaining), cursor=cursor)
            if not page:
                break
            results.extend(page)
            remaining -= len(page)
            if cursor is None:
                break
        return results[offset:offset + limit]

    async def search_page(
        self, query: str, limit: int = 10, *, cursor: str | None = None,
        task: str = "gguf",
    ) -> tuple[list[dict[str, object]], str | None]:
        limit = _limit(limit)
        if task not in {"gguf", "image_generation", "all"}:
            raise ValueError("unsupported_model_catalog_task")
        query = _text(query, 120)
        if query is None or len(query) < 2:
            raise ValueError("query must contain at least two characters")
        if cursor is not None and (
            not isinstance(cursor, str) or not cursor or len(cursor) > 2048
            or any(ord(char) < 32 for char in cursor)
        ):
            raise ValueError("invalid_cursor")
        params = {
            "search": query, "sort": "downloads", "direction": "-1", "limit": limit,
            "expand": ["sha", "cardData", "downloads", "likes", "pipeline_tag", "tags", "lastModified"],
        }
        if task == "gguf":
            params["filter"] = "gguf"
        elif task == "image_generation":
            params["pipeline_tag"] = "text-to-image"
        if cursor is not None:
            params["cursor"] = cursor
        payload, headers = await _json_get_response(_HF_API, params)
        if not isinstance(payload, list):
            raise ModelCatalogError("hugging_face_catalog_shape_invalid")
        results, seen = [], set()
        for item in payload:
            if not isinstance(item, dict):
                continue
            repo, revision = item.get("id"), item.get("sha")
            if not isinstance(repo, str) or not _REPO.fullmatch(repo):
                continue
            pinned_revision = revision.lower() if isinstance(revision, str) and _SHA.fullmatch(revision) else None
            if repo in seen:
                continue
            seen.add(repo)
            card = item.get("cardData") if isinstance(item.get("cardData"), dict) else {}
            tags = item.get("tags") if isinstance(item.get("tags"), list) else []
            downloads, likes = item.get("downloads"), item.get("likes")
            results.append({
                "model_id": repo, "revision": pinned_revision,
                "description": _text(item.get("description") or card.get("description") or card.get("summary"), 2000),
                "size_bytes": None,
                "downloads": downloads if isinstance(downloads, int) and not isinstance(downloads, bool) and downloads >= 0 else None,
                "likes": likes if isinstance(likes, int) and not isinstance(likes, bool) and likes >= 0 else None,
                "pipeline_tag": _text(item.get("pipeline_tag"), 100),
                "task_label": _infer_task_label(item.get("pipeline_tag"), tags, repo, item.get("description") or card.get("description")),
                "license_id": _text(card.get("license"), 128),
                "gated": _is_gated(item.get("gated")),
                "thumbnail_url": _https_image_url(card.get("thumbnail")),
                "tags": [t[:100] for t in tags if isinstance(t, str)][:40],
                "last_modified": _text(item.get("lastModified"), 64),
                "source_url": f"{_HF_WEB}/{repo}",
                "provenance_url": f"{_HF_WEB}/{repo}/commit/{pinned_revision}" if pinned_revision else None,
                "trust_tier": _publisher_trust(repo, _TRUSTED_HF_PUBLISHERS)[0],
                "publisher_label": _publisher_trust(repo, _TRUSTED_HF_PUBLISHERS)[1],
                "package_type": "model_package" if task in {"image_generation", "all"} else "gguf",
                "download_started": False, "generation_enabled": False,
            })
        # Prefer explicit thumbnail metadata, then the first image embedded in
        # each public model README. Keep enrichment bounded and failure-isolated.
        missing_images = [item for item in results if not item["thumbnail_url"]]
        semaphore = asyncio.Semaphore(4)

        async def enrich_thumbnail(item: dict[str, object]) -> None:
            async with semaphore:
                item["thumbnail_url"] = await _hugging_face_model_card_image(
                    str(item["model_id"])
                )

        await asyncio.gather(*(enrich_thumbnail(item) for item in missing_images))

        # Search summaries do not include GGUF artifact sizes. Enrich each card
        # from its pinned model revision, with bounded concurrency and isolation.
        semaphore = asyncio.Semaphore(4)

        async def enrich_download_metadata(item: dict[str, object]) -> None:
            async with semaphore:
                detail: dict[str, object] | None = None
                try:
                    revision = item.get("revision")
                    if not isinstance(revision, str) or not _SHA.fullmatch(revision):
                        detail = await self.detail(str(item["model_id"]))
                        resolved_revision = detail.get("revision")
                        if isinstance(resolved_revision, str) and _SHA.fullmatch(resolved_revision):
                            revision = resolved_revision
                            item["revision"] = resolved_revision
                            item["provenance_url"] = (
                                f"{_HF_WEB}/{item['model_id']}/commit/{resolved_revision}"
                            )
                    if not item.get("description") and isinstance(revision, str) and _SHA.fullmatch(revision):
                        item["description"] = await _hugging_face_model_card_description(
                            str(item["model_id"]), revision,
                        )
                    if not item.get("description") and detail is not None:
                        item["description"] = detail.get("description")
                    if task in {"image_generation", "all"}:
                        if detail is None:
                            detail = await self.detail(
                                str(item["model_id"]),
                                revision=revision if isinstance(revision, str) and _SHA.fullmatch(revision) else None,
                            )
                        package_files = detail.get(
                            "image_files" if task == "image_generation" else "model_files"
                        )
                        sizes = [
                            file.get("size_bytes") for file in package_files
                            if isinstance(file, dict)
                            and isinstance(file.get("size_bytes"), int)
                            and not isinstance(file.get("size_bytes"), bool)
                            and file["size_bytes"] > 0
                        ] if isinstance(package_files, list) else []
                        item["size_bytes"] = sum(sizes) if sizes else None
                        item["image_file_count" if task == "image_generation" else "model_file_count"] = len(sizes)
                        item["size_label"] = "Model package size"
                    else:
                        tree_size, file_count = (None, 0)
                        if isinstance(revision, str) and _SHA.fullmatch(revision):
                            tree_size, file_count = await _hugging_face_gguf_size_summary(
                                str(item["model_id"]), revision,
                            )
                        item["size_bytes"] = tree_size
                        item["gguf_file_count"] = file_count
                        if item.get("size_bytes") is None:
                            if detail is None:
                                detail = await self.detail(
                                    str(item["model_id"]),
                                    revision=revision if isinstance(revision, str) and _SHA.fullmatch(revision) else None,
                                )
                            package_files = detail.get("gguf_files")
                            sizes = [
                                file.get("size_bytes") for file in package_files
                                if isinstance(file, dict)
                                and isinstance(file.get("size_bytes"), int)
                                and not isinstance(file.get("size_bytes"), bool)
                                and file["size_bytes"] > 0
                            ] if isinstance(package_files, list) else []
                            item["size_bytes"] = sum(sizes) if sizes else None
                            if not item["gguf_file_count"]:
                                item["gguf_file_count"] = len(sizes)
                        item["size_label"] = "Total size"
                except (ModelCatalogError, ValueError, TypeError):
                    # Keep any description already retrieved; a failed size lookup
                    # must not discard the model card from the discovery response.
                    item["size_label"] = "Total size"
                    return

        await asyncio.gather(*(enrich_download_metadata(item) for item in results))
        return results, _hugging_face_next_cursor(headers)

    async def detail(
        self, repo_id: str, revision: str | None = None, *, hf_token: str | None = None,
    ) -> dict[str, object]:
        """Pinned file lists; an optional token unlocks private/gated repository metadata."""
        if hf_token is not None and (
            not isinstance(hf_token, str)
            or not re.fullmatch(r"hf_[A-Za-z0-9._~+/-]{10,4096}={0,2}", hf_token)
        ):
            raise ValueError("invalid_hugging_face_token")
        if not isinstance(repo_id, str) or not _REPO.fullmatch(repo_id.strip()):
            raise ValueError("invalid_repository_id")
        if revision is not None and (not isinstance(revision, str) or not _SHA.fullmatch(revision)):
            raise ValueError("invalid_revision")
        repo_id = repo_id.strip()
        revision_path = f"/revision/{quote(revision)}" if revision else ""
        payload = await _json_get(
            f"{_HF_API}/{quote(repo_id, safe='/')}{revision_path}?blobs=true",
            headers={"Authorization": f"Bearer {hf_token}"} if hf_token else None,
        )
        if not isinstance(payload, dict):
            raise ModelCatalogError("hugging_face_detail_shape_invalid")
        revision, siblings = payload.get("sha"), payload.get("siblings")
        if not isinstance(revision, str) or not _SHA.fullmatch(revision) or not isinstance(siblings, list):
            raise ModelCatalogError("hugging_face_detail_missing_revision_or_files")
        card = payload.get("cardData") if isinstance(payload.get("cardData"), dict) else {}
        tags = payload.get("tags") if isinstance(payload.get("tags"), list) else []
        pipeline_tag = _text(payload.get("pipeline_tag"), 100)
        normalized_pipeline = pipeline_tag.lower().replace("_", "-") if pipeline_tag else ""
        image_generation_model = (
            normalized_pipeline in {"text-to-image", "image-generation"}
            or any(str(tag).lower() in {"text-to-image", "image-generation"} for tag in tags)
        )
        files = []
        image_files = []
        model_files = []
        whisper_cpp_files = []
        for item in siblings:
            if not isinstance(item, dict):
                continue
            name = item.get("rfilename")
            if (
                isinstance(name, str)
                and len(name) <= 512
                and not name.startswith("/")
                and "\\" not in name
                and not name.startswith(".")
                and all(part not in {"", ".", ".."} for part in name.split("/"))
                and not any(ord(char) < 32 for char in name)
            ):
                size, digest, git_sha1 = _size(item), _sha256(item), _git_sha1(item)
                model_files.append({
                    "filename": name, "size_bytes": size, "sha256": digest,
                    "git_sha1": git_sha1,
                    "downloadable": size is not None and (digest is not None or git_sha1 is not None),
                })
            if isinstance(name, str) and _GGUF.fullmatch(name):
                size, digest = _size(item), _sha256(item)
                files.append({"filename": name, "size_bytes": size, "sha256": digest, "downloadable": size is not None and digest is not None})
            if (
                repo_id == _WHISPER_CPP_REPO
                and normalized_pipeline == "automatic-speech-recognition"
                and isinstance(name, str)
                and "/" not in name
                and _WHISPER_CPP_ARTIFACT.fullmatch(name)
            ):
                size, digest, git_sha1 = _size(item), _sha256(item), _git_sha1(item)
                whisper_cpp_files.append({
                    "filename": name, "size_bytes": size, "sha256": digest,
                    "git_sha1": git_sha1,
                    "downloadable": size is not None and (digest is not None or git_sha1 is not None),
                })
            if not image_generation_model or not isinstance(name, str):
                continue
            if (
                len(name) > 512 or name.startswith(("/", ".")) or "\\" in name
                or any(part in {"", ".", ".."} for part in name.split("/"))
                or any(ord(char) < 32 for char in name)
            ):
                continue
            suffix = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
            if suffix not in _IMAGE_MODEL_EXTENSIONS:
                continue
            size, digest, git_sha1 = _size(item), _sha256(item), _git_sha1(item)
            image_files.append({
                "filename": name, "size_bytes": size, "sha256": digest,
                "git_sha1": git_sha1,
                "downloadable": size is not None and (digest is not None or git_sha1 is not None),
            })
        # A diffusion GGUF cannot run without its VAE and text encoder weights.
        # Download the ones the repository ships together with the GGUF.
        labels = {normalized_pipeline, *(str(tag).lower() for tag in tags)}
        if files and (labels & _DIFFUSION_LABELS):
            files.extend(
                dict(item) for item in model_files
                if item["sha256"] is not None
                and _COMPANION_WEIGHT.search(item["filename"].rsplit("/", 1)[-1])
            )
        files.sort(key=lambda f: (f["size_bytes"] is None, f["size_bytes"] or 0, f["filename"].lower()))
        image_files.sort(key=lambda f: (f["size_bytes"] is None, f["size_bytes"] or 0, f["filename"].lower()))
        model_files.sort(key=lambda f: (f["size_bytes"] is None, f["size_bytes"] or 0, f["filename"].lower()))
        whisper_cpp_files.sort(
            key=lambda f: (
                f["size_bytes"] is None,
                f["size_bytes"] or 0,
                f["filename"].lower(),
            )
        )
        is_whisper_cpp = (
            repo_id == _WHISPER_CPP_REPO
            and normalized_pipeline == "automatic-speech-recognition"
        )
        return {
            "model_id": repo_id, "revision": revision.lower(),
            "package_type": "whisper_cpp" if is_whisper_cpp else ("gguf" if files else "model_package"),
            "model_files": model_files[:257],
            "model_files_truncated": len(model_files) > 256,
            "image_files": image_files[:257],
            "image_files_truncated": len(image_files) > 256,
            "license_id": _text(card.get("license"), 128),
            "gated": _is_gated(payload.get("gated")),
            "pipeline_tag": pipeline_tag,
            "task_label": _infer_task_label(payload.get("pipeline_tag"), tags, repo_id, card.get("description")),
            "description": _text(card.get("description") or card.get("summary"), 2000),
            "downloads": payload.get("downloads") if isinstance(payload.get("downloads"), int) else None,
            "likes": payload.get("likes") if isinstance(payload.get("likes"), int) else None,
            "tags": [t[:100] for t in tags if isinstance(t, str)][:60],
            "source_url": f"{_HF_WEB}/{repo_id}",
            "provenance_url": f"{_HF_WEB}/{repo_id}/commit/{revision.lower()}",
            "gguf_files": files[:100],
            "whisper_cpp_files": whisper_cpp_files[:100],
            "trust_tier": _publisher_trust(repo_id, _TRUSTED_HF_PUBLISHERS)[0],
            "publisher_label": _publisher_trust(repo_id, _TRUSTED_HF_PUBLISHERS)[1],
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
                    revision = candidate.get("revision")
                    return await self.detail(
                        str(candidate["model_id"]),
                        revision=revision if isinstance(revision, str) and _SHA.fullmatch(revision) else None,
                    )
            except (ModelCatalogError, ValueError):
                return None

        details = await asyncio.gather(*(load_detail(candidate) for candidate in candidates))
        results = []
        for candidate, detail in zip(candidates, details):
            if detail is None:
                continue
            files = []
            for artifact in detail["gguf_files"]:
                if str(artifact.get("filename", "")).lower().endswith(".safetensors"):
                    continue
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


class _OllamaModelImage(HTMLParser):
    """Extract official model-page image, README prose, and default artifact size."""

    _SIZE_PATTERN = re.compile(
        r"(?i)\b\d+(?:[.,]\d+)?\s*(?:bytes?|kb|mb|gb|tb)\b"
    )

    def __init__(self, model_name: str):
        super().__init__(convert_charrefs=True)
        self.model_name = model_name
        self.image_url: str | None = None
        self.description: str | None = None
        self.size_bytes: int | None = None
        self.downloads: int | None = None
        self.likes: int | None = None
        self._heading_parts: list[str] = []
        self._capturing_heading = False
        self._in_readme = False
        self._readme_parts: list[str] = []
        self._page_text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        normalized_tag = tag.lower()

        # A new top-level section ends the README. Check at start-tag time so
        # the next section's heading text is never appended to README prose.
        # Keep h3 headings inside README because they may be nested subsections.
        if self._in_readme and normalized_tag in {"h1", "h2"}:
            self._in_readme = False

        if normalized_tag in {"h1", "h2", "h3"}:
            self._heading_parts = []
            self._capturing_heading = True
        if normalized_tag == "meta":
            key = (values.get("property") or values.get("name") or "").lower()
            content = values.get("content")
            if key in {"description", "og:description", "twitter:description"} and self.description is None:
                self.description = _text(content, 2000)
            source = content if key in {"og:image", "twitter:image"} else None
        elif normalized_tag == "img" and self.image_url is None:
            source = values.get("src")
        else:
            source = None
        if isinstance(source, str):
            candidate = urlsplit(source if source.startswith("https://") else f"https://ollama.com{source}")
            expected_path = f"/assets/library/{self.model_name}/"
            if (
                candidate.scheme == "https"
                and candidate.hostname == "ollama.com"
                and candidate.path.startswith(expected_path)
                and len(candidate.path) > len(expected_path)
            ):
                self.image_url = candidate.geturl()

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"h1", "h2", "h3"} and self._capturing_heading:
            heading = " ".join(" ".join(self._heading_parts).split()).lower()
            if heading == "readme":
                self._in_readme = True
            elif self._in_readme and tag.lower() == "h2":
                self._in_readme = False
            self._capturing_heading = False
            self._heading_parts = []

    def handle_data(self, data: str) -> None:
        if self._capturing_heading:
            self._heading_parts.append(data)
        if self._in_readme and data.strip():
            self._readme_parts.append(data.strip())
        if data.strip():
            self._page_text_parts.append(data.strip())

    def finalize_metadata(self) -> None:
        if self.description is None and self._readme_parts:
            self.description = _model_card_description(" ".join(self._readme_parts))
        page_text = " ".join(self._page_text_parts)
        if self.size_bytes is None:
            match = self._SIZE_PATTERN.search(page_text)
            if match:
                self.size_bytes = _human_size_bytes(match.group(0))
        if self.downloads is None:
            self.downloads = _published_count(page_text, "pulls")
        if self.likes is None:
            self.likes = _published_count(page_text, "likes")


class OllamaPublicCatalog:
    """Read-only search of Ollama's public library page; never contacts local Ollama."""

    async def search(self, query: str, limit: int = 10, *, offset: int = 0) -> list[dict[str, object]]:
        limit, query = _limit(limit), _text(query, 100)
        if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 10000:
            raise ValueError("offset must be between 0 and 10000")
        if query is None or len(query) < 2:
            raise ValueError("query must contain at least two characters")
        # The public search page displays 20 model links per page. Translate
        # the API's absolute offset into Ollama's 1-based page and combine the
        # remainder with the next upstream page when an 8-card UI page crosses
        # the 20-model boundary.
        upstream_page, page_offset = divmod(offset, 20)
        selected_models = []
        selected_ids = set()
        try:
            async with httpx.AsyncClient(timeout=8, trust_env=True, follow_redirects=True) as client:
                # A 20-item upstream page can contribute at most one partial
                # page plus one full continuation for the UI's <=20 result cap.
                for _ in range(2):
                    async with client.stream(
                        "GET", _OLLAMA_SEARCH,
                        params={"q": query, "page": upstream_page + 1},
                        headers={"Accept": "text/html"},
                    ) as response:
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
                    page_models = list(parser.models.items())
                    for name, url in page_models[page_offset:]:
                        if name not in selected_ids:
                            selected_models.append((name, url))
                            selected_ids.add(name)
                    if len(selected_models) >= limit or len(page_models) < 20:
                        break
                    upstream_page += 1
                    page_offset = 0

                # Search results expose model links, not image metadata.
                # Resolve real README images with bounded concurrency; models
                # without one keep the normal per-card fallback.
                semaphore = asyncio.Semaphore(4)

                async def load_model_metadata(name: str, page_url: str) -> dict[str, object]:
                    async with semaphore:
                        try:
                            async with client.stream(
                                "GET", page_url, headers={"Accept": "text/html"}
                            ) as response:
                                response.raise_for_status()
                                declared = response.headers.get("content-length")
                                if declared is not None and int(declared) > _MAX_BODY:
                                    return {}
                                body = bytearray()
                                async for chunk in response.aiter_bytes():
                                    if len(body) + len(chunk) > _MAX_BODY:
                                        return {}
                                    body.extend(chunk)
                            parser = _OllamaModelImage(name)
                            parser.feed(body.decode("utf-8", errors="strict"))
                            parser.close()
                            parser.finalize_metadata()
                            return {
                                "thumbnail_url": parser.image_url,
                                "description": parser.description,
                                "size_bytes": parser.size_bytes,
                                "downloads": parser.downloads,
                                "likes": parser.likes,
                            }
                        except (httpx.HTTPError, UnicodeDecodeError, ValueError):
                            return {}

                metadata = await asyncio.gather(*(
                    load_model_metadata(name, url) for name, url in selected_models[:limit]
                ))
        except ModelCatalogError:
            raise
        except (httpx.HTTPError, UnicodeDecodeError, ValueError) as exc:
            raise ModelCatalogError("ollama_catalog_unavailable_or_invalid") from exc
        results = []
        for (name, url), model_metadata in zip(selected_models[:limit], metadata):
            result = {
                "model_id": name, "source_kind": "ollama_catalog", "source_url": url,
                "description": model_metadata.get("description"),
                "size_bytes": model_metadata.get("size_bytes"),
                "size_label": "Default Ollama tag",
                "task_label": _infer_task_label(None, [], name, model_metadata.get("description")),
                "downloads": model_metadata.get("downloads"),
                "likes": model_metadata.get("likes"),
                "trust_tier": "verified_publisher" if name.casefold() in _TRUSTED_OLLAMA_MODELS else "community",
                "publisher_label": "Official model family" if name.casefold() in _TRUSTED_OLLAMA_MODELS else None,
                "download_started": False,
                "generation_enabled": False, "details_available": True,
            }
            if model_metadata.get("thumbnail_url") is not None:
                result["thumbnail_url"] = model_metadata["thumbnail_url"]
            results.append(result)
        return results
