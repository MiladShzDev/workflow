"""Pinned download details for the files a Wan 2.2 TI2V model needs besides its weights.

Only these fixed repository paths can be requested. The current commit, size and
publisher SHA-256 are read from Hugging Face so the download is pinned and verified.
"""
from __future__ import annotations

import re
from typing import Any

from agent.inference.model_dependency_resolver import (
    ModelDependencyResolutionError,
    _digest_entry,
    _metadata,
)

# name -> (repository, path inside the repository)
SOURCES = {
    "vae": (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "split_files/vae/wan2.2_vae.safetensors",
    ),
    "text_encoder": ("off-grid-ai/Video-Companions-GGUF", "umt5-xxl-encoder-Q4_K_M.gguf"),
}
_SHA1 = re.compile(r"[0-9a-f]{40}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class VideoComponentSourceError(RuntimeError):
    """A safe, stable reason why a curated component could not be resolved."""

    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


def parse_component(name: str, payload: Any) -> dict[str, Any]:
    repo_id, source_path = SOURCES[name]
    try:
        revision = payload["sha"]
        digest, size = _digest_entry(payload, source_path)
    except (KeyError, TypeError, ModelDependencyResolutionError) as exc:
        reason = exc.reason_code if isinstance(exc, ModelDependencyResolutionError) else "metadata_incomplete"
        raise VideoComponentSourceError(reason) from exc
    if not isinstance(revision, str) or not _SHA1.fullmatch(revision):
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
    resolved = []
    for name in names:
        if name not in SOURCES:
            raise VideoComponentSourceError("component_rule_unknown")
        repo_id, _ = SOURCES[name]
        try:
            resolved.append(parse_component(name, await _metadata(repo_id)))
        except ModelDependencyResolutionError as exc:
            raise VideoComponentSourceError(exc.reason_code) from exc
    return resolved
