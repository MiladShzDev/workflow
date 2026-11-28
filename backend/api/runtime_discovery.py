"""Authenticated Runtime Discovery and consent-gated official asset acquisition API."""
from __future__ import annotations

import hmac
import re
import sys
from pathlib import Path

from fastapi import APIRouter, Body, Depends, HTTPException, Query

from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseResolver,
    MlxLmPyPiResolutionError,
)
from agent.inference.mlx_lm_wheelhouse_acquisition import (
    MlxLmWheelhouseAcquirer,
    MlxLmWheelhouseAcquisitionError,
)
from agent.inference.openvino_pypi_acquisition import (
    OpenVinoPyPiReleaseResolver,
    OpenVinoPyPiResolutionError,
)
from agent.inference.openvino_pypi_updates import (
    OPENVINO_PYPI_PROJECTS,
    OpenVinoPyPiUpdateChecker,
    OpenVinoPyPiUpdateError,
)
from agent.inference.openvino_wheelhouse_acquisition import (
    OpenVinoWheelhouseAcquirer,
    OpenVinoWheelhouseAcquisitionError,
)
from agent.inference.runtime_discovery import (
    RuntimeDiscoveryError,
    RuntimeDiscoveryService,
)
from agent.inference.runtime_packages import PlatformCapabilityDetector
from agent.inference.runtime_registry import ManagedRuntimeRegistry
from agent.inference.runtime_upstream_acquisition import (
    OfficialGitHubRuntimeAcquirer,
    RuntimeUpstreamAcquisitionError,
)
from agent.inference.runtime_upstream_candidate import OfficialRuntimeReleaseReview
from agent.inference.system_profiler import SystemProfiler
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
    source_kind: str = Query(min_length=1, max_length=32),
    revision: str | None = Query(default=None, max_length=71),
    artifact_id: str | None = Query(default=None, max_length=512),
    task: str | None = Query(default=None, max_length=128),
    limit: int = Query(default=30, ge=1, le=30),
):
    """Search Runtime sources for one exact, current source-aware model identity."""
    if model_id.strip() != model_id or not re.fullmatch(r"[^\x00-\x1f]{1,512}", model_id):
        raise HTTPException(status_code=422, detail={"code": "MODEL_ID_INVALID"})
    if source_kind not in {"hugging_face", "ollama", "local_file"}:
        raise HTTPException(status_code=422, detail={"code": "MODEL_SOURCE_KIND_INVALID"})
    if revision is not None and (
        revision.strip() != revision or not re.fullmatch(r"[A-Za-z0-9:_-]{1,71}", revision)
    ):
        raise HTTPException(status_code=422, detail={"code": "MODEL_REVISION_INVALID"})
    if artifact_id is not None and (
        artifact_id.strip() != artifact_id
        or artifact_id.startswith("/")
        or "\\" in artifact_id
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
                if source.get("kind") != source_kind:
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
            "official_upstream_asset_download_available": True,
            "download_requires_explicit_consent": True,
            "download_does_not_install_or_activate_runtime": True,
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


@router.get("/releases/review")
async def review_latest_official_runtime_release(repository: str = Query(min_length=3, max_length=201)):
    """Return an exact, non-installable release identity for user review."""
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(storage_path=storage.app_state_root.parent)
        target = PlatformCapabilityDetector.detect(system=profile.os_name, machine=profile.architecture)
        asset = await OfficialGitHubRuntimeAcquirer().resolve_latest(repository, os_name=target.os_name, architecture=target.architecture)
        return {"status": "review_required", "review": OfficialRuntimeReleaseReview(asset).to_dict()}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_UPSTREAM_HOST_TARGET_UNSUPPORTED"}) from exc
    except RuntimeUpstreamAcquisitionError as exc:
        code = str(exc)
        status = 404 if code == "runtime_upstream_asset_not_found" else 409 if code in {"runtime_upstream_asset_ambiguous", "runtime_upstream_source_adapter_not_registered"} else 502
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_UPSTREAM_REVIEW_UNAVAILABLE"}) from exc


@router.post("/releases/acquire")
async def acquire_latest_official_runtime_release(
    repository: str = Query(min_length=3, max_length=201),
    consent: bool = Body(embed=True),
    review_fingerprint: str | None = Body(default=None, embed=True),
):
    """Download one unambiguous host-compatible asset from an exact official upstream.

    This endpoint requires explicit consent and stores the verified bytes only in
    the managed Runtime download area. Installation remains a separate lifecycle
    operation; a successful download is not reported as Installed or Ready.
    """
    if consent is not True:
        raise HTTPException(status_code=400, detail={"code": "RUNTIME_UPSTREAM_CONSENT_REQUIRED"})
    if not isinstance(review_fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", review_fingerprint):
        raise HTTPException(status_code=409, detail={"code": "RUNTIME_UPSTREAM_REVIEW_REQUIRED"})
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(storage_path=storage.app_state_root.parent)
        target = PlatformCapabilityDetector.detect(
            system=profile.os_name, machine=profile.architecture
        )
        os_name = target.os_name
        architecture = target.architecture
        acquirer = OfficialGitHubRuntimeAcquirer()
        asset = await acquirer.resolve_latest(
            repository, os_name=os_name, architecture=architecture
        )
        current_review = OfficialRuntimeReleaseReview(asset)
        if not hmac.compare_digest(current_review.review_fingerprint, review_fingerprint):
            raise HTTPException(status_code=409, detail={"code": "RUNTIME_UPSTREAM_REVIEW_STALE"})
        result = await acquirer.download(
            asset,
            destination_root=storage.app_state_root / "runtime-downloads",
            consent=consent,
        )
        return {
            "status": "downloaded",
            "installation_status": "not_installed",
            "asset": result,
            "review": current_review.to_dict(),
        }
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_UPSTREAM_HOST_TARGET_UNSUPPORTED"}) from exc
    except RuntimeUpstreamAcquisitionError as exc:
        code = str(exc)
        status = (
            404 if code == "runtime_upstream_asset_not_found"
            else 409 if code in {
                "runtime_upstream_asset_ambiguous",
                "runtime_upstream_source_adapter_not_registered",
            }
            else 502
        )
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_UPSTREAM_ACQUISITION_UNAVAILABLE"}) from exc


@router.get("/openvino/pypi/review")
async def review_openvino_pypi_release_set():
    """Return exact OpenVINO PyPI wheel metadata for this host; never authorize installation."""
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect(
            system=profile.os_name, machine=profile.architecture
        )
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        release_set = await OpenVinoPyPiReleaseResolver().resolve(
            os_name=target.os_name,
            architecture=target.architecture,
            python_version=python_version,
            python_implementation=sys.implementation.name,
        )
        return {
            "status": "review_required",
            "release_set": release_set.to_dict(),
            "acquisition_policy": {
                "download_available": True,
                "download_requires_explicit_consent": True,
                "download_requires_exact_review_fingerprint": True,
                "download_verifies_actual_wheel_bytes": True,
                "download_does_not_install_or_activate_runtime": True,
            },
        }
    except OpenVinoPyPiResolutionError as exc:
        code = str(exc)
        status = 409 if code in {
            "openvino_pypi_target_unsupported",
            "openvino_pypi_python_version_unsupported",
            "openvino_pypi_python_implementation_unsupported",
        } else 502
        raise HTTPException(
            status_code=status, detail={"code": code.upper()}
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "OPENVINO_PYPI_HOST_TARGET_INVALID"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "OPENVINO_PYPI_RELEASE_REVIEW_UNAVAILABLE"},
        ) from exc



@router.post("/openvino/pypi/acquire")
async def acquire_openvino_pypi_wheelhouse(
    consent: bool = Body(embed=True),
    review_fingerprint: str | None = Body(default=None, embed=True),
):
    """Download and byte-verify the exact reviewed wheelhouse; never install it."""
    if consent is not True:
        raise HTTPException(
            status_code=400,
            detail={"code": "OPENVINO_PYPI_EXPLICIT_CONSENT_REQUIRED"},
        )
    if not isinstance(review_fingerprint, str) or not re.fullmatch(
        r"[0-9a-f]{64}", review_fingerprint
    ):
        raise HTTPException(
            status_code=409,
            detail={"code": "OPENVINO_PYPI_REVIEW_REQUIRED"},
        )
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect(
            system=profile.os_name, machine=profile.architecture
        )
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        release_set = await OpenVinoPyPiReleaseResolver().resolve(
            os_name=target.os_name,
            architecture=target.architecture,
            python_version=python_version,
            python_implementation=sys.implementation.name,
        )
        if not hmac.compare_digest(
            release_set.wheelhouse_fingerprint, review_fingerprint
        ):
            raise HTTPException(
                status_code=409,
                detail={"code": "OPENVINO_PYPI_REVIEW_STALE"},
            )
        result = await OpenVinoWheelhouseAcquirer().acquire(
            release_set,
            destination_root=storage.app_state_root / "openvino-wheelhouses",
            consent=consent,
        )
        return {
            "status": "downloaded_and_verified",
            "installation_status": "not_installed",
            "wheelhouse": result,
        }
    except HTTPException:
        raise
    except OpenVinoPyPiResolutionError as exc:
        code = str(exc)
        status = 409 if code in {
            "openvino_pypi_target_unsupported",
            "openvino_pypi_python_version_unsupported",
            "openvino_pypi_python_implementation_unsupported",
        } else 502
        raise HTTPException(
            status_code=status, detail={"code": code.upper()}
        ) from exc
    except OpenVinoWheelhouseAcquisitionError as exc:
        code = str(exc)
        status = 409 if code in {
            "openvino_wheelhouse_explicit_consent_required",
            "openvino_wheelhouse_destination_exists",
            "openvino_wheelhouse_fingerprint_mismatch",
        } else 502
        raise HTTPException(
            status_code=status, detail={"code": code.upper()}
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "OPENVINO_PYPI_HOST_TARGET_INVALID"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "OPENVINO_PYPI_ACQUISITION_UNAVAILABLE"},
        ) from exc


