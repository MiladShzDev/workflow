"""Local-only MLX-Gen image generation endpoints for ordinary Chat."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re

from fastapi import APIRouter, Depends, HTTPException, Request

from agent.inference.chat_asset_manager import ChatAssetManager
from agent.inference.image_generation_mlx import (
    MlxGenError,
    MlxGenImageGenerationAdapter,
)
from agent.inference.image_generation_provider_store import (
    ImageGenerationProviderStore,
    ImageGenerationProviderStoreError,
)
from agent.inference.local_image_folder import (
    ManagedFolderMlxGenImageGenerationAdapter,
    discover_local_image_folders,
)
from agent.inference.managed_storage import (
    ManagedInferenceStorage,
    ManagedInferenceStorageError,
)
from agent.inference.multimodal_capabilities import (
    CapabilityEvidence,
    CapabilityEvidenceState,
    CapabilityResolutionError,
    LocalModelCapabilityProfile,
    LocalModelRef,
    ManualCapabilitySelection,
    MultimodalCapabilityRegistry,
    MultimodalTask,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/image-generation",
    tags=["image-generation"],
    dependencies=[Depends(require_local_desktop_client)],
)


def _storage() -> ManagedInferenceStorage:
    try:
        return ManagedInferenceStorage.from_environment()
    except ManagedInferenceStorageError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc


def _adapter(request: Request) -> MlxGenImageGenerationAdapter:
    current = getattr(request.app.state, "image_generation_adapter", None)
    if isinstance(current, MlxGenImageGenerationAdapter):
        return current
    storage = _storage()
    current = ManagedFolderMlxGenImageGenerationAdapter(storage)
    request.app.state.image_generation_adapter = current
    return current


def _activation_key(model_id: str, runtime_fingerprint: str, model_fingerprint: str) -> str:
    return f"{model_id}:{runtime_fingerprint}:{model_fingerprint}"


def _asset_manager(request: Request) -> ChatAssetManager:
    current = getattr(request.app.state, "chat_asset_manager", None)
    if isinstance(current, ChatAssetManager):
        return current
    storage = _storage()
    current = ChatAssetManager(storage.app_state_root)
    request.app.state.chat_asset_manager = current
    from core.agent_container import container
    container.chat_asset_manager = current
    return current


def _progress_store(request: Request) -> dict[str, dict]:
    current = getattr(request.app.state, "image_generation_progress", None)
    if not isinstance(current, dict):
        current = {}
        request.app.state.image_generation_progress = current
    return current


def _update_image_progress(
    request: Request,
    request_id: str,
    conversation_id: str,
    *,
    event: dict | None = None,
    status: str = "running",
) -> None:
    store = _progress_store(request)
    entry = store.get(request_id, {
        "request_id": request_id,
        "conversation_id": conversation_id,
        "progress_percent": 0,
        "phase": "starting",
        "status": "running",
    })
    if entry.get("conversation_id") != conversation_id:
        return
    if isinstance(event, dict) and event.get("type") == "runtime":
        phase = event.get("phase")
        if isinstance(phase, str) and len(phase) <= 32:
            entry["phase"] = phase
        progress = event.get("progress")
        step = event.get("step")
        total_steps = event.get("total_steps")
        event_percent = None
        if isinstance(progress, (int, float)) and not isinstance(progress, bool):
            if 0.0 <= progress <= 1.0:
                event_percent = int(round(progress * 100))
        if (
            event_percent is None
            and isinstance(step, int)
            and not isinstance(step, bool)
            and step >= 0
            and isinstance(total_steps, int)
            and not isinstance(total_steps, bool)
            and total_steps > 0
        ):
            event_percent = int(round(step / total_steps * 100))
        if event_percent is not None:
            event_percent = max(0, min(99, event_percent))
            entry["progress_percent"] = max(entry["progress_percent"], event_percent)
        if isinstance(step, int) and not isinstance(step, bool) and step >= 0:
            entry["step"] = step
        if isinstance(total_steps, int) and not isinstance(total_steps, bool) and total_steps > 0:
            entry["total_steps"] = total_steps
    if status == "completed":
        entry["progress_percent"] = 100
        entry["phase"] = "complete"
    entry["status"] = status
    store[request_id] = entry
    while len(store) > 32:
        store.pop(next(iter(store)))


async def _await_with_disconnect(request: Request, operation):
    """Cancel the exact MLX subprocess task when the Desktop closes its request."""
    task = asyncio.create_task(operation)
    try:
        await asyncio.sleep(0)
        while not task.done():
            if await request.is_disconnected():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                raise HTTPException(
                    status_code=499,
                    detail={"code": "IMAGE_REQUEST_CANCELLED"},
                )
            await asyncio.wait({task}, timeout=0.2)
        return await task
    finally:
        if not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


def _raise_error(exc: MlxGenError) -> None:
    code = exc.code
    status = 422
    if code in {
        "IMAGE_RUNTIME_NOT_INSTALLED", "MODEL_STORE_NOT_READY",
        "IMAGE_RUNTIME_LAUNCH_FAILED", "IMAGE_RUNTIME_STORAGE_UNSAFE",
        "IMAGE_RUNTIME_VERSION_UNSUPPORTED", "IMAGE_RUNTIME_REQUIRES_APPLE_SILICON",
        "IMAGE_SYSTEM_PROFILE_UNAVAILABLE", "IMAGE_MODEL_RESOURCE_LIMIT_EXCEEDED",
        "IMAGE_DECODER_UNAVAILABLE", "METAL_NOT_VERIFIED",
    }:
        status = 503
    elif code in {
        "IMAGE_MODEL_NOT_DOWNLOADED", "IMAGE_MODEL_INTEGRITY_FAILED",
        "IMAGE_MODEL_PACKAGE_INVALID", "IMAGE_MODEL_ACTIVATION_STALE",
        "IMAGE_MODEL_FOLDER_UNSAFE", "IMAGE_MODEL_FOLDER_INCOMPLETE",
        "IMAGE_MODEL_FOLDER_INVALID", "IMAGE_MODEL_FOLDER_TOO_LARGE",
    }:
        status = 409
    elif code in {"ASSET_NOT_FOUND", "SOURCE_ASSET_NOT_FOUND", "SOURCE_ASSET_OWNERSHIP_MISMATCH"}:
        status = 404
    elif code in {"IMAGE_GENERATION_TIMED_OUT"}:
        status = 504
    elif code in {
        "IMAGE_GENERATION_OUTPUT_TOO_LARGE", "IMAGE_EDIT_OUTPUT_TOO_LARGE",
        "TRANSIENT_ASSET_ENTRY_QUOTA_EXCEEDED", "TRANSIENT_ASSET_BYTE_QUOTA_EXCEEDED",
    }:
        status = 413
    elif code in {
        "IMAGE_GENERATION_FAILED", "IMAGE_MODEL_CAPABILITY_PROBE_FAILED",
        "IMAGE_MODEL_CAPABILITY_PROBE_INVALID", "IMAGE_GENERATION_OUTPUT_MISSING",
        "IMAGE_GENERATION_OUTPUT_READ_FAILED", "IMAGE_EDIT_FAILED", "IMAGE_EDIT_OUTPUT_MISSING",
        "IMAGE_EDIT_OUTPUT_READ_FAILED",
    }:
        status = 502
    raise HTTPException(status_code=status, detail={"code": code}) from exc


@router.get("/progress/{request_id}")
async def get_image_generation_progress(
    request_id: str,
    request: Request,
    conversation_id: str,
):
    if not request_id or len(request_id) > 128 or not conversation_id or len(conversation_id) > 128:
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_PROGRESS_REQUEST"})
    entry = _progress_store(request).get(request_id)
    if not isinstance(entry, dict) or entry.get("conversation_id") != conversation_id:
        raise HTTPException(status_code=404, detail={"code": "IMAGE_PROGRESS_NOT_FOUND"})
    return {
        "request_id": entry["request_id"],
        "progress_percent": entry["progress_percent"],
        "phase": entry["phase"],
        "status": entry["status"],
        **({"step": entry["step"]} if isinstance(entry.get("step"), int) else {}),
        **({"total_steps": entry["total_steps"]} if isinstance(entry.get("total_steps"), int) else {}),
    }


@router.get("/models")
async def list_downloaded_image_models(request: Request):
    """List completed MLX image packages with typed Provider lifecycle metadata."""
    storage = _storage()
    root = storage.model_root
    if root.is_symlink() or not root.is_dir():
        return {"models": [], "runtime_id": MlxGenImageGenerationAdapter.RUNTIME_ID}
    models = []
    for folder in sorted(root.iterdir(), key=lambda item: item.name.lower()):
        try:
            if folder.is_symlink() or not folder.is_dir():
                continue
            resolved = folder.resolve(strict=True)
            if resolved.parent != root:
                continue
            marker = resolved / ".myagent-package-complete.json"
            if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 1024 * 1024:
                continue
            manifest = json.loads(marker.read_text("utf-8"))
            if (
                not isinstance(manifest, dict)
                or manifest.get("package_type") != "mlx_image"
                or manifest.get("status") != "downloaded_and_digest_verified"
                or not isinstance(manifest.get("files"), list)
            ):
                continue
            size = sum(
                entry.get("size_bytes", 0) for entry in manifest["files"]
                if isinstance(entry, dict) and type(entry.get("size_bytes")) is int
            )
            model_id = hashlib.sha256(
                f"{manifest.get('repo_id')}@{manifest.get('revision')}".encode()
            ).hexdigest()[:32]
            models.append({
                "model_id": model_id,
                "repo_id": manifest.get("repo_id"),
                "revision": manifest.get("revision"),
                "path": str(resolved),
                "display_name": str(manifest.get("repo_id") or folder.name).split("/")[-1],
                "artifact_type": "mlx_image",
                "source_kind": "managed_model_store",
                "size_bytes": size,
                "downloaded": True,
                "activated": False,
                "generation_enabled": False,
                "runtime_id": MlxGenImageGenerationAdapter.RUNTIME_ID,
            })
        except (OSError, RuntimeError, ValueError, TypeError, json.JSONDecodeError):
            continue
    models.extend(discover_local_image_folders(root))
    # Inventory discovery is read-only. Adding an image model as a Provider
    # requires an explicit user action in Desktop.
    from agent.inference.local_model_provider_sync import annotate_managed_models

    annotate_managed_models(models)
    try:
        image_providers = ImageGenerationProviderStore(storage.app_state_root).list()
    except ImageGenerationProviderStoreError:
        image_providers = []
    activations = getattr(request.app.state, "image_generation_activations", None)
    activation_values = activations.values() if isinstance(activations, dict) else ()
    for model in models:
        provider = next((
            item for item in image_providers
            if item["model_id"] == model.get("model_id")
            and item["repo_id"] == model.get("repo_id")
            and item["revision"] == model.get("revision")
        ), None)
        activation = next((
            item for item in activation_values
            if isinstance(item, dict)
            and item.get("model_id") == model.get("model_id")
            and item.get("repo_id") == model.get("repo_id")
            and item.get("revision") == model.get("revision")
        ), None)
        fingerprints_match = (
            isinstance(provider, dict)
            and isinstance(activation, dict)
            and provider["runtime_fingerprint"] == activation.get("runtime_fingerprint")
            and provider["model_fingerprint"] == activation.get("model_fingerprint")
        )
        capability_state = (
            activation.get("capability_state", "stale")
            if isinstance(activation, dict) else "unverified"
        )
        capability_verified = False
        registry = getattr(request.app.state, "multimodal_capability_registry", None)
        if (
            fingerprints_match
            and capability_state == "verified"
            and isinstance(registry, MultimodalCapabilityRegistry)
        ):
            try:
                registry.resolve(ManualCapabilitySelection(
                    LocalModelRef(
                        runtime_id=provider["runtime_id"],
                        model_id=provider["model_id"],
                        runtime_fingerprint=provider["runtime_fingerprint"],
                        model_fingerprint=provider["model_fingerprint"],
                    ),
                    MultimodalTask.IMAGE_GENERATION,
                ))
                capability_verified = True
            except (CapabilityResolutionError, ValueError):
                capability_verified = False
        model["provider_id"] = provider["provider_id"] if provider else None
        model["provider_enabled"] = bool(
            provider and provider["enabled"] and capability_verified
        )
        model["provider_binding_state"] = (
            "verified" if capability_verified
            else "stale" if provider else "not_added"
        )
        model["capability_state"] = capability_state
    return {"models": models, "runtime_id": MlxGenImageGenerationAdapter.RUNTIME_ID}


def _provider_store() -> ImageGenerationProviderStore:
    storage = _storage()
    try:
        return ImageGenerationProviderStore(storage.app_state_root)
    except ImageGenerationProviderStoreError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc)}) from exc


def _image_provider_id(model_id: str, revision: str) -> str:
    digest = hashlib.sha256(f"mlxgen_mlx:{model_id}:{revision}".encode()).hexdigest()[:24]
    return f"mlxgen-image-{digest}"


def _assert_image_provider_execution_allowed(
    activation: dict, *, allow_initial_probe: bool,
) -> None:
    try:
        providers = _provider_store().list()
    except ImageGenerationProviderStoreError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc)}) from exc
    provider = next((
        item for item in providers
        if item["model_id"] == activation.get("model_id")
        and item["repo_id"] == activation.get("repo_id")
        and item["revision"] == activation.get("revision")
    ), None)
    if provider is None:
        return
    if (
        provider["runtime_fingerprint"] != activation.get("runtime_fingerprint")
        or provider["model_fingerprint"] != activation.get("model_fingerprint")
    ):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_PROVIDER_FINGERPRINT_MISMATCH"})
    if provider["enabled"]:
        return
    if allow_initial_probe and activation.get("capability_state") == "declared":
        return
    raise HTTPException(status_code=409, detail={"code": "IMAGE_PROVIDER_DISABLED"})


@router.get("/providers")
async def list_image_generation_providers(request: Request):
    try:
        providers = _provider_store().list()
        activations = getattr(request.app.state, "image_generation_activations", None)
        registry = getattr(request.app.state, "multimodal_capability_registry", None)
        for provider in providers:
            activation = activations.get(_activation_key(
                provider["model_id"],
                provider["runtime_fingerprint"],
                provider["model_fingerprint"],
            )) if isinstance(activations, dict) else None
            verified = (
                isinstance(activation, dict)
                and activation.get("capability_state") == "verified"
                and activation.get("runtime_fingerprint") == provider["runtime_fingerprint"]
                and activation.get("model_fingerprint") == provider["model_fingerprint"]
            )
            if verified and isinstance(registry, MultimodalCapabilityRegistry):
                model_ref = LocalModelRef(
                    runtime_id=provider["runtime_id"],
                    model_id=provider["model_id"],
                    runtime_fingerprint=provider["runtime_fingerprint"],
                    model_fingerprint=provider["model_fingerprint"],
                )
                try:
                    registry.resolve(
                        ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_GENERATION)
                    )
                except CapabilityResolutionError:
                    verified = False
            else:
                verified = False
            provider["runtime_verified"] = verified
            provider["capability_state"] = (
                activation.get("capability_state", "stale")
                if isinstance(activation, dict) else "unverified"
            )
        return {"providers": providers}
    except ImageGenerationProviderStoreError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc)}) from exc


@router.post("/providers", status_code=201)
async def add_image_generation_provider(payload: dict, request: Request):
    if (
        not isinstance(payload, dict)
        or set(payload) != {"model_id", "repo_id", "revision"}
        or any(not isinstance(payload.get(key), str) or not payload[key].strip()
               for key in ("model_id", "repo_id", "revision"))
        or not re.fullmatch(r"[0-9a-f]{40}", payload["revision"])
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_PROVIDER_REQUEST"})
    inventory = await list_downloaded_image_models(request)
    model = next((
        item for item in inventory["models"]
        if item.get("model_id") == payload["model_id"]
        and item.get("repo_id") == payload["repo_id"]
        and item.get("revision") == payload["revision"]
    ), None)
    if model is None:
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_NOT_DOWNLOADED"})
    activations = getattr(request.app.state, "image_generation_activations", None)
    activation = next((
        item for item in (activations.values() if isinstance(activations, dict) else ())
        if isinstance(item, dict)
        and item.get("model_id") == model.get("model_id")
        and item.get("repo_id") == model.get("repo_id")
        and item.get("revision") == model.get("revision")
    ), None)
    if not isinstance(activation, dict):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_REQUIRED"})
    fingerprints = (activation.get("runtime_fingerprint"), activation.get("model_fingerprint"))
    if (
        activation.get("runtime_id") != MlxGenImageGenerationAdapter.RUNTIME_ID
        or any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
               for value in fingerprints)
        or activation.get("capability_state") not in {"declared", "verified"}
    ):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_STALE"})
    record = {
        "provider_id": _image_provider_id(model["model_id"], model["revision"]),
        "display_name": model.get("display_name") or model["repo_id"].split("/")[-1],
        "runtime_id": MlxGenImageGenerationAdapter.RUNTIME_ID,
        "model_id": model["model_id"],
        "repo_id": model["repo_id"],
        "revision": model["revision"],
        "runtime_fingerprint": fingerprints[0],
        "model_fingerprint": fingerprints[1],
        "enabled": False,
    }
    try:
        return {"provider": _provider_store().add(record)}
    except ImageGenerationProviderStoreError as exc:
        status = 409 if str(exc) == "image_provider_already_exists" else 503
        raise HTTPException(status_code=status, detail={"code": str(exc)}) from exc


@router.patch("/providers/{provider_id}")
async def set_image_generation_provider_enabled(
    provider_id: str, payload: dict, request: Request,
):
    if not isinstance(payload, dict) or set(payload) != {"enabled"} or type(payload["enabled"]) is not bool:
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_PROVIDER_UPDATE"})
    store = _provider_store()
    try:
        current = next((item for item in store.list() if item["provider_id"] == provider_id), None)
        if current is None:
            raise HTTPException(status_code=404, detail={"code": "IMAGE_PROVIDER_NOT_FOUND"})
        if payload["enabled"]:
            activations = getattr(request.app.state, "image_generation_activations", None)
            activation = activations.get(_activation_key(
                current["model_id"], current["runtime_fingerprint"], current["model_fingerprint"],
            )) if isinstance(activations, dict) else None
            registry = getattr(request.app.state, "multimodal_capability_registry", None)
            if not isinstance(activation, dict) or activation.get("capability_state") != "verified":
                raise HTTPException(status_code=409, detail={"code": "IMAGE_CAPABILITY_NOT_VERIFIED"})
            if not isinstance(registry, MultimodalCapabilityRegistry):
                raise HTTPException(status_code=409, detail={"code": "IMAGE_CAPABILITY_EVIDENCE_MISSING"})
            model_ref = LocalModelRef(
                runtime_id=current["runtime_id"],
                model_id=current["model_id"],
                runtime_fingerprint=current["runtime_fingerprint"],
                model_fingerprint=current["model_fingerprint"],
            )
            try:
                registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_GENERATION))
            except CapabilityResolutionError as exc:
                raise HTTPException(status_code=409, detail={"code": "IMAGE_CAPABILITY_EVIDENCE_MISSING"}) from exc
        return {"provider": store.set_enabled(provider_id, payload["enabled"])}
    except ImageGenerationProviderStoreError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc)}) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={"code": "IMAGE_PROVIDER_NOT_FOUND"}) from exc


@router.delete("/providers/{provider_id}", status_code=204)
async def remove_image_generation_provider(provider_id: str, request: Request):
    try:
        if not _provider_store().remove(provider_id):
            raise HTTPException(status_code=404, detail={"code": "IMAGE_PROVIDER_NOT_FOUND"})
    except ImageGenerationProviderStoreError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc)}) from exc


@router.post("/activate")
async def activate_image_model(payload: dict, request: Request):
    if (
        not isinstance(payload, dict)
        or set(payload) != {"repo_id", "revision"}
        or not isinstance(payload.get("repo_id"), str)
        or not isinstance(payload.get("revision"), str)
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_MODEL_ACTIVATION"})
    try:
        activation = await _await_with_disconnect(
            request,
            _adapter(request).activate(payload["repo_id"], payload["revision"]),
        )
    except MlxGenError as exc:
        _raise_error(exc)
    activations = getattr(request.app.state, "image_generation_activations", None)
    if not isinstance(activations, dict):
        activations = {}
        request.app.state.image_generation_activations = activations
    activations[_activation_key(
        activation["model_id"], activation["runtime_fingerprint"], activation["model_fingerprint"],
    )] = activation
    return {"activation": activation, "generation_enabled": False, "capability_state": "declared", "model_loaded": False}


@router.post("/generate")
async def generate_image(payload: dict, request: Request):
    allowed = {
        "model_id", "runtime_fingerprint", "model_fingerprint", "prompt",
        "request_id", "conversation_id", "width", "height", "seed",
    }
    required = {
        "model_id", "runtime_fingerprint", "model_fingerprint", "prompt",
        "request_id", "conversation_id",
    }
    if (
        not isinstance(payload, dict)
        or set(payload) - allowed
        or not required.issubset(payload)
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_GENERATION_REQUEST"})
    if any(
        not isinstance(payload.get(key), str)
        or not payload[key].strip()
        or len(payload[key]) > 128
        for key in ("request_id", "conversation_id")
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_GENERATION_REQUEST"})
    activations = getattr(request.app.state, "image_generation_activations", None)
    if not isinstance(activations, dict):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_SELECTION_REQUIRED"})
    activation = activations.get(_activation_key(
        payload["model_id"], payload["runtime_fingerprint"], payload["model_fingerprint"],
    ))
    if not isinstance(activation, dict):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_STALE"})
    _assert_image_provider_execution_allowed(activation, allow_initial_probe=True)
    registry = getattr(request.app.state, "multimodal_capability_registry", None)
    if not isinstance(registry, MultimodalCapabilityRegistry):
        registry = MultimodalCapabilityRegistry()
        request.app.state.multimodal_capability_registry = registry
    model_ref = LocalModelRef(
        runtime_id=activation["runtime_id"],
        model_id=activation["model_id"],
        runtime_fingerprint=activation["runtime_fingerprint"],
        model_fingerprint=activation["model_fingerprint"],
    )
    if activation.get("capability_state") == "verified":
        try:
            registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_GENERATION))
        except CapabilityResolutionError as exc:
            raise HTTPException(status_code=409, detail={"code": "IMAGE_CAPABILITY_EVIDENCE_MISSING"}) from exc
    elif activation.get("capability_state") != "declared":
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_STALE"})
    _update_image_progress(request, payload["request_id"], payload["conversation_id"])
    try:
        result = await _await_with_disconnect(
            request,
            _adapter(request).generate(
                activation=activation,
                prompt=payload["prompt"],
                request_id=payload["request_id"],
                conversation_id=payload["conversation_id"],
                asset_manager=_asset_manager(request),
                width=payload.get("width", 1024),
                height=payload.get("height", 1024),
                seed=payload.get("seed"),
                on_progress=lambda event: _update_image_progress(
                    request, payload["request_id"], payload["conversation_id"], event=event,
                ),
            ),
        )
        if activation.get("capability_state") == "declared":
            try:
                registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_GENERATION))
            except CapabilityResolutionError:
                evidence_id = "generation:" + activation["runtime_fingerprint"] + ":" + activation["model_fingerprint"]
                try:
                    registry.register(LocalModelCapabilityProfile(
                        model_ref,
                        (CapabilityEvidence(
                            MultimodalTask.IMAGE_GENERATION,
                            CapabilityEvidenceState.VERIFIED,
                            "successful_local_generation",
                            evidence_id,
                        ),),
                    ))
                except ValueError:
                    # A concurrent first generation may have registered the
                    # same exact artifact while this request was finishing.
                    registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_GENERATION))
            activation["capability_state"] = "verified"
        result["capability_state"] = activation["capability_state"]
        result["generation_enabled"] = True
        _update_image_progress(
            request, payload["request_id"], payload["conversation_id"], status="completed",
        )
        return result
    except MlxGenError as exc:
        _update_image_progress(request, payload["request_id"], payload["conversation_id"], status="failed")
        _raise_error(exc)
    except HTTPException as exc:
        _update_image_progress(
            request, payload["request_id"], payload["conversation_id"],
            status="cancelled" if exc.status_code == 499 else "failed",
        )
        raise
    except Exception:
        _update_image_progress(request, payload["request_id"], payload["conversation_id"], status="failed")
        raise

@router.post("/edit")
async def edit_image(payload: dict, request: Request):
    allowed = {
        "model_id", "runtime_fingerprint", "model_fingerprint", "prompt",
        "request_id", "conversation_id", "source_asset_id", "mode",
        "mask_asset_id", "image_strength", "seed",
    }
    required = {
        "model_id", "runtime_fingerprint", "model_fingerprint", "prompt",
        "request_id", "conversation_id", "source_asset_id", "mode",
    }
    if not isinstance(payload, dict) or set(payload) - allowed or not required.issubset(payload):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_EDIT_REQUEST"})
    for key in (
        "model_id", "runtime_fingerprint", "model_fingerprint", "prompt",
        "request_id", "conversation_id", "source_asset_id", "mode",
    ):
        if not isinstance(payload.get(key), str):
            raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_EDIT_REQUEST"})
    if any(
        not payload[key].strip() or len(payload[key]) > 128
        for key in ("request_id", "conversation_id")
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_IMAGE_EDIT_REQUEST"})
    activations = getattr(request.app.state, "image_generation_activations", None)
    if not isinstance(activations, dict):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_SELECTION_REQUIRED"})
    activation = activations.get(_activation_key(
        payload["model_id"], payload["runtime_fingerprint"], payload["model_fingerprint"],
    ))
    if not isinstance(activation, dict):
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_STALE"})
    _assert_image_provider_execution_allowed(activation, allow_initial_probe=False)
    model_ref = LocalModelRef(
        runtime_id=activation["runtime_id"],
        model_id=activation["model_id"],
        runtime_fingerprint=activation["runtime_fingerprint"],
        model_fingerprint=activation["model_fingerprint"],
    )
    registry = getattr(request.app.state, "multimodal_capability_registry", None)
    if not isinstance(registry, MultimodalCapabilityRegistry):
        registry = MultimodalCapabilityRegistry()
        request.app.state.multimodal_capability_registry = registry
    if activation.get("image_editing_state") == "verified":
        try:
            registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_EDITING))
        except CapabilityResolutionError as exc:
            raise HTTPException(status_code=409, detail={"code": "IMAGE_EDITING_EVIDENCE_MISSING"}) from exc
    elif activation.get("image_editing_state", "declared") != "declared":
        raise HTTPException(status_code=409, detail={"code": "IMAGE_MODEL_ACTIVATION_STALE"})
    _update_image_progress(request, payload["request_id"], payload["conversation_id"])
    try:
        result = await _await_with_disconnect(
            request,
            _adapter(request).edit(
                activation=activation,
                source_asset_id=payload["source_asset_id"],
                prompt=payload["prompt"],
                mode=payload["mode"],
                request_id=payload["request_id"],
                conversation_id=payload["conversation_id"],
                asset_manager=_asset_manager(request),
                mask_asset_id=payload.get("mask_asset_id"),
                image_strength=payload.get("image_strength"),
                seed=payload.get("seed"),
                on_progress=lambda event: _update_image_progress(
                    request, payload["request_id"], payload["conversation_id"], event=event,
                ),
            ),
        )
        if activation.get("image_editing_state", "declared") == "declared":
            evidence_id = "image-edit:" + activation["runtime_fingerprint"] + ":" + activation["model_fingerprint"]
            try:
                registry.register(LocalModelCapabilityProfile(
                    model_ref,
                    (CapabilityEvidence(
                        MultimodalTask.IMAGE_EDITING,
                        CapabilityEvidenceState.VERIFIED,
                        "successful_local_image_edit",
                        evidence_id,
                    ),),
                ))
            except ValueError:
                registry.resolve(ManualCapabilitySelection(model_ref, MultimodalTask.IMAGE_EDITING))
            activation["image_editing_state"] = "verified"
        result["capability_state"] = activation["image_editing_state"]
        result["generation_enabled"] = True
        _update_image_progress(
            request, payload["request_id"], payload["conversation_id"], status="completed",
        )
        return result
    except MlxGenError as exc:
        _update_image_progress(request, payload["request_id"], payload["conversation_id"], status="failed")
        _raise_error(exc)
    except HTTPException as exc:
        _update_image_progress(
            request, payload["request_id"], payload["conversation_id"],
            status="cancelled" if exc.status_code == 499 else "failed",
        )
        raise
    except Exception:
        _update_image_progress(request, payload["request_id"], payload["conversation_id"], status="failed")
        raise

