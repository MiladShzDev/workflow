"""Source-aware, read-only inventory contract for local AI models.

The inventory keeps provider identity separate from payload storage and runtime
lifecycle. It never infers task/architecture or grants trust/readiness.
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_ollama_model_name,
)


class ModelInventoryContractError(ValueError):
    """A model entry cannot be represented by the canonical inventory contract."""


_SOURCE_KINDS = {"hugging_face", "ollama", "local_file"}
_INSPECTION_STATES = {"not_inspected", "inspected", "incomplete", "unsupported", "unresolved"}
_IDENTIFIER_RE = re.compile(r"^[a-z0-9][a-z0-9._+-]{0,127}$")
_REVISION_RE = re.compile(r"^[0-9a-f]{40}$")


def _optional_text(value: object, *, max_length: int = 512) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    if (
        not normalized
        or len(normalized) > max_length
        or any(ord(char) < 32 or ord(char) == 127 for char in normalized)
    ):
        return None
    return normalized


def _optional_size(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _metadata(value: object, *, allowed: set[str]) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    result: dict[str, Any] = {}
    for key in sorted(allowed):
        item = value.get(key)
        if isinstance(item, str):
            text = _optional_text(item, max_length=2048)
            if text is not None:
                result[key] = text
        elif isinstance(item, bool) or item is None:
            if item is not None:
                result[key] = item
        elif isinstance(item, int) and not isinstance(item, bool) and item >= 0:
            result[key] = item
        elif isinstance(item, list):
            bounded = [
                text for raw in item[:32]
                if (text := _optional_text(raw, max_length=128)) is not None
            ]
            if bounded:
                result[key] = bounded
    return result


@dataclass(frozen=True, slots=True)
class ModelInventorySource:
    kind: str
    model_id: str
    revision: str | None
    artifact_id: str | None
    trust_tier: str


@dataclass(frozen=True, slots=True)
class ModelInventoryArtifact:
    kind: str
    path: str | None
    model_name: str | None


@dataclass(frozen=True, slots=True)
class ModelInventoryItem:
    inventory_id: str
    source: ModelInventorySource
    storage_kind: str
    artifact: ModelInventoryArtifact
    format: str
    architecture: str | None
    task: str | None
    size_bytes: int | None
    inspection: dict[str, Any]
    metadata: dict[str, Any]
    lifecycle: dict[str, bool | str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "inventory_id": self.inventory_id,
            "source": {
                "kind": self.source.kind,
                "model_id": self.source.model_id,
                "revision": self.source.revision,
                "artifact_id": self.source.artifact_id,
                "trust_tier": self.source.trust_tier,
            },
            "storage": {
                "kind": self.storage_kind,
                "artifact": {
                    "kind": self.artifact.kind,
                    "path": self.artifact.path,
                    "model_name": self.artifact.model_name,
                },
            },
            "model": {
                "format": self.format,
                "architecture": self.architecture,
                "task": self.task,
                "size_bytes": self.size_bytes,
            },
            "inspection": dict(self.inspection),
            "metadata": dict(self.metadata),
            "lifecycle": dict(self.lifecycle),
        }


def normalize_model_inventory_item(
    record: Mapping[str, Any],
    *,
    source_kind: str | None = None,
) -> ModelInventoryItem:
    """Normalize one legacy source record without promoting unknown metadata."""
    if not isinstance(record, Mapping):
        raise ModelInventoryContractError("model record must be an object")

    source_record = record.get("source")
    source_record = source_record if isinstance(source_record, Mapping) else {}
    raw_kind = source_kind or source_record.get("kind")
    if raw_kind is None:
        legacy_kind = record.get("source_kind")
        raw_kind = "ollama" if legacy_kind == "ollama" else (
            "hugging_face" if legacy_kind == "hugging_face" else "local_file"
        )
    if not isinstance(raw_kind, str) or raw_kind not in _SOURCE_KINDS:
        raise ModelInventoryContractError("unsupported model source kind")

    raw_model_id = source_record.get("model_id", record.get("model_id"))
    model_id = _optional_text(raw_model_id, max_length=512)
    if model_id is None:
        raise ModelInventoryContractError("model identity is missing or invalid")

    revision = _optional_text(source_record.get("revision"), max_length=64)
    if raw_kind == "hugging_face":
        if revision is None or not _REVISION_RE.fullmatch(revision.lower()):
            raise ModelInventoryContractError("Hugging Face inventory entries require an immutable revision")
        revision = revision.lower()
        if (
            not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}",
                model_id,
            )
            or ".." in model_id
        ):
            raise ModelInventoryContractError("Hugging Face model identity must be an owner/repository ID")
        artifact_id = _optional_text(source_record.get("artifact_id"), max_length=512)
        if artifact_id is not None and (
            artifact_id.startswith("/")
            or "\\" in artifact_id
            or any(part in {"", ".", ".."} for part in artifact_id.split("/"))
        ):
            raise ModelInventoryContractError("Hugging Face artifact identity must be a safe relative path")
        inventory_id = f"hugging_face:{model_id}@{revision}"
        if artifact_id is not None:
            inventory_id = f"{inventory_id}#{artifact_id}"
        storage_kind = "managed_model_store"
        artifact_path = _optional_text(record.get("path"), max_length=4096)
        artifact = ModelInventoryArtifact("managed_file" if artifact_path else "package_reference", artifact_path, None)
    elif raw_kind == "ollama":
        try:
            model_id = validate_ollama_model_name(model_id)
        except ModelSourceValidationError as exc:
            raise ModelInventoryContractError("Ollama model identity is invalid") from exc
        artifact_id = None
        provider_digest = _optional_text(record.get("digest"), max_length=128)
        revision = (
            provider_digest.lower()
            if provider_digest is not None
            and re.fullmatch(r"sha256:[0-9a-fA-F]{64}", provider_digest)
            else None
        )
        inventory_id = f"ollama:{model_id}"
        if revision is not None:
            inventory_id = f"{inventory_id}@{revision}"
        storage_kind = "ollama_daemon"
        artifact = ModelInventoryArtifact("ollama_daemon_model", None, model_id)
    else:
        revision = None
        artifact_id = None
        inventory_id = f"local_file:{model_id}"
        storage_kind = "managed_model_store"
        artifact_path = _optional_text(record.get("path"), max_length=4096)
        artifact = ModelInventoryArtifact("managed_file" if artifact_path else "unresolved", artifact_path, None)

    raw_format = record.get("format")
    details = record.get("details")
    details = details if isinstance(details, Mapping) else {}
    if raw_format is None and raw_kind == "ollama":
        raw_format = details.get("format")
    model_format = _optional_text(raw_format, max_length=128)
    if model_format is None or not _IDENTIFIER_RE.fullmatch(model_format.lower()):
        model_format = "unknown"
    else:
        model_format = model_format.lower()

    raw_metadata = record.get("model_metadata")
    model_metadata = raw_metadata if isinstance(raw_metadata, Mapping) else {}
    raw_inspected_metadata = record.get("metadata")
    inspected_metadata = raw_inspected_metadata if isinstance(raw_inspected_metadata, Mapping) else {}
    raw_architecture = record.get("architecture")
    if raw_architecture is None:
        raw_architecture = inspected_metadata.get("architecture")
    if raw_architecture is None:
        source_architectures = model_metadata.get("architectures")
        if isinstance(source_architectures, list) and len(source_architectures) == 1:
            raw_architecture = source_architectures[0]
    architecture = _optional_text(raw_architecture, max_length=128)
    task = _optional_text(record.get("task", model_metadata.get("pipeline_tag")), max_length=128)
    if task is not None:
        task = task.lower() if _IDENTIFIER_RE.fullmatch(task.lower()) else None

    raw_inspection = record.get("inspection")
    inspection = dict(raw_inspection) if isinstance(raw_inspection, Mapping) else {}
    inspection_status = inspection.get("status")
    if not isinstance(inspection_status, str) or inspection_status not in _INSPECTION_STATES:
        inspection_status = "not_inspected" if artifact.path is not None or artifact.model_name else "unresolved"
    inspection_reason = _optional_text(inspection.get("reason_code"), max_length=128)
    if inspection_reason is None:
        inspection_reason = (
            "OLLAMA_SOURCE_METADATA_ONLY" if raw_kind == "ollama"
            else "FORMAT_INSPECTION_NOT_RUN" if artifact.path is not None
            else "MODEL_ARTIFACT_UNRESOLVED"
        )
    inspection = {
        "status": inspection_status,
        "reason_code": inspection_reason,
        "format": model_format,
        "architecture": architecture,
        "task": task,
    }

    if raw_kind == "ollama":
        metadata = {
            "details": _metadata(
                details,
                allowed={"family", "families", "parameter_size", "quantization_level", "parent_model", "format"},
            ),
            "digest": _optional_text(record.get("digest"), max_length=128),
            "modified_at": _optional_text(record.get("modified_at"), max_length=128),
        }
        trust_tier = "user_supplied"
    else:
        metadata = {
            "model": _metadata(
                model_metadata,
                allowed={"pipeline_tag", "architectures", "model_type", "library_name", "tags", "metadata_source"},
            ),
            "inspected": _metadata(
                inspected_metadata,
                allowed={"architecture", "model_name", "context_length", "block_count", "embedding_length"},
            ),
            "display_name": _optional_text(record.get("display_name"), max_length=256),
            "description": _optional_text(record.get("description"), max_length=2048),
            "package_id": _optional_text(record.get("package_id"), max_length=256),
            "primary_artifact": _optional_text(record.get("primary_artifact"), max_length=512),
        }
        raw_trust_tier = _optional_text(source_record.get("trust_tier"), max_length=64)
        trust_tier = raw_trust_tier if raw_trust_tier in {"curated", "user_supplied"} else "user_supplied"

    return ModelInventoryItem(
        inventory_id=inventory_id,
        source=ModelInventorySource(
            raw_kind,
            model_id,
            revision,
            artifact_id if raw_kind == "hugging_face" else None,
            trust_tier,
        ),
        storage_kind=storage_kind,
        artifact=artifact,
        format=model_format,
        architecture=architecture,
        task=task,
        size_bytes=_optional_size(record.get("size_bytes")),
        inspection=inspection,
        metadata={key: value for key, value in metadata.items() if value is not None},
        lifecycle={
            "present": True,
            "download_started": False,
            "generation_enabled": False,
            "ready": False,
        },
    )


def build_unified_model_inventory(
    managed_models: Sequence[Mapping[str, Any]],
    ollama_models: Sequence[Mapping[str, Any]],
    *,
    ollama_available: bool,
) -> dict[str, Any]:
    """Combine managed Hugging Face/local entries and external Ollama daemon entries."""
    items: list[ModelInventoryItem] = []
    seen: set[str] = set()
    for record in managed_models:
        if not isinstance(record, Mapping):
            continue
        source = record.get("source")
        source = source if isinstance(source, Mapping) else {}
        source_kind = source.get("kind")
        item = normalize_model_inventory_item(record, source_kind=source_kind)
        if item.inventory_id in seen:
            raise ModelInventoryContractError("duplicate model inventory identity")
        seen.add(item.inventory_id)
        items.append(item)
    for record in ollama_models:
        if not isinstance(record, Mapping):
            continue
        item = normalize_model_inventory_item(record, source_kind="ollama")
        if item.inventory_id in seen:
            raise ModelInventoryContractError("duplicate model inventory identity")
        seen.add(item.inventory_id)
        items.append(item)

    items.sort(key=lambda item: (item.source.kind, item.source.model_id.casefold(), item.source.revision or ""))
    return {
        "schema_version": 1,
        "models": [item.to_dict() for item in items],
        "providers": {
            "hugging_face": {
                "status": "available",
                "storage_kind": "managed_model_store",
            },
            "ollama": {
                "status": "available" if ollama_available else "unavailable",
                "storage_kind": "ollama_daemon",
                "reason_code": None if ollama_available else "OLLAMA_DISCOVERY_UNAVAILABLE",
            },
        },
        "generation_enabled": False,
    }
