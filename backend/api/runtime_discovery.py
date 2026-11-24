"""Authenticated, read-only Universal Runtime Discovery API."""
from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query

from agent.inference.runtime_discovery import (
    RuntimeDiscoveryError,
    RuntimeDiscoveryService,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/native-inference/runtime-discovery",
    tags=["native-inference-runtime-discovery"],
    dependencies=[Depends(require_local_desktop_client)],
)


@router.get("/search")
async def search_runtime_engines(
    q: str = Query(default="", max_length=100),
    model_id: str = Query(min_length=1, max_length=512),
    limit: int = Query(default=20, ge=1, le=20),
):
    """Search upstream runtime projects without authorizing package installation."""
    if model_id.strip() != model_id or not re.fullmatch(r"[^\x00-\x1f]{1,512}", model_id):
        raise HTTPException(status_code=422, detail={"code": "MODEL_ID_INVALID"})
    try:
        from api.native_inference import list_managed_gguf_models

        inventory = await list_managed_gguf_models()
        models = inventory.get("models") if isinstance(inventory, dict) else None
        selected = next(
            (
                item for item in models
                if isinstance(item, dict) and item.get("model_id") == model_id
            ),
            None,
        ) if isinstance(models, list) else None
        if selected is None:
            raise HTTPException(status_code=404, detail={"code": "MANAGED_MODEL_NOT_FOUND"})

        metadata = selected.get("metadata")
        model_metadata = selected.get("model_metadata")
        if not isinstance(metadata, dict):
            metadata = model_metadata if isinstance(model_metadata, dict) else {}
        if (
            selected.get("format") == "gguf"
            and (
                not isinstance(metadata.get("architecture"), str)
                or not metadata.get("architecture")
            )
            and isinstance(selected.get("path"), str)
        ):
            try:
                from agent.inference.gguf_parser import GGUFMetadataParser
                parsed = GGUFMetadataParser().parse(Path(selected["path"]))
                metadata = {
                    **metadata,
                    "architecture": parsed.architecture,
                    "model_name": parsed.model_name,
                    "context_length": parsed.context_length,
                    "block_count": parsed.block_count,
                    "embedding_length": parsed.embedding_length,
                    "tensor_count": parsed.tensor_count,
                    "metadata_kv_count": parsed.metadata_kv_count,
                    "file_type": parsed.file_type,
                    "tokenizer_model": parsed.tokenizer_model,
                }
            except (OSError, RuntimeError, ValueError):
                pass
        task = selected.get("task")
        if task is None:
            task = metadata.get("pipeline_tag")
        if not isinstance(task, str) or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", task):
            task = None
        model_context = {
            "model_id": model_id,
            "format": selected.get("format", "unknown"),
            "architecture": metadata.get("architecture") if isinstance(metadata, dict) else None,
            "task": task if isinstance(task, str) else None,
            "task_status": "identified" if isinstance(task, str) and task else "unknown",
            "source_kind": selected.get("source_kind", "managed_model_store"),
            "size_bytes": selected.get("size_bytes") if isinstance(selected.get("size_bytes"), int) else None,
            "metadata": {
                key: metadata[key]
                for key in (
                    "model_name",
                    "architecture",
                    "context_length",
                    "block_count",
                    "embedding_length",
                    "tensor_count",
                    "metadata_kv_count",
                    "file_type",
                    "tokenizer_model",
                )
                if key in metadata and isinstance(metadata[key], (str, int, float, bool))
            },
        }
        result = await RuntimeDiscoveryService().search(q, limit=limit)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_DISCOVERY_QUERY_INVALID"}) from exc
    except RuntimeDiscoveryError as exc:
        raise HTTPException(status_code=502, detail={"code": "RUNTIME_DISCOVERY_SOURCE_UNAVAILABLE"}) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_DISCOVERY_UNAVAILABLE"}) from exc

    return {
        "model_context": model_context,
        "results": list(result.results),
        "source_status": result.source_status,
        "installation_policy": {
            "discovery_is_read_only": True,
            "upstream_results_are_not_install_authorization": True,
            "install_requires_registered_adapter_and_signed_candidate": True,
        },
    }



@router.get("/releases/latest")
async def latest_runtime_release(
    repository: str = Query(min_length=3, max_length=201),
):
    """Inspect release metadata for an exact official runtime repository."""
    try:
        return await RuntimeDiscoveryService().latest_release(repository)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_DISCOVERY_REPOSITORY_INVALID"}) from exc
    except RuntimeDiscoveryError as exc:
        raise HTTPException(status_code=502, detail={"code": "RUNTIME_RELEASE_SOURCE_UNAVAILABLE"}) from exc
