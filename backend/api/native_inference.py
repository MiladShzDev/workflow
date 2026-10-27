"""Read-only status and local-model discovery for native inference."""
import platform
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request as URLRequest, build_opener

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from agent.inference.models import ModelFormat, ModelInspection
from agent.inference.ollama_discovery import OllamaDiscoveryError, OllamaDiscoveryService
from agent.inference.runtime import RuntimeRegistry
from agent.inference.system_profiler import SystemProfiler
from api.native_inference_dependencies import get_native_runtime_registry

router = APIRouter(prefix="/api/v1/native-inference", tags=["native-inference"])


def _validate_runtime_content_length(value: str | None, expected_bytes: int) -> None:
    """Reject malformed or contradictory HTTP length metadata before writing bytes."""
    if value is None:
        return
    # Content-Length is an unsigned decimal integer; int() alone accepts signs
    # and whitespace that are not valid header syntax for this contract.
    if not value or not value.isascii() or not value.isdecimal():
        raise RuntimeError("runtime_artifact_content_length_invalid")
    if int(value) != expected_bytes:
        raise RuntimeError("runtime_artifact_size_mismatch")


class _NoRuntimeRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _download_runtime_artifact_to_file(
    item,
    max_bytes: int,
    destination: Path,
    checkpoint,
    allowed_hosts,
    opener=None,
) -> None:
    """Stream one allowlisted HTTPS artifact, removing incomplete output on every failure."""
    if opener is None:
        opener = build_opener(_NoRuntimeRedirects())
    parsed = urlsplit(item.artifact_url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.hostname.lower() not in allowed_hosts
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
        or parsed.port not in (None, 443)
        or max_bytes < 1
    ):
        raise ValueError("runtime_artifact_url_or_size_rejected")
    req = URLRequest(
        item.artifact_url,
        headers={"User-Agent": "MyAgent-Runtime-Installer/1", "Accept": "application/octet-stream"},
        method="GET",
    )
    try:
        response = opener.open(req, timeout=60)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        destination.unlink(missing_ok=True)
        raise RuntimeError("runtime_artifact_download_failed") from exc
    try:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError("runtime_artifact_http_rejected")
        if response.geturl() != item.artifact_url:
            raise RuntimeError("runtime_artifact_redirect_rejected")
        _validate_runtime_content_length(response.headers.get("Content-Length"), max_bytes)
        total = 0
        with destination.open("xb") as output:
            while True:
                checkpoint()
                chunk = response.read(min(1024 * 1024, max_bytes - total + 1))
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise RuntimeError("runtime_artifact_size_mismatch")
                output.write(chunk)
                checkpoint()
        if total != max_bytes:
            raise RuntimeError("runtime_artifact_size_mismatch")
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    finally:
        response.close()


def _runtime_target_rejection_reasons(target, package) -> list[str]:
    """Explain exact host-target mismatches for a package from a trusted manifest."""
    if target is None:
        return ["device_target_unavailable"]
    reasons = []
    for field, reason_code in (
        ("os_name", "operating_system_mismatch"),
        ("architecture", "cpu_architecture_mismatch"),
        ("backend", "execution_backend_unavailable"),
        ("abi", "runtime_abi_mismatch"),
    ):
        if getattr(package, field, None) != getattr(target, field, None):
            reasons.append(reason_code)
    return reasons

def _runtime_capability_rejection_reasons(target, package) -> list[str]:
    """Fail closed when a manifest requires host capabilities we have not probed."""
    if target is None:
        return ["device_target_unavailable"]
    required = getattr(package, "required_capabilities", ())
    known = {"cpu", target.backend}
    if any(not isinstance(capability, str) or capability.strip().lower() not in known
           for capability in required):
        return ["required_capability_unverified"]
    return []


