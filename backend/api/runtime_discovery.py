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
    source_kind: str | None = Query(default=None, max_length=32),
    revision: str | None = Query(default=None, max_length=64),
    artifact_id: str | None = Query(default=None, max_length=512),
    task: str | None = Query(default=None, max_length=128),
    limit: int = Query(default=20, ge=1, le=20),
):
    """Search Runtime sources for one exact, current source-aware model identity."""
    if model_id.strip() != model_id or not re.fullmatch(r"[^\\x00-\\x1f]{1,512}", model_id):
        raise HTTPException(status_code=422, detail={"code": "MODEL_ID_INVALID"})
    if source_kind is not None and source_kind not in {"hugging_face", "ollama", "local_file"}:
        raise HTTPException(status_code=422, detail={"code": "MODEL_SOURCE_KIND_INVALID"})
    if revision is not None and (
        revision.strip() != revision or not re.fullmatch(r"[A-Za-z0-9:_-]{1,64}", revision)
    ):
        raise HTTPException(status_code=422, detail={"code": "MODEL_REVISION_INVALID"})
    if artifact_id is not None and (
        artifact_id.strip() != artifact_id
        or artifact_id.startswith("/")
        or "\\\\" in artifact_id
        or any(part in {"", ".", ".."} for part in artifact_id.split("/"))
    ):
        raise HTTPException(status_code=422, detail={"code": "MODEL_ARTIFACT_ID_INVALID"})
    if task is not None and (
        task.strip() != task or not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", task)
    ):
        raise HTTPException(status_code=422, detail={"code": "MODEL_TASK_INVALID"})

    try:
        from api.native_inference import list_unified_model_inventory

        inventory = await list_unified_model_inventory()
        models = inventory.get("models") if isinstance(inventory, dict) else None
        providers = inventory.get("providers") if isinstance(inventory, dict) else None
        if source_kind == "ollama":
            ollama_status = providers.get("ollama") if isinstance(providers, dict) else None
            if isinstance(ollama_status, dict) and ollama_status.get("status") == "unavailable":
                raise HTTPException(
                    status_code=503,
                    detail={"code": "OLLAMA_DISCOVERY_UNAVAILABLE"},
                )

        matches = []
        if isinstance(models, list):
            for item in models:
                if not isinstance(item, dict):
                    continue
                source = item.get("source")
                if not isinstance(source, dict):
                    continue
                if source_kind is not None and source.get("kind") != source_kind:
                    continue
                if source.get("model_id") != model_id:
                    continue
                if revision is not None and source.get("revision") != revision:
                    continue
                if artifact_id is not None and source.get("artifact_id") != artifact_id:
                    continue
                matches.append(item)

        if not matches:
            raise HTTPException(status_code=404, detail={"code": "MODEL_REFERENCE_STALE_OR_NOT_FOUND"})
        if len(matches) != 1:
            raise HTTPException(status_code=409, detail={"code": "MODEL_REFERENCE_AMBIGUOUS"})

        selected = matches[0]
        source = selected["source"]
        model = selected.get("model")
        model = model if isinstance(model, dict) else {}
        inspection = selected.get("inspection")
        inspection = inspection if isinstance(inspection, dict) else {}
        metadata = selected.get("metadata")
        metadata = metadata if isinstance(metadata, dict) else {}
        selected_task = model.get("task")
        if task is not None and selected_task != task:
            raise HTTPException(status_code=409, detail={"code": "MODEL_TASK_MISMATCH"})

        architecture = model.get("architecture")
        artifact = selected.get("storage")
        artifact = artifact.get("artifact") if isinstance(artifact, dict) else None
        artifact = artifact if isinstance(artifact, dict) else {}
        artifact_path = artifact.get("path")
        model_format = model.get("format")
        if (
            source.get("kind") in {"hugging_face", "local_file"}
            and model_format == "gguf"
            and not isinstance(architecture, str)
            and isinstance(artifact_path, str)
        ):
            try:
                from agent.inference.gguf_parser import GGUFMetadataParser
                parsed = GGUFMetadataParser().parse(Path(artifact_path))
                architecture = parsed.architecture
                metadata = {
                    **metadata,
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

        model_context = {
            "inventory_id": selected.get("inventory_id"),
            "model_id": source.get("model_id"),
            "source_kind": source.get("kind"),
            "revision": source.get("revision"),
            "artifact_id": source.get("artifact_id"),
            "format": model_format if isinstance(model_format, str) else "unknown",
            "architecture": architecture if isinstance(architecture, str) else None,
            "task": selected_task if isinstance(selected_task, str) else None,
            "task_status": "identified" if isinstance(selected_task, str) and selected_task else "unknown",
            "inspection": inspection,
            "size_bytes": model.get("size_bytes") if isinstance(model.get("size_bytes"), int) else None,
            "metadata": {
                key: value
                for key, value in metadata.items()
                if isinstance(value, (str, int, float, bool))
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


@router.post("/install")
async def install_official_runtime(payload: dict):
    """Install one explicitly consented Homebrew-core runtime on macOS."""
    from agent.inference.runtime_source_install import (
        OfficialRuntimeSourceInstaller,
        OfficialRuntimeSourceInstallError,
    )

    if (
        not isinstance(payload, dict)
        or set(payload) != {"runtime_id", "consent_granted"}
        or payload.get("consent_granted") is not True
        or not isinstance(payload.get("runtime_id"), str)
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_SOURCE_INSTALL_REQUEST"})
    try:
        return await OfficialRuntimeSourceInstaller().install(payload["runtime_id"])
    except OfficialRuntimeSourceInstallError as exc:
        code = str(exc)
        status = 400 if code in {
            "runtime_source_install_consent_required",
            "runtime_source_not_allowlisted",
            "runtime_source_platform_unsupported",
        } else 409 if code == "runtime_source_already_installed" else 503
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
