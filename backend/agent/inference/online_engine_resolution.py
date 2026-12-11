"""Silent online fallback for engine selection of downloaded models.

Used only when the local, file-based decision in ``engine_requirement`` found no
engine. The Backend re-reads the model's own pinned Hugging Face repository (and,
if needed, its declared base model) through the fixed Hub metadata API, then
re-runs the same deterministic resolver with that evidence. Online data is
untrusted advice: it can only fill gaps in local evidence, never installs,
downloads or activates anything, and a failure leaves the local result intact.
"""
from __future__ import annotations

import re
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from agent.inference.engine_requirement import (
    EngineResolution,
    resolve_entry_engine,
)
from agent.inference.hugging_face_review import HuggingFaceReviewError

_CACHE_TTL_SECONDS = 600.0
_CACHE_LIMIT = 64
_MAX_BASE_MODELS = 2
_cache: dict[tuple[str, str, str | None], tuple[float, dict[str, Any]]] = {}


class EngineEvidenceSource(Protocol):
    async def fetch_engine_evidence(
        self, repo_id: str, revision: str | None, *, hf_token: str | None = None,
    ) -> dict[str, Any]: ...


async def _find_repository(
    entry: Mapping[str, Any],
    origin: Mapping[str, Any],
    source: EngineEvidenceSource,
    hf_token: str | None,
) -> str | None:
    finder = getattr(source, "find_engine_evidence_repo", None)
    if finder is None:
        return None
    candidates: list[str] = []
    for value in (origin.get("model_id"), entry.get("display_name"), entry.get("model_id")):
        if not isinstance(value, str):
            continue
        name = value.split("@", 1)[0].rsplit("/", 1)[-1].strip()
        name = re.sub(r"\.(gguf|safetensors|onnx|bin)$", "", name, flags=re.IGNORECASE)
        if name and name not in candidates:
            candidates.append(name)
    for name in candidates[:2]:
        try:
            repo = await finder(name, hf_token=hf_token)
        except HuggingFaceReviewError:
            continue
        if repo:
            return repo
    return None


def clear_online_resolution_cache() -> None:
    _cache.clear()


def _failure_code(error: HuggingFaceReviewError) -> str:
    return {
        "hugging_face_access_denied": "HUGGING_FACE_ACCESS_DENIED",
        "hugging_face_authentication_required": "HUGGING_FACE_AUTHENTICATION_REQUIRED",
    }.get(str(error).strip().lower(), "HUGGING_FACE_METADATA_UNAVAILABLE")


def _payload(resolution: EngineResolution, status: str, code: str | None = None) -> dict[str, Any]:
    payload = resolution.to_payload()
    lookup: dict[str, Any] = {"status": status}
    if code:
        lookup["code"] = code
    payload["online_lookup"] = lookup
    return payload


async def resolve_engine_online(
    entry: Mapping[str, Any],
    *,
    model_root: Path,
    source: EngineEvidenceSource,
    hf_token: str | None = None,
) -> dict[str, Any]:
    """Return the ``engine_resolution`` payload after the online fallback."""
    local = resolve_entry_engine(entry, model_root=model_root)
    if local.resolved:
        return _payload(local, "not_needed")

    origin = entry.get("source")
    origin = origin if isinstance(origin, Mapping) else {}
    repo_id = origin.get("model_id") if origin.get("kind") == "hugging_face" else None
    revision = origin.get("revision")
    revision = revision if isinstance(revision, str) and revision else None
    if not isinstance(repo_id, str) or not repo_id:
        # No usable Hugging Face source: look for a repository with exactly the
        # model's own name. Evidence from it is advisory head metadata.
        repo_id = await _find_repository(entry, origin, source, hf_token)
        revision = None
        if repo_id is None:
            return _payload(local, "skipped", "NO_ONLINE_SOURCE")

    artifact = origin.get("artifact_id")
    cache_key = (repo_id, revision or "", artifact if isinstance(artifact, str) else None)
    cached = _cache.get(cache_key)
    if cached is not None and time.monotonic() - cached[0] < _CACHE_TTL_SECONDS:
        return dict(cached[1])

    try:
        evidence = await source.fetch_engine_evidence(repo_id, revision, hf_token=hf_token)
    except HuggingFaceReviewError as exc:
        # Transient or authorization failures are never cached.
        return _payload(local, "failed", _failure_code(exc))

    remote = {key: evidence.get(key) for key in (
        "pipeline_tag", "library_name", "model_type", "architectures", "tags", "file_names",
    )}
    remote["source"] = "online_pinned_revision" if revision else "online_repository_head"
    result = resolve_entry_engine(entry, model_root=model_root, remote=remote)
    status = "ok"

    if not result.resolved:
        # Fine-tunes often omit a task; their declared base model carries it.
        bases = evidence.get("base_models")
        for base in (bases if isinstance(bases, list) else [])[:_MAX_BASE_MODELS]:
            try:
                base_evidence = await source.fetch_engine_evidence(
                    base, None, hf_token=hf_token
                )
            except HuggingFaceReviewError:
                status = "partial"
                continue
            # Only the task-bearing fields of a base model are borrowed.
            borrowed = dict(remote)
            for key in ("pipeline_tag", "architectures"):
                if not borrowed.get(key) and base_evidence.get(key):
                    borrowed[key] = base_evidence[key]
            if borrowed == remote:
                continue
            borrowed["source"] = f"online_base_model:{base}"
            candidate = resolve_entry_engine(entry, model_root=model_root, remote=borrowed)
            if candidate.resolved:
                result = candidate
                break

    payload = _payload(result, status)
    if status != "partial":
        if len(_cache) >= _CACHE_LIMIT:
            _cache.pop(next(iter(_cache)))
        _cache[cache_key] = (time.monotonic(), dict(payload))
    return payload