@router.get("/status")
async def native_inference_status(
    registry: RuntimeRegistry = Depends(get_native_runtime_registry),
):
    # Probe free space on the volume that will host app-managed models and runtimes.
    # The probe remains read-only and tolerates an unavailable/unsafe storage config.
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )
    storage_probe_path = None
    try:
        storage_probe_path = ManagedInferenceStorage.from_environment().app_state_root.parent
    except ManagedInferenceStorageError:
        pass
    profile = SystemProfiler().profile_system(storage_path=storage_probe_path)
    from agent.inference.runtime_packages import PlatformCapabilityDetector
    try:
        metal_supported = SystemProfiler._metal_support()
        runtime_target = PlatformCapabilityDetector.detect_profile(
            profile, metal_supported=metal_supported
        )
        runtime_target_payload = {
            "os_name": runtime_target.os_name,
            "architecture": runtime_target.architecture,
            "backend": runtime_target.backend,
            "abi": runtime_target.abi,
            "metal_supported": metal_supported,
        }
    except ValueError:
        runtime_target_payload = None
    probe = ModelInspection(
        path="",
        format=ModelFormat.GGUF,
        size_bytes=1,
        supported_for_inspection=True,
        runnable_candidate=True,
        reason_code="STATUS_PROBE",
        reason="Runtime availability probe only.",
    )
    resolution = registry.resolve_runtime(probe, platform.system())
    return {
        "runtime": {
            "supported": resolution.supported,
            "runtime_id": resolution.runtime_id,
            "reason_code": resolution.reason_code,
            "reason": resolution.reason,
            "platform": resolution.platform,
            # A configured executable is not yet evidence of trusted artifact
            # provenance or successful model generation. Keep readiness fail-closed.
            "signature_verified": False,
            "artifact_digest_verified": False,
            "verified_for_generation": False,
            "ready_for_generation": False,
        },
        "system": {
            "os_name": profile.os_name,
            "architecture": profile.architecture,
            "processor": platform.processor().strip() or None,
            "total_ram_bytes": profile.total_ram_bytes,
            "available_ram_bytes": profile.available_ram_bytes,
            "available_storage_bytes": profile.available_storage_bytes,
            "accelerator": profile.accelerator,
            "available_device_memory_bytes": profile.available_device_memory_bytes,
            "accelerator_memory_bytes": profile.accelerator_memory_bytes,
            "accelerator_memory_kind": "dedicated_total" if profile.accelerator_memory_bytes is not None else None,
            "accelerator_probe": "macos_system_profiler" if profile.os_name == "darwin" else "not_supported",
            "metal_supported": metal_supported,
            "runtime_target": runtime_target_payload,
        },
        "generation_enabled": False,
        "runtime_acquisition_enabled": False,
        "runtime_distribution": {
            "mode": "catalog_download_local_install",
            "install_scope": "user_device",
            "remote_acquisition_enabled": False,
            "local_runtime_configured": bool(resolution.supported),
            "setup_required": not bool(resolution.supported),
            "setup_reason_code": None if resolution.supported else "LOCAL_RUNTIME_NOT_CONFIGURED",
        },
        "managed_storage": _managed_storage_status(),
    }


def _managed_storage_status() -> dict[str, object]:
    """Report storage readiness without creating directories or touching the network."""
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )

    try:
        return ManagedInferenceStorage.from_environment().status()
    except ManagedInferenceStorageError as exc:
        return {
            "storage_configured": False,
            "setup_required": True,
            "reason_code": str(exc).upper(),
        }


@router.get("/storage/status")
async def managed_inference_storage_status():
    """Read-only managed storage status; does not create any files."""
    return _managed_storage_status()


@router.post("/storage/setup")
async def setup_managed_inference_storage():
    """Explicit user-triggered creation of private runtime/model storage only."""
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )

    try:
        storage = ManagedInferenceStorage.from_environment()
        return {
            "status": "storage_ready",
            **storage.provision(),
            "runtime_downloaded": False,
            "runtime_installed": False,
            "runtime_activated": False,
        }
    except ManagedInferenceStorageError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": str(exc).upper()},
        ) from exc