@router.get("/mlx-lm/pypi/review")
async def review_mlx_lm_pypi_release_set():
    """Return exact MLX-LM PyPI wheel metadata for this host; never authorize installation."""
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect_profile(
            profile,
            metal_supported=SystemProfiler._metal_support(),
        )
        if target.backend != "metal":
            raise HTTPException(
                status_code=409,
                detail={"code": "MLX_LM_PYPI_METAL_TARGET_REQUIRED"},
            )
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        release_set = await MlxLmPyPiReleaseResolver().resolve(
            os_name=target.os_name,
            architecture=target.architecture,
            python_version=python_version,
            python_implementation=sys.implementation.name,
        )
        return {
            "status": "review_required",
            "release_set": release_set.to_dict(),
            "acquisition_policy": {
                "download_available": True,
                "download_requires_explicit_consent": True,
                "download_requires_exact_review_fingerprint": True,
                "download_verifies_actual_wheel_bytes": True,
                "download_does_not_install_or_activate_runtime": True,
            },
        }
    except MlxLmPyPiResolutionError as exc:
        code = str(exc)
        status = 409 if code in {
            "mlx_lm_pypi_target_unsupported",
            "mlx_lm_pypi_python_version_unsupported",
            "mlx_lm_pypi_python_implementation_unsupported",
        } else 502
        detail: dict[str, object] = {"code": code.upper()}
        if exc.project is not None:
            detail["project"] = exc.project
            detail["limit_bytes"] = exc.limit_bytes
            if exc.observed_bytes is not None:
                detail["observed_bytes"] = exc.observed_bytes
        raise HTTPException(status_code=status, detail=detail) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "MLX_LM_PYPI_HOST_TARGET_INVALID"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "MLX_LM_PYPI_RELEASE_REVIEW_UNAVAILABLE"},
        ) from exc



