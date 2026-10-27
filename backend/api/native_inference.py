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


@router.get("/runtime-catalog/official-sources")
async def discover_official_runtime_sources():
    """Discover upstream llama.cpp assets for the current target; never authorizes installation."""
    from fastapi import HTTPException
    from agent.inference.official_runtime_catalog import (
        OfficialLlamaCppReleaseCatalog,
        OfficialRuntimeDiscoveryError,
    )
    from agent.inference.runtime_packages import PlatformCapabilityDetector

    try:
        profile = SystemProfiler().profile_system()
        target = PlatformCapabilityDetector.detect_profile(
            profile, metal_supported=SystemProfiler._metal_support()
        )
        result = await OfficialLlamaCppReleaseCatalog().candidates({
            "os": target.os_name,
            "architecture": target.architecture,
            "backend": target.backend,
            "abi": target.abi,
        })
        return result
    except OfficialRuntimeDiscoveryError as exc:
        raise HTTPException(status_code=502, detail={"code": str(exc).upper()[:96]}) from exc
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_TARGET_DISCOVERY_FAILED"}) from exc


@router.post("/runtime-catalog/check")
async def check_runtime_catalog():
    """Explicitly fetch and verify a configured signed runtime catalog; never install."""
    import hashlib
    import json
    import os
    from pathlib import Path
    from fastapi import HTTPException
    from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
    from agent.inference.runtime_manifest_loader import TrustedRuntimePackageManifestLoader
    from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
    from agent.inference.runtime_packages import PlatformCapabilityDetector
    from agent.inference.runtime_candidate_identity import (
        runtime_candidate_fingerprint,
        runtime_candidate_identity,
    )

    raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG", "").strip()
    root_raw = os.environ.get("MYAGENT_APP_STATE_ROOT", "").strip()
    if not raw_config:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_NOT_CONFIGURED"})
    if not root_raw:
        raise HTTPException(status_code=503, detail={"code": "APP_STATE_ROOT_NOT_CONFIGURED"})
    try:
        root = Path(root_raw)
        if not root.is_absolute() or root.is_symlink():
            raise ValueError("unsafe_state_root")
        root = root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("unsafe_state_root")
        config = RuntimeAcquisitionConfig.from_mapping(json.loads(raw_config))
    except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_CONFIGURATION_INVALID"}) from exc

    try:
        replay_owner = RuntimeManifestReplayStateOwner(
            root,
            trust_domain=config.trust_store.trust_domain,
        )
        replay = replay_owner.open_existing()
        fetched = config.fetch_manifest()

        def reject_duplicate_json_keys(pairs):
            document = {}
            for key, value in pairs:
                if key in document:
                    raise ValueError("duplicate_manifest_json_key")
                document[key] = value
            return document

        def reject_nonfinite_json_number(_value):
            raise ValueError("non_finite_manifest_json_number")

        # Schema dispatch is security-sensitive: use the same strict JSON rules
        # as the v2 contract parser before deciding which trust loader to invoke.
        signed_document = json.loads(
            fetched.payload.decode("utf-8", errors="strict"),
            object_pairs_hook=reject_duplicate_json_keys,
            parse_constant=reject_nonfinite_json_number,
        )
        if isinstance(signed_document, dict) and signed_document.get("schema_version") == 2:
            from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2Loader

            accepted_v2 = TrustedRuntimeManifestV2Loader(
                trust_store=config.trust_store,
                replay_store=replay,
                allowed_hosts=config.allowed_hosts,
            ).load_and_verify(fetched.payload, fetched.envelope)
            import shutil
            try:
                profile_v2 = SystemProfiler().profile_system()
                target_v2 = PlatformCapabilityDetector.detect_profile(
                    profile_v2, metal_supported=SystemProfiler._metal_support()
                )
                available_disk_bytes_v2 = shutil.disk_usage(root).free
            except (OSError, RuntimeError, ValueError):
                profile_v2 = None
                target_v2 = None
                available_disk_bytes_v2 = None
            candidates_v2 = []
            rejected_candidates_v2 = []
            for package in accepted_v2.contract.packages:
                target_reasons = _runtime_target_rejection_reasons(target_v2, package)
                if not target_reasons:
                    target_reasons.extend(
                        _runtime_capability_rejection_reasons(target_v2, package)
                    )
                if target_reasons:
                    rejected_candidates_v2.append({
                        "runtime_id": package.runtime_id,
                        "version": package.version,
                        "release_id": package.release_id,
                        "os": package.os_name,
                        "architecture": package.architecture,
                        "backend": package.backend,
                        "abi": package.abi,
                        "minimum_ram_bytes": package.resources.minimum_ram_bytes,
                        "required_capabilities": list(package.required_capabilities),
                        "reason_codes": target_reasons,
                    })
                    continue
                identity_v2 = {
                    "manifest_sequence": accepted_v2.verified.manifest_sequence,
                    "manifest_sha256": accepted_v2.verified.payload_sha256,
                    "runtime_id": package.runtime_id,
                    "version": package.version,
                    "release_id": package.release_id,
                    "os": package.os_name,
                    "architecture": package.architecture,
                    "backend": package.backend,
                    "abi": package.abi,
                    "minimum_app_version": package.minimum_app_version,
                    "url": package.artifact_url,
                    "license_id": package.license_id,
                    "source_url": package.source_url,
                    "source_revision": package.source_revision,
                    "provenance_url": package.provenance_url,
                    "review_metadata_complete": package.review_metadata_complete,
                    "size_bytes": package.archive.size_bytes,
                    "sha256": package.archive.sha256,
                    "archive": {
                        "format": package.archive.format,
                        "unpacked_size_bytes": package.archive.unpacked_size_bytes,
                        "max_entries": package.archive.max_entries,
                        "allow_symlinks": package.archive.allow_symlinks,
                    },
                    "entrypoint": {
                        "path": package.entrypoint.path,
                        "kind": package.entrypoint.kind,
                    },
                    "resources": {
                        "minimum_ram_bytes": package.resources.minimum_ram_bytes,
                        "download_bytes": package.resources.download_bytes,
                        "unpacked_bytes": package.resources.unpacked_bytes,
                        "rollback_reserve_bytes": package.resources.rollback_reserve_bytes,
                    },
                    "dependencies": [
                        {"runtime_id": dep.runtime_id, "version": dep.version, "required": dep.required}
                        for dep in package.dependencies
                    ],
                    "required_capabilities": list(package.required_capabilities),
                }
                canonical_v2 = json.dumps(
                    identity_v2, sort_keys=True, separators=(",", ":"), ensure_ascii=True
                ).encode("utf-8")
                install_consent_fingerprint = None
                closure_review_metadata_complete = False
                installability_reasons = []
                install_closure = []
                closure_download_bytes = None
                closure_unpacked_bytes = None
                closure_rollback_reserve_bytes = None
                closure_minimum_ram_bytes = None
                closure_required_disk_bytes = None
                resource_preflight_passed = False
                try:
                    from agent.inference.runtime_manifest_v2_dependencies import (
                        resolve_required_dependency_closure,
                    )
                    from agent.inference.runtime_manifest_v2_update import (
                        RuntimeManifestV2UpdateCoordinator,
                    )

                    closure = resolve_required_dependency_closure(
                        accepted_v2.contract,
                        runtime_id=package.runtime_id,
                        target=package.target,
                    )
                    installer_identity = RuntimeManifestV2UpdateCoordinator._consent_request(
                        accepted_v2, closure
                    )
                    install_consent_fingerprint = installer_identity["candidate_fingerprint"]
                    closure_review_metadata_complete = all(
                        dependency.review_metadata_complete for dependency in closure
                    )
                    install_closure = [
                        {
                            "runtime_id": dependency.runtime_id,
                            "version": dependency.version,
                            "size_bytes": dependency.archive.size_bytes,
                            "unpacked_size_bytes": dependency.archive.unpacked_size_bytes,
                            "sha256": dependency.archive.sha256,
                            "license_id": dependency.license_id,
                            "source_url": dependency.source_url,
                            "source_revision": dependency.source_revision,
                            "provenance_url": dependency.provenance_url,
                        }
                        for dependency in closure
                    ]
                    closure_download_bytes = sum(
                        dependency.archive.size_bytes for dependency in closure
                    )
                    closure_unpacked_bytes = sum(
                        dependency.archive.unpacked_size_bytes for dependency in closure
                    )
                    closure_rollback_reserve_bytes = sum(
                        dependency.resources.rollback_reserve_bytes for dependency in closure
                    )
                    closure_minimum_ram_bytes = max(
                        dependency.resources.minimum_ram_bytes for dependency in closure
                    )
                    closure_required_disk_bytes = sum(
                        dependency.archive.size_bytes
                        + dependency.archive.unpacked_size_bytes
                        + dependency.resources.rollback_reserve_bytes
                        for dependency in closure
                    )
                    resource_preflight_passed = (
                        profile_v2 is not None
                        and available_disk_bytes_v2 is not None
                        and profile_v2.available_ram_bytes >= closure_minimum_ram_bytes
                        and available_disk_bytes_v2 >= closure_required_disk_bytes
                        and closure_download_bytes <= 512 * 1024 * 1024
                        and closure_unpacked_bytes <= 8 * 1024**3
                    )
                except Exception:
                    installability_reasons.append("runtime_dependency_closure_unresolved")
                if not closure_review_metadata_complete:
                    installability_reasons.append("runtime_review_metadata_incomplete")
                if package.entrypoint.kind != "native_executable":
                    installability_reasons.append("runtime_entrypoint_kind_not_supported_for_inference")
                if package.runtime_id != "llama.cpp-cli":
                    installability_reasons.append("runtime_adapter_not_supported")
                resource_rejection_reasons = []
                if profile_v2 is None or available_disk_bytes_v2 is None:
                    resource_rejection_reasons.append("device_resource_profile_unavailable")
                elif closure_minimum_ram_bytes is None or closure_required_disk_bytes is None:
                    resource_rejection_reasons.append("runtime_dependency_closure_unresolved")
                else:
                    if profile_v2.available_ram_bytes < closure_minimum_ram_bytes:
                        resource_rejection_reasons.append("insufficient_available_ram")
                    if available_disk_bytes_v2 < closure_required_disk_bytes:
                        resource_rejection_reasons.append("insufficient_available_storage")
                    if closure_download_bytes is not None and closure_download_bytes > 512 * 1024 * 1024:
                        resource_rejection_reasons.append("runtime_download_size_limit_exceeded")
                    if closure_unpacked_bytes is not None and closure_unpacked_bytes > 8 * 1024**3:
                        resource_rejection_reasons.append("runtime_unpacked_size_limit_exceeded")
                if resource_rejection_reasons:
                    rejected_candidates_v2.append({
                        "runtime_id": package.runtime_id,
                        "version": package.version,
                        "release_id": package.release_id,
                        "os": package.os_name,
                        "architecture": package.architecture,
                        "backend": package.backend,
                        "abi": package.abi,
                        "minimum_ram_bytes": closure_minimum_ram_bytes,
                        "required_disk_bytes": closure_required_disk_bytes,
                        "available_ram_bytes": (
                            profile_v2.available_ram_bytes if profile_v2 is not None else None
                        ),
                        "available_disk_bytes": available_disk_bytes_v2,
                        "required_capabilities": list(package.required_capabilities),
                        "reason_codes": resource_rejection_reasons,
                    })
                    continue
                if installability_reasons:
                    rejected_candidates_v2.append({
                        "runtime_id": package.runtime_id,
                        "version": package.version,
                        "release_id": package.release_id,
                        "os": package.os_name,
                        "architecture": package.architecture,
                        "backend": package.backend,
                        "abi": package.abi,
                        "minimum_ram_bytes": closure_minimum_ram_bytes,
                        "required_disk_bytes": closure_required_disk_bytes,
                        "available_ram_bytes": (
                            profile_v2.available_ram_bytes if profile_v2 is not None else None
                        ),
                        "available_disk_bytes": available_disk_bytes_v2,
                        "required_capabilities": list(package.required_capabilities),
                        "reason_codes": installability_reasons,
                    })
                    continue
                installable = (
                    install_consent_fingerprint is not None
                    and closure_review_metadata_complete
                    and package.entrypoint.kind == "native_executable"
                    and package.runtime_id == "llama.cpp-cli"
                    and resource_preflight_passed
                )
                candidates_v2.append({
                    **identity_v2,
                    "candidate_fingerprint": hashlib.sha256(canonical_v2).hexdigest(),
                    "install_consent_fingerprint": install_consent_fingerprint,
                    "install_closure": install_closure,
                    "closure_download_bytes": closure_download_bytes,
                    "closure_unpacked_bytes": closure_unpacked_bytes,
                    "closure_rollback_reserve_bytes": closure_rollback_reserve_bytes,
                    "closure_minimum_ram_bytes": closure_minimum_ram_bytes,
                    "closure_required_disk_bytes": closure_required_disk_bytes,
                    "resource_preflight_passed": resource_preflight_passed,
                    "available_ram_bytes": (
                        profile_v2.available_ram_bytes if profile_v2 is not None else None
                    ),
                    "available_disk_bytes": available_disk_bytes_v2,
                    "installable": installable,
                    "installability_reason_codes": installability_reasons,
                })
            return {
                "status": "verified",
                "manifest_schema_version": 2,
                "manifest_sequence": accepted_v2.verified.manifest_sequence,
                "manifest_sha256": accepted_v2.verified.payload_sha256,
                "target": None if target_v2 is None else {
                    "os": target_v2.os_name, "architecture": target_v2.architecture,
                    "backend": target_v2.backend, "abi": target_v2.abi,
                },
                "candidates": candidates_v2,
                "rejected_candidates": rejected_candidates_v2,
                "download_started": False,
                "installation_started": False,
                "installation_enabled": False,
                "consent_required": False,
                "catalog_review_only": True,
            }
        accepted = TrustedRuntimePackageManifestLoader(
            trust_store=config.trust_store,
            replay_store=replay,
            allowed_hosts=config.allowed_hosts,
        ).load_and_verify(fetched.payload, fetched.envelope)
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED"}) from exc

    try:
        target = PlatformCapabilityDetector.detect(system=platform.system(), machine=platform.machine())
    except ValueError:
        target = None
    candidates = []
    rejected_candidates = []
    for package in accepted.packages.packages:
        target_reasons = _runtime_target_rejection_reasons(target, package)
        if target_reasons:
            rejected_candidates.append({
                "runtime_id": package.runtime_id,
                "version": package.version,
                "os": package.os_name,
                "architecture": package.architecture,
                "backend": package.backend,
                "abi": package.abi,
                "reason_codes": target_reasons,
            })
            continue
        identity = runtime_candidate_identity(
            accepted.verified.manifest_sequence,
            accepted.verified.payload_sha256,
            package,
        )
        fingerprint = runtime_candidate_fingerprint(identity)
        candidates.append({
            **identity,
            "candidate_fingerprint": fingerprint,
            "installable": False,
            "installability_reason_codes": ["runtime_dependency_schema_incomplete"],
        })
    return {
        "status": "verified",
        "manifest_sequence": accepted.verified.manifest_sequence,
        "manifest_sha256": accepted.verified.payload_sha256,
        "target": None if target is None else {
            "os": target.os_name, "architecture": target.architecture,
            "backend": target.backend, "abi": target.abi,
        },
        "candidates": candidates,
        "rejected_candidates": rejected_candidates,
        "download_started": False,
        "installation_started": False,
        "installation_enabled": False,
        "consent_required": False,
        "catalog_review_only": True,
    }


