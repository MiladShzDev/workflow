"""Reconcile discovered managed model artifacts into the Local Provider inventory.

This registry entry is metadata-only until a task-specific runtime adapter is
verified. Discovery never enables a Provider or claims inference readiness.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from agent.providers.models import ProviderDefinition, ProviderType
from core.agent_container import container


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


def _provider_id(model_id: str) -> str:
    digest = hashlib.sha256(model_id.encode("utf-8")).hexdigest()[:24]
    return f"local-model-{digest}"


def reconcile_managed_models(artifacts: list[dict[str, Any]]) -> int:
    """Idempotently upsert metadata-only Local Providers for discovered models."""
    registry = container.provider_registry
    changed = 0
    for artifact in artifacts:
        model_id = artifact.get("model_id")
        model_path = artifact.get("path")
        display_name = artifact.get("display_name") or artifact.get("folder_id") or model_id
        if not isinstance(model_id, str) or not model_id.strip():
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
        artifact["detected_capabilities"] = list(capabilities)
        artifact["capability_state"] = "architecture_declared" if capabilities else "unknown"
        artifact["runtime_state"] = "unverified"
        provider_id = _provider_id(str(resolved))
        artifact["provider_id"] = provider_id
        current = registry.get(provider_id)
        configuration = {
            "managed_model": True,
            "model_id": model_id,
            "inventory_identity": str(resolved),
            "model_path": str(resolved),
            "source_kind": str(artifact.get("source_kind", "managed_model_store")),
            "artifact_type": str(artifact.get("artifact_type", "local_model")),
            "runtime_state": "unverified",
            "capability_state": "architecture_declared" if capabilities else "unknown",
            "detected_capabilities": list(capabilities),
        }
        definition = ProviderDefinition(
            id=provider_id,
            display_name=str(display_name)[:200],
            provider_type=ProviderType.LOCAL,
            endpoint=None,
            capabilities=capabilities,
            enabled=False,
            configuration=configuration,
        )
        if current == definition:
            continue
        # Do not overwrite a user-managed Provider that happens to share this ID.
        if current is not None and current.configuration.get("managed_model") is not True:
            continue
        registry.upsert(definition)
        changed += 1
    return changed