@router.get("/models")
async def list_managed_gguf_models():
    """List regular GGUF files already in the managed model store without loading them."""
    from agent.inference.managed_storage import ManagedInferenceStorage, ManagedInferenceStorageError

    try:
        storage = ManagedInferenceStorage.from_environment()
        root = storage.model_root
        if root.is_symlink() or not root.is_dir():
            return {"source_kind": "managed_model_store", "models": [], "generation_enabled": False}
        models = []
        for path in sorted(root.iterdir(), key=lambda item: item.name.lower()):
            try:
                if path.suffix.lower() != ".gguf" or path.is_symlink() or not path.is_file():
                    continue
                resolved = path.resolve(strict=True)
                if resolved.parent != root or not resolved.is_file():
                    continue
                models.append({"model_id": path.name, "path": str(resolved), "size_bytes": resolved.stat().st_size, "source_kind": "managed_model_store"})
            except (OSError, RuntimeError, ValueError):
                continue
        return {"source_kind": "managed_model_store", "models": models, "generation_enabled": False}
    except ManagedInferenceStorageError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc

@router.get("/ollama/models")
async def list_local_ollama_models():
    """List models already present in a loopback Ollama service; never pull or generate."""
    try:
        models = await OllamaDiscoveryService().list_models()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "OLLAMA_DISCOVERY_UNAVAILABLE"},
        ) from exc
    return {
        "source_kind": "ollama",
        "models": models,
        "download_started": False,
        "generation_enabled": False,
    }