@router.post("/runtime/install")
async def install_trusted_runtime(request: dict, app_request: Request):
    """Backward-compatible synchronous install endpoint."""
    import threading
    return await _execute_trusted_runtime_install(
        request, app_request, cancellation_event=threading.Event(),
        progress_callback=None, watch_disconnect=True,
    )


@router.post("/runtime/install/operations", status_code=202)
async def start_runtime_install_operation(request: dict, app_request: Request):
    """Start an install that remains observable after the initiating request ends."""
    import json
    import os
    import re

    from fastapi import HTTPException
    from agent.inference.managed_storage import ManagedInferenceStorage
    from agent.inference.runtime_install_operations import runtime_install_operations
    from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
    from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner

    required = {"runtime_id", "version", "candidate_fingerprint", "consent_granted"}
    if not isinstance(request, dict) or set(request) != required:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_INSTALL_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_RUNTIME_CONSENT_REQUIRED"})
    if (
        not isinstance(request.get("runtime_id"), str) or not request["runtime_id"].strip()
        or len(request["runtime_id"]) > 128
        or not isinstance(request.get("version"), str) or not request["version"].strip()
        or len(request["version"]) > 128
        or not isinstance(request.get("candidate_fingerprint"), str)
        or re.fullmatch(r"[0-9a-f]{64}", request["candidate_fingerprint"]) is None
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_INSTALL_IDENTITY"})
    raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG", "").strip()
    if not raw_config:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_NOT_CONFIGURED"})
    # Reject invalid release trust configuration and missing replay state before
    # creating a durable operation. Otherwise Desktop can report "queued" for a
    # job that cannot pass the first installer preflight.
    try:
        config = RuntimeAcquisitionConfig.from_mapping(json.loads(raw_config))
        storage = ManagedInferenceStorage.from_environment()
        if not storage.runtime_root.is_dir() or storage.runtime_root.is_symlink():
            raise RuntimeError("managed_runtime_storage_not_ready")
        RuntimeManifestReplayStateOwner(
            storage.app_state_root,
            trust_domain=config.trust_store.trust_domain,
        ).open_existing()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_INSTALL_CONFIGURATION_INVALID"},
        ) from exc

    async def runner(operation_id, cancellation_event, progress_callback):
        return await _execute_trusted_runtime_install(
            request, app_request, cancellation_event=cancellation_event,
            progress_callback=progress_callback, watch_disconnect=False,
        )

    try:
        return runtime_install_operations.start(
            runtime_id=request["runtime_id"],
            version=request["version"],
            candidate_fingerprint=request["candidate_fingerprint"],
            runner=runner,
        )
    except RuntimeError as exc:
        if str(exc) == "runtime_install_already_in_progress":
            raise HTTPException(status_code=409, detail={"code": "RUNTIME_INSTALL_ALREADY_IN_PROGRESS"}) from exc
        if str(exc) == "runtime_operation_capacity_reached":
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_OPERATION_CAPACITY_REACHED"}) from exc
        if str(exc) in {"runtime_operation_state_unavailable", "runtime_operation_state_permissions_rejected"}:
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}) from exc
        raise


