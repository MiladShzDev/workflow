"""Authenticated, read-only Universal Runtime Discovery API."""
from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query

from agent.inference.runtime import RuntimeRegistry
from agent.inference.runtime_discovery import (
    RuntimeDiscoveryError,
    RuntimeDiscoveryService,
)
from api.local_client_auth import require_local_desktop_client
from api.native_inference_dependencies import get_native_runtime_registry

# Which engines may run which model format. The Desktop never decides this itself.
_FORMAT_ENGINES: dict[str, list[str]] = {
    "gguf": ["bundled:llama.cpp-cli", "homebrew:llama.cpp"],
    "ollama": ["homebrew:ollama"],
}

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



@router.get("/engines")
async def installed_engines(
    registry: RuntimeRegistry = Depends(get_native_runtime_registry),  # noqa: B008
):
    """Report which inference engines are actually present and healthy.

    Read-only: nothing is installed, started, registered or activated.
    """
    from agent.inference.system_engines import detect_system_engines

    bundled: dict = {
        "runtime_id": "bundled:llama.cpp-cli",
        "name": "llama.cpp (bundled)",
        "source": "bundled",
        "installation_scope": "application",
        "installed": registry.executable_path is not None,
        "version": None,
        "inference_adapter_available": True,
        "ready": False,
        "ready_reason": "not_installed",
    }
    if registry.executable_path is not None:
        try:
            from api.native_inference import _verify_bundled_runtime

            verification = _verify_bundled_runtime(registry)
            bundled["ready"] = bool(verification.verified)
            bundled["ready_reason"] = (
                "ready" if verification.verified else str(verification.reason_code)
            )
        except Exception:  # noqa: BLE001 - verification problems are reported as not ready.
            bundled["ready_reason"] = "verification_unavailable"
    try:
        system = await detect_system_engines()
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail={"code": "ENGINE_DETECTION_UNAVAILABLE"}
        ) from exc
    return {
        "engines": [bundled, *system],
        "format_engines": _FORMAT_ENGINES,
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
        result = await OfficialRuntimeSourceInstaller().install(payload["runtime_id"])
        # Report what is really on disk after the package manager finished. This is
        # diagnostic only: it never registers, activates or marks the engine ready
        # for a model, and a probe failure does not hide a completed installation.
        try:
            from agent.inference.system_engines import detect_system_engine

            result["detection"] = await detect_system_engine(payload["runtime_id"])
        except Exception:  # noqa: BLE001 - diagnostic only; must not hide a completed installation.
            result["detection"] = None
        return result
    except OfficialRuntimeSourceInstallError as exc:
        code = str(exc)
        status = 400 if code in {
            "runtime_source_install_consent_required",
            "runtime_source_not_allowlisted",
            "runtime_source_platform_unsupported",
        } else 409 if code == "runtime_source_already_installed" else 503
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