@router.get("/hugging-face/catalog/search")
async def search_hugging_face_catalog(q: str = Query(..., min_length=2, max_length=120), limit: int = Query(10, ge=1, le=20)):
    """Search public GGUF model metadata; discovery never grants trust or consent."""
    from agent.inference.model_catalog import HuggingFaceModelCatalog, ModelCatalogError
    try:
        models = await HuggingFaceModelCatalog().search(q, limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MODEL_SEARCH"}) from exc
    except ModelCatalogError as exc:
        raise HTTPException(status_code=502, detail={"code": "HUGGING_FACE_CATALOG_UNAVAILABLE"}) from exc
    return {"source_kind": "hugging_face_catalog", "query": q.strip(), "models": models, "download_started": False, "generation_enabled": False}


@router.get("/hugging-face/catalog/detail")
async def get_hugging_face_catalog_detail(repo_id: str = Query(..., min_length=3, max_length=193)):
    """Read a selected public model's metadata and GGUF file list."""
    from agent.inference.model_catalog import HuggingFaceModelCatalog, ModelCatalogError
    try:
        return await HuggingFaceModelCatalog().detail(repo_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MODEL_REPOSITORY"}) from exc
    except ModelCatalogError as exc:
        raise HTTPException(status_code=502, detail={"code": "HUGGING_FACE_DETAIL_UNAVAILABLE"}) from exc


@router.get("/models/recommendations")
async def recommend_models_for_device(q: str = Query("instruct", min_length=2, max_length=120), limit: int = Query(8, ge=1, le=8)):
    """Rank public GGUF candidates by advisory RAM and storage fit, then popularity."""
    from agent.inference.model_catalog import HuggingFaceModelCatalog, ModelCatalogError
    try:
        from agent.inference.managed_storage import (
            ManagedInferenceStorage,
            ManagedInferenceStorageError,
        )
        storage_probe_path = None
        try:
            storage_probe_path = ManagedInferenceStorage.from_environment().app_state_root.parent
        except ManagedInferenceStorageError:
            pass
        profile = SystemProfiler().profile_system(storage_path=storage_probe_path)
        models = await HuggingFaceModelCatalog().recommendations(
            q,
            total_ram_bytes=profile.total_ram_bytes,
            available_ram_bytes=profile.available_ram_bytes,
            available_storage_bytes=profile.available_storage_bytes,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RECOMMENDATION_REQUEST"}) from exc
    except ModelCatalogError as exc:
        raise HTTPException(status_code=502, detail={"code": "MODEL_RECOMMENDATIONS_UNAVAILABLE"}) from exc
    return {"source_kind": "hugging_face_catalog",
            "system": {
                "os_name": profile.os_name,
                "total_ram_bytes": profile.total_ram_bytes,
                "available_ram_bytes": profile.available_ram_bytes,
                "available_storage_bytes": profile.available_storage_bytes,
                "architecture": profile.architecture,
                "accelerator": profile.accelerator,
            },
            "resource_estimate_advisory": True, "models": models, "download_started": False, "generation_enabled": False}


@router.get("/ollama/catalog/search")
async def search_ollama_public_catalog(q: str = Query(..., min_length=2, max_length=100), limit: int = Query(10, ge=1, le=20)):
    """Search Ollama's public library page, separate from local installed inventory."""
    from agent.inference.model_catalog import ModelCatalogError, OllamaPublicCatalog
    try:
        models = await OllamaPublicCatalog().search(q, limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MODEL_SEARCH"}) from exc
    except ModelCatalogError as exc:
        raise HTTPException(status_code=502, detail={"code": "OLLAMA_PUBLIC_CATALOG_UNAVAILABLE"}) from exc
    return {"source_kind": "ollama_catalog", "query": q.strip(), "models": models, "download_started": False, "generation_enabled": False}


@router.post("/ollama/pull")
async def pull_ollama_model(request: dict):
    """Explicitly pull a model through the local Ollama daemon, not into MYAGENT/models."""
    from agent.inference.ollama_model_pull import OllamaModelPullError, OllamaModelPullService

    if not isinstance(request, dict) or set(request) != {"model", "consent_granted"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_OLLAMA_PULL_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_DOWNLOAD_CONSENT_REQUIRED"})
    try:
        result = await OllamaModelPullService().pull(
            model=request["model"],
            consent_granted=True,
        )
    except OllamaModelPullError as exc:
        code = str(exc).upper()
        status_code = 504 if str(exc) == "ollama_model_pull_timeout" else 400
        if str(exc) == "ollama_model_pull_unavailable_or_failed":
            status_code = 503
        raise HTTPException(status_code=status_code, detail={"code": code}) from exc
    return {
        **result,
        "storage_owner": "ollama",
        "storage_location": "ollama_daemon_managed",
        "myagent_model_store_used": False,
        "generation_enabled": False,
    }


@router.post("/ollama/generate")
async def generate_with_local_ollama(request: dict):
    """Run one explicit prompt on a model already installed in loopback Ollama."""
    from agent.inference.ollama_inference import OllamaInferenceError, OllamaInferenceService

    if not isinstance(request, dict) or set(request) != {"model", "prompt"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_INFERENCE_REQUEST"})
    try:
        return await OllamaInferenceService().generate(
            model=request["model"], prompt=request["prompt"]
        )
    except OllamaInferenceError as exc:
        code = str(exc).upper()
        status_code = 504 if str(exc) == "inference_timeout" else 400
        if str(exc) == "ollama_inference_unavailable":
            status_code = 503
        raise HTTPException(status_code=status_code, detail={"code": code}) from exc


@router.post("/gguf/generate")
async def generate_with_local_gguf(
    request: dict,
    registry: RuntimeRegistry = Depends(get_native_runtime_registry),
):
    """Load the explicitly selected local GGUF via llama.cpp and return its prompt response."""
    from agent.inference.gguf_inference import GGUFInferenceError, GGUFInferenceService

    if not isinstance(request, dict) or set(request) - {"model_path", "prompt", "max_tokens"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_GGUF_INFERENCE_REQUEST"})
    if "model_path" not in request or "prompt" not in request:
        raise HTTPException(status_code=422, detail={"code": "INVALID_GGUF_INFERENCE_REQUEST"})
    try:
        return await GGUFInferenceService(registry).generate(
            model_path=request["model_path"],
            prompt=request["prompt"],
            max_tokens=request.get("max_tokens", 512),
        )
    except GGUFInferenceError as exc:
        code = str(exc).upper()
        if str(exc) == "inference_timeout":
            status_code = 504
        elif str(exc) in {"llama_cpp_runtime_not_configured", "model_file_unavailable"}:
            status_code = 503
        else:
            status_code = 400
        raise HTTPException(status_code=status_code, detail={"code": code}) from exc


@router.get("/hugging-face/review")
async def review_hugging_face_model(
    repo_id: str = Query(..., min_length=3, max_length=193),
    revision: str = Query(..., min_length=40, max_length=40),
    filename: str = Query(..., min_length=1, max_length=255),
):
    """Fetch pinned Hugging Face metadata only; never download or load model artifacts."""
    from agent.inference.hugging_face_review import (
        HuggingFaceMetadataReviewService,
        HuggingFaceReviewError,
    )

    try:
        return await HuggingFaceMetadataReviewService().review(repo_id, revision, filename)
    except HuggingFaceReviewError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "HUGGING_FACE_REVIEW_FAILED"},
        ) from exc


@router.post("/hugging-face/download")
async def download_hugging_face_model_artifact(
    request: dict,
):
    """Explicitly download one pinned HF artifact after consent and SHA-256 confirmation."""
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )
    from agent.inference.model_artifact_downloader import (
        HuggingFaceModelArtifactDownloader,
        ModelArtifactDownloadError,
    )

    required = {"repo_id", "revision", "filename", "expected_sha256", "consent_granted"}
    if not isinstance(request, dict) or set(request) != required:
        raise HTTPException(status_code=422, detail={"code": "INVALID_MODEL_DOWNLOAD_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_DOWNLOAD_CONSENT_REQUIRED"})
    try:
        storage = ManagedInferenceStorage.from_environment()
        root = storage.model_root.resolve(strict=True)
        if not root.is_dir() or root != storage.model_root:
            raise ManagedInferenceStorageError("unsafe_model_store_root")
    except (OSError, TypeError, ValueError, ManagedInferenceStorageError) as exc:
        # Keep configuration failures distinct from an existing but unready store.
        code = (
            "MODEL_STORE_NOT_CONFIGURED"
            if isinstance(exc, ManagedInferenceStorageError)
            and str(exc) == "application_state_root_unavailable"
            else "MODEL_STORE_NOT_READY"
        )
        raise HTTPException(status_code=503, detail={"code": code}) from exc
    from agent.inference.hugging_face_review import (
        HuggingFaceMetadataReviewService,
        HuggingFaceReviewError,
    )
    try:
        reviewed = await HuggingFaceMetadataReviewService().review(
            request["repo_id"], request["revision"], request["filename"]
        )
    except HuggingFaceReviewError as exc:
        raise HTTPException(status_code=502, detail={"code": "HUGGING_FACE_REVIEW_FAILED"}) from exc
    reviewed_digest = reviewed.get("expected_sha256") if isinstance(reviewed, dict) else None
    if (
        not isinstance(reviewed, dict)
        or reviewed.get("review_metadata_complete") is not True
        or not isinstance(reviewed_digest, str)
        or reviewed_digest.lower() != str(request["expected_sha256"]).lower()
    ):
        raise HTTPException(status_code=400, detail={"code": "MODEL_DIGEST_NOT_CONFIRMED_BY_SOURCE_METADATA"})
    try:
        return await HuggingFaceModelArtifactDownloader().download(
            repo_id=request["repo_id"],
            revision=request["revision"],
            filename=request["filename"],
            expected_sha256=request["expected_sha256"],
            model_store_root=root,
            consent_granted=True,
        )
    except ModelArtifactDownloadError as exc:
        message = str(exc)
        if message.startswith("invalid_") or message in {
            "explicit_download_consent_required",
            "model_store_unavailable_or_destination_exists",
        }:
            raise HTTPException(status_code=400, detail={"code": message.upper()}) from exc
        raise HTTPException(status_code=502, detail={"code": message.upper()}) from exc


@router.post("/ollama/pull")
async def pull_ollama_model(request: dict):
    """Explicitly ask an already-running loopback Ollama daemon to pull a model."""
    from agent.inference.ollama_model_pull import (
        OllamaModelPullError,
        OllamaModelPullService,
    )

    required = {"model", "consent_granted"}
    if not isinstance(request, dict) or set(request) != required:
        raise HTTPException(status_code=422, detail={"code": "INVALID_OLLAMA_PULL_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_DOWNLOAD_CONSENT_REQUIRED"})
    try:
        return await OllamaModelPullService().pull(
            model=request["model"], consent_granted=True
        )
    except OllamaModelPullError as exc:
        code = str(exc).upper()
        status_code = 504 if str(exc) == "ollama_model_pull_timeout" else 503
        if str(exc) in {"invalid_model_identifier", "explicit_download_consent_required"}:
            status_code = 400
        raise HTTPException(status_code=status_code, detail={"code": code}) from exc