@router.get("/runtime/install/operations/latest")
async def get_latest_runtime_install_operation():
    """Return the latest persisted operation so Desktop can recover after relaunch."""
    from fastapi import HTTPException
    from agent.inference.runtime_install_operations import runtime_install_operations
    try:
        operation = runtime_install_operations.latest()
    except RuntimeError as exc:
        if str(exc).startswith("runtime_operation_state_"):
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}) from exc
        raise
    return {"operation": operation}


@router.get("/runtime/install/operations/{operation_id}")
async def get_runtime_install_operation(operation_id: str):
    from uuid import UUID
    from fastapi import HTTPException
    from agent.inference.runtime_install_operations import runtime_install_operations

    try:
        normalized_id = str(UUID(operation_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=404, detail={"code": "RUNTIME_INSTALL_OPERATION_NOT_FOUND"}) from exc
    try:
        operation = runtime_install_operations.get(normalized_id)
    except RuntimeError as exc:
        if str(exc).startswith("runtime_operation_state_"):
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}) from exc
        raise
    if operation is None:
        raise HTTPException(status_code=404, detail={"code": "RUNTIME_INSTALL_OPERATION_NOT_FOUND"})
    return operation


@router.post("/runtime/install/operations/{operation_id}/cancel")
async def cancel_runtime_install_operation(operation_id: str):
    from uuid import UUID
    from fastapi import HTTPException
    from agent.inference.runtime_install_operations import runtime_install_operations

    try:
        normalized_id = str(UUID(operation_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=404, detail={"code": "RUNTIME_INSTALL_OPERATION_NOT_FOUND"}) from exc
    try:
        operation = runtime_install_operations.request_cancel(normalized_id)
    except RuntimeError as exc:
        if str(exc) == "runtime_operation_state_unavailable":
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}) from exc
        raise
    if operation is None:
        raise HTTPException(status_code=404, detail={"code": "RUNTIME_INSTALL_OPERATION_NOT_FOUND"})
    return operation


