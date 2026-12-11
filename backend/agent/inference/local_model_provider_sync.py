"""Detect task specialties for discovered local model inventory artifacts.

This module is deliberately read-only with respect to ProviderRegistry.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

_TEXT_ARCHITECTURES = {
    "llamaforcausallm", "mistralforcausallm", "qwen2forcausallm",
    "qwen3forcausallm", "gemmaforcausallm", "phi3forcausallm",
    "phi4mmforcausallm", "falconforcausallm", "gptneoxforcausallm",
}
_VISION_MARKERS = ("llava", "qwen2_vl", "qwen2.5_vl", "idefics", "pixtral")
_IMAGE_MODEL_TYPES = {"flux", "stable-diffusion", "sd3", "stable_diffusion"}


def _safe_config(path: Path) -> dict[str, Any] | None:
    candidate = path / "config.json"
    try:
        if (
            candidate.is_symlink()
            or not candidate.is_file()
            or candidate.stat().st_size > 2 * 1024 * 1024
        ):
            return None
        resolved = candidate.resolve(strict=True)
        if path.resolve(strict=True) not in resolved.parents:
            return None
        value = json.loads(resolved.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else None
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError):
        return None


def _capability_metadata(path: Path) -> tuple[str, ...]:
    config = _safe_config(path)
    contents = path / "contents"
    if config is None and contents.is_dir() and not contents.is_symlink():
        candidates = []
        for current, directories, filenames in os.walk(
            contents, topdown=True, followlinks=False,
        ):
            current_path = Path(current)
            directories[:] = [
                name for name in directories
                if not (current_path / name).is_symlink()
            ]
            if "config.json" in filenames:
                candidates.append(current_path)
                if len(candidates) >= 64:
                    break
        for candidate in sorted(candidates, key=lambda item: str(item).casefold()):
            config = _safe_config(candidate)
            if config is not None:
                break
    if config is None:
        return ()
    model_type = str(config.get("model_type", "")).strip().lower()
    architectures = config.get("architectures", [])
    if not isinstance(architectures, list):
        architectures = []
    normalized = {re.sub(r"[^a-z0-9]", "", str(item).lower()) for item in architectures}
    capabilities: set[str] = set()
    if model_type in _IMAGE_MODEL_TYPES or "flux" in model_type:
        capabilities.add("image-generation")
    if normalized & _TEXT_ARCHITECTURES:
        capabilities.update(("chat", "text-generation"))
    if any(marker in model_type for marker in _VISION_MARKERS) or config.get("vision_config") is not None:
        capabilities.add("image-input")
    return tuple(sorted(capabilities))


_TASK_CAPABILITIES = {
    "text_generation": ("chat", "text-generation"),
    "vision": ("chat", "text-generation", "image-input", "vision"),
    "image_generation": ("image-generation",),
    "video_generation": ("video-generation",),
    "automatic_speech_recognition": ("voice-input",),
    "text_to_speech": ("voice-output",),
    "audio_generation": ("voice-output",),
    "audio_classification": ("audio-analysis",),
}


def _task_capabilities(artifact: dict[str, Any], resolved: Path) -> tuple[str, ...]:
    """Derive specialties from the same content-based detection the engine uses.

    Covers models without a recognizable config.json (single safetensors files,
    video/diffusion families, renamed weights). Read-only and bounded.
    """
    from agent.inference.engine_requirement import resolve_required_engine

    try:
        resolution = resolve_required_engine(artifact, files_root=resolved)
    except (OSError, RuntimeError, ValueError, TypeError):
        return ()
    task = resolution.evidence.get("task")
    return _TASK_CAPABILITIES.get(task, ()) if isinstance(task, str) else ()


def annotate_managed_models(artifacts: list[dict[str, Any]]) -> int:
    """Attach detected specialty metadata to inventory rows without registering Providers."""
    annotated = 0
    for artifact in artifacts:
        # Imported package rows use package_id; discovered loose folders use model_id.
        model_identity = artifact.get("model_id") or artifact.get("package_id") or artifact.get("folder_id")
        model_path = artifact.get("path")
        if not isinstance(model_identity, str) or not model_identity.strip():
            continue
        if not isinstance(model_path, str) or not Path(model_path).is_absolute():
            continue
        path = Path(model_path)
        if path.is_symlink():
            continue
        try:
            resolved = path.resolve(strict=True)
            if not resolved.exists():
                continue
        except (OSError, RuntimeError, ValueError):
            continue
        capabilities = _capability_metadata(resolved) if resolved.is_dir() else ()
        # Config-based detection is a whitelist; fall back to content/task detection
        # when it found nothing or only a partial answer (no generation specialty).
        if not capabilities or not any(
            item in capabilities for item in ("chat", "image-generation", "video-generation")
        ):
            capabilities = tuple(sorted({*capabilities, *_task_capabilities(artifact, resolved)}))
        artifact["detected_capabilities"] = list(capabilities)
        artifact["capability_state"] = "architecture_declared" if capabilities else "unknown"
        artifact["runtime_state"] = "unverified"
        annotated += 1
    return annotated
