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

# name -> (repository, path inside the repository) for architecture fallbacks.
SOURCES = {
    "vae": (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged",
        "split_files/vae/wan2.2_vae.safetensors",
    ),
    "text_encoder": ("off-grid-ai/Video-Companions-GGUF", "umt5-xxl-encoder-Q4_K_M.gguf"),
}
# Wan 2.2 TI2V publishes its VAE beside the generator weights. Resolve it from
# the exact model revision rather than the unrelated ComfyUI repackaged repo.
MODEL_REPOSITORY_SOURCES = {
    "off-grid-ai/Wan2.2-TI2V-5B-GGUF": {
        "vae": "wan2.2_vae.safetensors",
    },
}
_SHA1 = re.compile(r"[0-9a-f]{40}")


class VideoComponentSourceError(RuntimeError):
    """A safe, stable reason why a curated component could not be resolved."""

    def __init__(self, reason_code: str) -> None:
        self.reason_code = reason_code
        super().__init__(reason_code)


def parse_component(
    name: str,
    payload: Any,
    *,
    repo_id: str | None = None,
    source_path: str | None = None,
) -> dict[str, Any]:
    default_repo_id, default_source_path = SOURCES[name]
    repo_id = repo_id or default_repo_id
    source_path = source_path or default_source_path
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


async def resolve_component_sources(
    names: list[str],
    *,
    model_repo_id: str | None = None,
    model_revision: str | None = None,
    model_payload: Any = None,
) -> list[dict[str, Any]]:
    resolved = []
    for name in names:
        if name not in SOURCES:
            raise VideoComponentSourceError("component_rule_unknown")
        model_path = MODEL_REPOSITORY_SOURCES.get(model_repo_id or "", {}).get(name)
        if model_path is not None:
            if not isinstance(model_payload, dict) or model_payload.get("sha") != model_revision:
                raise VideoComponentSourceError("revision_mismatch")
            repo_id = model_repo_id
            source_path = model_path
            payload = model_payload
        else:
            repo_id, source_path = SOURCES[name]
            try:
                payload = await _metadata(repo_id)
            except ModelDependencyResolutionError as exc:
                raise VideoComponentSourceError(exc.reason_code) from exc
        try:
            resolved.append(
                parse_component(
                    name,
                    payload,
                    repo_id=repo_id,
                    source_path=source_path,
                )
            )
        except ModelDependencyResolutionError as exc:
            raise VideoComponentSourceError(exc.reason_code) from exc
    return resolved