async def _execute_trusted_runtime_install(
    request: dict,
    app_request: Request,
    *,
    cancellation_event=None,
    progress_callback=None,
    watch_disconnect=True,
):

    """Explicitly install a trusted schema-v2 runtime after fingerprint-bound consent."""
    import json
    import os
    import platform as host_platform
    import subprocess
    from pathlib import Path
    from urllib.error import HTTPError, URLError
    from urllib.parse import urlsplit
    from urllib.request import HTTPRedirectHandler, Request, build_opener

    from fastapi import HTTPException
    from starlette.concurrency import run_in_threadpool

    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )
    from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
    from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
    from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2Loader
    from agent.inference.runtime_manifest_v2_dependencies import resolve_required_dependency_closure
    from agent.inference.runtime_manifest_v2_update import (
        RuntimeManifestV2UpdateCoordinator,
        RuntimeManifestV2UpdateError,
    )
    from agent.inference.runtime_packages import PlatformCapabilityDetector

    required = {"runtime_id", "version", "candidate_fingerprint", "consent_granted"}
    if not isinstance(request, dict) or set(request) != required:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_INSTALL_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_RUNTIME_CONSENT_REQUIRED"})
    if (
        not isinstance(request.get("runtime_id"), str)
        or not request["runtime_id"].strip()
        or not isinstance(request.get("version"), str)
        or not request["version"].strip()
        or not isinstance(request.get("candidate_fingerprint"), str)
        or len(request["candidate_fingerprint"]) != 64
        or any(ch not in "0123456789abcdef" for ch in request["candidate_fingerprint"])
    ):
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_INSTALL_IDENTITY"})

    raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG", "").strip()
    if not raw_config:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_NOT_CONFIGURED"})
    try:
        config = RuntimeAcquisitionConfig.from_mapping(json.loads(raw_config))
        storage = ManagedInferenceStorage.from_environment()
        if not storage.runtime_root.is_dir() or storage.runtime_root.is_symlink():
            raise ManagedInferenceStorageError("managed_runtime_storage_not_ready")
        # Use the same unified system profile as catalog review. This keeps
        # package selection and installation bound to one normalized host target.
        profile = SystemProfiler().profile_system()
        target = PlatformCapabilityDetector.detect_profile(
            profile, metal_supported=SystemProfiler._metal_support()
        )
        replay_owner = RuntimeManifestReplayStateOwner(
            storage.app_state_root, trust_domain=config.trust_store.trust_domain
        )
        replay = replay_owner.open_existing()
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_INSTALL_CONFIGURATION_INVALID"}) from exc

    def load_trusted_manifest():
        fetched = config.fetch_manifest()
        return TrustedRuntimeManifestV2Loader(
            trust_store=config.trust_store,
            replay_store=replay,
            allowed_hosts=config.allowed_hosts,
        ).load_and_verify(fetched.payload, fetched.envelope)

    try:
        trusted_manifest = load_trusted_manifest()
        candidates = [
            package for package in trusted_manifest.contract.packages
            if package.runtime_id == request["runtime_id"]
            and package.version == request["version"]
            and package.target == (
                target.os_name, target.architecture, target.backend, target.abi
            )
        ]
        if len(candidates) != 1:
            raise ValueError("runtime_candidate_not_unique_or_compatible")
        package = candidates[0]
        if package.runtime_id != "llama.cpp-cli":
            raise ValueError("runtime_adapter_not_supported")
        if package.entrypoint.kind != "native_executable":
            raise ValueError("runtime_entrypoint_kind_not_supported_for_inference")
        closure = resolve_required_dependency_closure(
            trusted_manifest.contract,
            runtime_id=package.runtime_id,
            target=package.target,
        )
        if not all(item.review_metadata_complete for item in closure):
            raise ValueError("runtime_review_metadata_incomplete")
        if any(item.entrypoint.kind != "native_executable" for item in closure):
            raise ValueError("runtime_entrypoint_kind_not_supported_for_inference")
        coordinator = RuntimeManifestV2UpdateCoordinator(
            install_root=storage.runtime_root,
            runtime_id=package.runtime_id,
            target=package.target,
            # Artifacts are streamed to private temporary files by
            # download_artifact_to_file below; the coordinator verifies exact size
            # and SHA-256 before extracting the dependency closure.
            max_total_unpacked_bytes=8 * 1024**3,
        )
        consent_request = coordinator._consent_request(trusted_manifest, closure)
        if consent_request["candidate_fingerprint"] != request["candidate_fingerprint"]:
            raise ValueError("runtime_candidate_fingerprint_mismatch")
        import shutil
        required_disk_bytes = sum(
            item.archive.size_bytes
            + item.archive.unpacked_size_bytes
            + item.resources.rollback_reserve_bytes
            for item in closure
        )
        minimum_ram_bytes = max(item.resources.minimum_ram_bytes for item in closure)
        available_disk_bytes = shutil.disk_usage(storage.app_state_root).free
        if profile.available_ram_bytes < minimum_ram_bytes:
            raise RuntimeError("runtime_insufficient_available_ram")
        if available_disk_bytes < required_disk_bytes:
            raise RuntimeError("runtime_insufficient_available_disk")
    except Exception as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc).upper()[:96]}) from exc

    # Artifacts stream to private temporary files; manifest limits and disk checks apply.
    opener = build_opener(_NoRuntimeRedirects())

    def download_artifact_to_file(item, max_bytes: int, destination: Path, checkpoint) -> None:
        _download_runtime_artifact_to_file(
            item, max_bytes, destination, checkpoint, config.allowed_hosts, opener
        )

    def health_check(executable: Path) -> bool:
        try:
            result = subprocess.run(
                [str(executable), "--version"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
                shell=False,
            )
            return result.returncode == 0
        except (OSError, subprocess.TimeoutExpired, ValueError):
            return False

    import asyncio
    import threading
    disconnect_cancelled = cancellation_event or threading.Event()
    watcher = None

    async def watch_client_disconnect() -> None:
        while not disconnect_cancelled.is_set():
            if await app_request.is_disconnected():
                disconnect_cancelled.set()
                return
            await asyncio.sleep(0.2)

    if watch_disconnect:
        watcher = asyncio.create_task(watch_client_disconnect())
    try:
        activated = await run_in_threadpool(
            coordinator.update,
            trusted_manifest=trusted_manifest,
            consent=lambda details: (
                details.get("candidate_fingerprint") == request["candidate_fingerprint"]
            ),
            refresh_trusted_manifest=load_trusted_manifest,
            download=lambda _item, _limit: b"",
            download_to_file=download_artifact_to_file,
            health_check=health_check,
            cancelled=disconnect_cancelled.is_set,
            progress=progress_callback,
        )
    except RuntimeManifestV2UpdateError as exc:
        status_code = 499 if str(exc) == "runtime_install_cancelled" else 502
        raise HTTPException(status_code=status_code, detail={"code": str(exc).upper()[:96]}) from exc
    finally:
        if watch_disconnect:
            disconnect_cancelled.set()
        if watcher is not None:
            watcher.cancel()
    if activated is None:
        raise HTTPException(status_code=400, detail={"code": "RUNTIME_INSTALL_CONSENT_REJECTED"})
    # The registry is composed at startup and intentionally performs no
    # acquisition. Refresh its in-memory snapshot only after the installer has
    # committed the verified active pointer.
    from agent.inference.runtime_bootstrap import build_runtime_registry

    refreshed_registry = build_runtime_registry()
    registry_matches_activation = refreshed_registry.executable_path == activated.resolve()
    if not registry_matches_activation:
        raise HTTPException(status_code=500, detail={"code": "ACTIVATED_RUNTIME_REGISTRY_MISMATCH"})
    app_request.app.state.native_runtime_registry = refreshed_registry
    return {
        "status": "installed_and_activated",
        "runtime_selected_for_inference": registry_matches_activation,
        "runtime_id": request["runtime_id"],
        "version": request["version"],
        "entrypoint": str(activated),
        "candidate_fingerprint": request["candidate_fingerprint"],
        "download_started": True,
        "installation_enabled": True,
        "generation_enabled": False,
    }


@router.post("/runtime/security/setup")
async def setup_runtime_security_state(request: dict):
    """Explicitly provision the sequence-zero anti-replay checkpoint for a trusted dev/release config."""
    import json
    import os

    from fastapi import HTTPException
    from agent.inference.managed_storage import ManagedInferenceStorage, ManagedInferenceStorageError
    from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
    from agent.inference.runtime_manifest_trust import (
        RuntimeManifestReplayStateOwner,
        RuntimeManifestReplayStoreError,
    )

    if not isinstance(request, dict) or set(request) != {"consent_granted"}:
        raise HTTPException(status_code=422, detail={"code": "INVALID_RUNTIME_SECURITY_SETUP_REQUEST"})
    if request.get("consent_granted") is not True:
        raise HTTPException(status_code=400, detail={"code": "EXPLICIT_RUNTIME_SECURITY_SETUP_CONSENT_REQUIRED"})
    raw_config = os.environ.get("MYAGENT_RUNTIME_ACQUISITION_CONFIG", "").strip()
    if not raw_config:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_CATALOG_NOT_CONFIGURED"})
    try:
        config = RuntimeAcquisitionConfig.from_mapping(json.loads(raw_config))
        storage = ManagedInferenceStorage.from_environment()
        owner = RuntimeManifestReplayStateOwner(
            storage.app_state_root, trust_domain=config.trust_store.trust_domain
        )
        if owner.store_path.parent.exists() or owner.store_path.exists():
            # Never reset or silently recreate an existing, corrupt checkpoint.
            owner.open_existing()
            return {
                "status": "runtime_security_state_ready",
                "created": False,
                "trust_domain": config.trust_store.trust_domain,
            }
        owner.provision()
        return {
            "status": "runtime_security_state_ready",
            "created": True,
            "trust_domain": config.trust_store.trust_domain,
        }
    except (OSError, ValueError, TypeError, RuntimeManifestReplayStoreError, ManagedInferenceStorageError) as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_SECURITY_STATE_SETUP_FAILED"}) from exc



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
