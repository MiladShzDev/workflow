"""Local-only registration of video-generation Providers.

Registration does not execute a model; video generation from Chat is a
separate, not yet implemented slice.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, StrictBool, StrictStr

from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.runtime_registry import (
    ManagedRuntimeRegistry,
    ManagedRuntimeRegistryError,
)
from agent.inference.video_generation_providers import (
    COMPONENT_DIRECTORY,
    RUNTIME_ID,
    VideoGenerationProviderError,
    VideoGenerationProviderStore,
    find_components,
    is_supported_video_model,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/video-generation",
    tags=["video-generation"],
    dependencies=[Depends(require_local_desktop_client)],
)


class AddVideoProviderPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    model_id: StrictStr


class EnableVideoProviderPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    enabled: StrictBool


def _error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


def _storage() -> ManagedInferenceStorage:
    try:
        return ManagedInferenceStorage.from_environment()
    except ManagedInferenceStorageError as exc:
        raise _error(503, str(exc).upper(), "Local AI storage is not available.") from exc


def _store(storage: ManagedInferenceStorage) -> VideoGenerationProviderStore:
    try:
        return VideoGenerationProviderStore(storage.app_state_root)
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Video Provider registry is not available.") from exc


def _engine_installed(storage: ManagedInferenceStorage) -> bool:
    try:
        records = ManagedRuntimeRegistry(storage.app_state_root).list()
    except ManagedRuntimeRegistryError:
        return False
    return any(record.runtime_id == RUNTIME_ID for record in records)


async def _inventory_models() -> list[dict]:
    from api.native_inference import list_managed_gguf_models

    return list((await list_managed_gguf_models()).get("models", []))


@router.get("/providers")
async def list_video_providers():
    storage = _storage()
    try:
        providers = _store(storage).list()
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Video Provider registry is invalid.") from exc
    ready = _engine_installed(storage) and all(find_components(storage.model_root).values())
    return {"providers": [{**item, "components_ready": ready} for item in providers]}


@router.post("/providers", status_code=201)
async def add_video_provider(payload: AddVideoProviderPayload):
    storage = _storage()
    model = next(
        (
            item for item in await _inventory_models()
            if item.get("model_id") == payload.model_id
            and "video-generation" in item.get("detected_capabilities", [])
        ),
        None,
    )
    if model is None:
        raise _error(404, "VIDEO_MODEL_NOT_FOUND", "This video model is not in the local inventory.")
    if not is_supported_video_model(payload.model_id):
        raise _error(409, "VIDEO_MODEL_UNSUPPORTED", "Only Wan 2.2 TI2V GGUF models are supported.")
    if not _engine_installed(storage):
        raise _error(
            409, "VIDEO_ENGINE_NOT_INSTALLED",
            "Install the stable-diffusion.cpp engine first (Bundled inference engines).",
        )
    components = find_components(storage.model_root)
    missing = [name for name, path in components.items() if path is None]
    if missing:
        folder = storage.model_root / COMPONENT_DIRECTORY
        try:
            folder.mkdir(exist_ok=True)
        except OSError as exc:
            raise _error(503, "VIDEO_COMPONENT_FOLDER_UNAVAILABLE",
                         "The video component folder could not be created.") from exc
        raise _error(
            409, "VIDEO_COMPONENTS_MISSING",
            f"Missing files: {', '.join(missing)}. Copy wan2.2_vae.safetensors and "
            f"the umt5-xxl encoder into: {folder}",
        )
    try:
        return _store(storage).add(
            payload.model_id, payload.model_id.rsplit(":", 1)[-1].removesuffix(".gguf"),
        )
    except VideoGenerationProviderError as exc:
        raise _error(503, str(exc).upper(), "Could not save the video Provider.") from exc


@router.patch("/providers/{provider_id}")
async def set_video_provider_enabled(provider_id: str, payload: EnableVideoProviderPayload):
    provider = _store(_storage()).set_enabled(provider_id, payload.enabled)
    if provider is None:
        raise _error(404, "VIDEO_PROVIDER_NOT_FOUND", "Video Provider not found.")
    return provider


@router.delete("/providers/{provider_id}", status_code=204)
async def remove_video_provider(provider_id: str):
    if not _store(_storage()).remove(provider_id):
        raise _error(404, "VIDEO_PROVIDER_NOT_FOUND", "Video Provider not found.")
    return Response(status_code=204)