@router.post("/mlx-lm/pypi/acquire")
async def acquire_mlx_lm_pypi_wheelhouse(
    consent: bool = Body(embed=True),
    review_fingerprint: str | None = Body(default=None, embed=True),
):
    """Download and byte-verify the exact reviewed wheelhouse; never install it."""
    if consent is not True:
        raise HTTPException(
            status_code=400,
            detail={"code": "MLX_LM_PYPI_EXPLICIT_CONSENT_REQUIRED"},
        )
    if not isinstance(review_fingerprint, str) or not re.fullmatch(
        r"[0-9a-f]{64}", review_fingerprint
    ):
        raise HTTPException(
            status_code=409,
            detail={"code": "MLX_LM_PYPI_REVIEW_REQUIRED"},
        )
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect_profile(
            profile,
            metal_supported=SystemProfiler._metal_support(),
        )
        if target.backend != "metal":
            raise HTTPException(
                status_code=409,
                detail={"code": "MLX_LM_PYPI_METAL_TARGET_REQUIRED"},
            )
        python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        release_set = await MlxLmPyPiReleaseResolver().resolve(
            os_name=target.os_name,
            architecture=target.architecture,
            python_version=python_version,
            python_implementation=sys.implementation.name,
        )
        if not hmac.compare_digest(
            release_set.wheelhouse_fingerprint, review_fingerprint
        ):
            raise HTTPException(
                status_code=409,
                detail={"code": "MLX_LM_PYPI_REVIEW_STALE"},
            )
        result = await MlxLmWheelhouseAcquirer().acquire(
            release_set,
            destination_root=storage.app_state_root / "mlx-lm-wheelhouses",
            consent=consent,
        )
        return {
            "status": "downloaded_and_verified",
            "installation_status": "not_installed",
            "wheelhouse": result,
        }
    except HTTPException:
        raise
    except MlxLmPyPiResolutionError as exc:
        code = str(exc)
        status = 409 if code in {
            "mlx_lm_pypi_target_unsupported",
            "mlx_lm_pypi_python_version_unsupported",
            "mlx_lm_pypi_python_implementation_unsupported",
        } else 502
        detail: dict[str, object] = {"code": code.upper()}
        if exc.project is not None:
            detail["project"] = exc.project
            detail["limit_bytes"] = exc.limit_bytes
            if exc.observed_bytes is not None:
                detail["observed_bytes"] = exc.observed_bytes
        raise HTTPException(status_code=status, detail=detail) from exc
    except MlxLmWheelhouseAcquisitionError as exc:
        code = str(exc)
        status = 409 if code in {
            "mlx_lm_wheelhouse_explicit_consent_required",
            "mlx_lm_wheelhouse_destination_exists",
            "mlx_lm_wheelhouse_fingerprint_mismatch",
        } else 502
        detail: dict[str, object] = {"code": code.upper()}
        if exc.diagnostics is not None:
            detail["diagnostics"] = exc.diagnostics
        raise HTTPException(status_code=status, detail=detail) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "MLX_LM_PYPI_HOST_TARGET_INVALID"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "MLX_LM_PYPI_ACQUISITION_UNAVAILABLE"},
        ) from exc


