"""Pinned download details for the files a Wan 2.2 TI2V model needs besides its weights.

Only these fixed repository paths can be requested. The current commit, size and
publisher SHA-256 are read from Hugging Face so the download is pinned and verified.
"""
from __future__ import annotations

import json
import re
from typing import Any

import httpx

# name -> (repository, path inside the repository)
SOURCES = {
    "vae": (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "split_files/vae/wan2.2_vae.safetensors",
    ),
    "text_encoder": ("off-grid-ai/Video-Companions-GGUF", "umt5-xxl-encoder-Q4_K_M.gguf"),
}
_MAX_METADATA_BYTES = 2 * 1024 * 1024
_SHA1 = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class VideoComponentSourceError(RuntimeError):
    """The publisher metadata is unavailable or incomplete."""


async def _repository_metadata(repo_id: str) -> Any:
    url = f"https://huggingface.co/api/models/{repo_id}/revision/main?blobs=true"
    try:
        async with (
            httpx.AsyncClient(timeout=20, trust_env=False, follow_redirects=False) as client,
            client.stream("GET", url, headers={"Accept": "application/json"}) as response,
        ):
            response.raise_for_status()
            body = bytearray()
            async for chunk in response.aiter_bytes():
                body.extend(chunk)
                if len(body) > _MAX_METADATA_BYTES:
                    raise VideoComponentSourceError("metadata_too_large")
        return json.loads(body)
    except (httpx.HTTPError, ValueError) as exc:
        raise VideoComponentSourceError("metadata_unavailable") from exc


def parse_component(name: str, payload: Any) -> dict[str, Any]:
    repo_id, source_path = SOURCES[name]
    try:
        revision = payload["sha"]
        entry = next(
            item for item in payload["siblings"] if item.get("rfilename") == source_path
        )
        digest = str(entry["lfs"].get("sha256") or entry["lfs"].get("oid"))
        digest = digest.removeprefix("sha256:").lower()
        size = entry.get("size") or entry["lfs"].get("size")
    except (KeyError, TypeError, AttributeError, StopIteration) as exc:
        raise VideoComponentSourceError("metadata_incomplete") from exc
    if (
        not isinstance(revision, str)
        or not _SHA1.fullmatch(revision)
        or not _SHA256.fullmatch(digest)
        or type(size) is not int
        or size <= 0
    ):
        raise VideoComponentSourceError("metadata_incomplete")
    return {
        "name": name,
        "repo_id": repo_id,
        "revision": revision,
        "filename": source_path.rsplit("/", 1)[-1],
        "source_path": source_path,
        "sha256": digest,
        "size_bytes": size,
    }


async def resolve_component_sources(names: list[str]) -> list[dict[str, Any]]:
    return [
        parse_component(name, await _repository_metadata(SOURCES[name][0]))
        for name in names
    ]