@router.get("/openvino/pypi/updates")
async def check_openvino_pypi_updates():
    """Compare installed OpenVINO package versions with official stable PyPI releases."""
    try:
        storage = ManagedInferenceStorage.from_environment()
        profile = SystemProfiler().profile_system(
            storage_path=storage.app_state_root.parent
        )
        target = PlatformCapabilityDetector.detect(
            system=profile.os_name, machine=profile.architecture
        )
        if (target.os_name, target.architecture) != ("darwin", "arm64"):
            raise HTTPException(
                status_code=409,
                detail={"code": "OPENVINO_PYPI_UPDATE_TARGET_UNSUPPORTED"},
            )

        records = ManagedRuntimeRegistry(storage.app_state_root).list()
        matches = [
            record for record in records
            if record.runtime_id == "openvino"
            and record.target.os_name == target.os_name
            and record.target.architecture == target.architecture
            and record.target.backend == "cpu"
        ]
        active = [record for record in matches if record.active]
        selected = active[0] if len(active) == 1 else (
            matches[0] if len(matches) == 1 else None
        )
        installed_packages = dict(selected.installed_packages) if selected else {}
        installed_versions: dict[str, str | None] = {}
        installed_resolution: dict[str, str] = {}
        for project in OPENVINO_PYPI_PROJECTS:
            installed_version = installed_packages.get(project)
            installed_versions[project] = installed_version
            installed_resolution[project] = (
                "active_runtime_record" if selected and selected.active and installed_version
                else "single_installed_runtime_record" if selected and installed_version
                else "package_version_missing" if selected
                else "ambiguous_runtime_records" if matches
                else "not_registered"
            )

        result = await OpenVinoPyPiUpdateChecker().check(
            installed_versions=installed_versions
        )
        return {
            **result,
            "installed_version_source": "managed_runtime_registry",
            "installed_version_resolution": installed_resolution,
            "target": {
                "os": target.os_name,
                "architecture": target.architecture,
                "backend": "cpu",
            },
        }
    except HTTPException:
        raise
    except OpenVinoPyPiUpdateError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": str(exc).upper()},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "OPENVINO_PYPI_UPDATE_TARGET_INVALID"},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "OPENVINO_PYPI_UPDATE_CHECK_UNAVAILABLE"},
        ) from exc
