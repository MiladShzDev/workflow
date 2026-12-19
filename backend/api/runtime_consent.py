"""Authenticated, fail-closed UMRMP candidate review, consent and install API.

A release-owned candidate provider must be installed by application bootstrap.
The API never accepts package metadata from Desktop. Approval triggers the
provider's fresh trust/candidate revalidation and inactive package installation.
Missing provider/configuration is an explicit unavailable response.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import re
import threading
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr

from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecisionStore,
    RuntimeConsentReview,
    RuntimeConsentWorkflowError,
)
from agent.inference.runtime_install_operations import runtime_install_operations
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/native-inference/runtime-consent",
    tags=["native-inference-runtime-consent"],
    dependencies=[Depends(require_local_desktop_client)],
)


class RuntimeExtensionSignatureEnvelopePayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    algorithm: Literal["Ed25519"]
    key_id: StrictStr = Field(min_length=1, max_length=128)
    signature: StrictStr = Field(min_length=86, max_length=86)


class RuntimeExtensionSignedDescriptorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    payload_base64url: StrictStr = Field(min_length=1, max_length=699052)
    signature: RuntimeExtensionSignatureEnvelopePayload


class RuntimeExtensionCandidateReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    root_descriptor_id: StrictStr = Field(min_length=1, max_length=128)
    descriptors: list[RuntimeExtensionSignedDescriptorPayload] = Field(
        min_length=1, max_length=32
    )


class RuntimeConsentDecisionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    review_id: StrictStr
    action: Literal["approve", "decline", "defer"]
    explicit_update_approval: StrictBool = False


class RuntimeOfflineDiffusersBundleReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    archive_path: StrictStr = Field(min_length=1, max_length=4096)
    archive_sha256: StrictStr = Field(pattern=r"^[0-9a-f]{64}$")


class RuntimeOfflineComfyUIBundleReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    archive_path: StrictStr = Field(min_length=1, max_length=4096)
    archive_sha256: StrictStr = Field(pattern=r"^[0-9a-f]{64}$")


class ComfyUINodePackageReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    runtime_version: StrictStr = Field(min_length=1, max_length=128)
    root_package_ids: list[StrictStr] = Field(min_length=1, max_length=256)


class _ReviewSession:
    def __init__(
        self,
        review: RuntimeConsentReview,
        expires_at: datetime,
        *,
        source_identity: dict[str, str | None] | None = None,
        task: str | None = None,
        comfyui_context: object | None = None,
    ) -> None:
        self.review = review
        self.expires_at = expires_at
        self.source_identity = (
            dict(source_identity) if source_identity is not None else None
        )
        self.task = task
        self.comfyui_context = comfyui_context


class RuntimeConsentSessionManager:
    """Short-lived server-side review sessions; candidate data never comes from client."""

    def __init__(self, *, session_ttl: timedelta = timedelta(minutes=15)) -> None:
        if session_ttl <= timedelta(0) or session_ttl > timedelta(minutes=30):
            raise ValueError("invalid_runtime_consent_session_ttl")
        self._ttl = session_ttl
        self._sessions: dict[str, _ReviewSession] = {}
        self._lock = threading.RLock()

    def create(
        self,
        reviews: tuple[RuntimeConsentReview, ...],
        *,
        source_identity: dict[str, str | None] | None = None,
        task: str | None = None,
        contexts: tuple[object | None, ...] | None = None,
    ) -> list[dict]:
        if contexts is not None and (
            not isinstance(contexts, tuple) or len(contexts) != len(reviews)
        ):
            raise RuntimeConsentWorkflowError("runtime_consent_session_context_invalid")
        now = datetime.now(UTC)
        results = []
        with self._lock:
            self._purge(now)
            if len(self._sessions) + len(reviews) > 256:
                raise RuntimeConsentWorkflowError(
                    "runtime_consent_session_capacity_exceeded"
                )
            if any(not isinstance(review, RuntimeConsentReview) for review in reviews):
                raise RuntimeConsentWorkflowError("trusted_runtime_review_required")
            for index, review in enumerate(reviews):
                review_id = uuid.uuid4().hex
                expires = now + self._ttl
                self._sessions[review_id] = _ReviewSession(
                    review,
                    expires,
                    source_identity=source_identity,
                    task=task,
                    comfyui_context=contexts[index] if contexts is not None else None,
                )
                identity = review.identity
                trust_metadata = {}
                if identity.source_kind == "direct_upstream_pypi":
                    trust_metadata = {
                        "trust_status": "pypi_release_metadata_only",
                        "publisher_identity_verified": False,
                        "signed_candidate_bound": False,
                        "installation_status": "not_installed",
                    }
                elif identity.source_kind == "comfyui_offline_bundle":
                    trust_metadata = {
                        "trust_status": "unsigned_bundle_integrity_only",
                        "publisher_identity_verified": False,
                        "signed_candidate_bound": False,
                        "security_review_status": "not_approved",
                        "dependency_closure_status": "not_proven",
                        "license_sbom_status": "not_reviewed",
                        "execution_isolation_status": "not_validated",
                        "installation_status": "not_installed",
                    }
                elif identity.source_kind == "offline_bundle":
                    trust_metadata = {
                        "trust_status": "bundle_integrity_verified_only",
                        "publisher_identity_verified": False,
                        "signed_candidate_bound": False,
                        "security_review_status": "not_approved",
                        "execution_isolation_status": "preflight_required",
                        "installation_status": "not_installed",
                    }
                elif identity.source_kind == "direct_upstream_release":
                    trust_metadata = {
                        "trust_status": "upstream_release_metadata_only",
                        "publisher_digest_status": (
                            "publisher_declared_unverified"
                            if identity.publisher_sha256 is not None
                            else "not_provided"
                        ),
                        "publisher_identity_verified": False,
                        "signed_candidate_bound": False,
                        "installation_status": "not_installed",
                    }
                results.append(
                    {
                        "review_id": review_id,
                        **identity.to_document(),
                        "package_size_bytes": review.package_size_bytes,
                        "package_sha256": review.package_sha256,
                        "artifact_url": review.artifact_url,
                        "package_artifacts": [
                            item.to_document() for item in review.package_artifacts
                        ],
                        **trust_metadata,
                        "license_id": review.license_id,
                        "source_url": review.source_url,
                        "source_revision": review.source_revision,
                        "is_prerelease": review.is_prerelease,
                        "provenance_url": review.provenance_url,
                        "dependency_ids": list(review.dependency_ids),
                        "review_details": list(review.review_details),
                        "review_metadata_complete": review.review_metadata_complete,
                        **(
                            {"backend_readiness_code": review.backend_readiness_code}
                            if identity.runtime_id == "diffusers"
                            and identity.source_kind == "direct_upstream_pypi"
                            else {}
                        ),
                        "is_update": review.is_update,
                        "installed_version": review.installed_version,
                        "expires_at": expires.isoformat(),
                        "approval_ready": review.approval_ready,
                        "installable": review.approval_ready,
                        "download_started": False,
                        "activation_started": False,
                    }
                )
        return results

    def take(self, review_id: str) -> _ReviewSession | None:
        """Atomically claim one review so a decision cannot be replayed."""
        now = datetime.now(UTC)
        with self._lock:
            self._purge(now)
            return self._sessions.pop(review_id, None)

    def _purge(self, now: datetime) -> None:
        self._sessions = {
            key: value
            for key, value in self._sessions.items()
            if value.expires_at > now
        }


def _candidate_provider(request: Request):
    provider = getattr(request.app.state, "runtime_consent_candidate_provider", None)
    if (
        provider is None
        or not callable(getattr(provider, "list_reviews", None))
        or not callable(getattr(provider, "resolve_current", None))
    ):
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_CANDIDATE_REVIEW_UNAVAILABLE"}
        )
    return provider


def _session_manager(request: Request) -> RuntimeConsentSessionManager:
    manager = getattr(request.app.state, "runtime_consent_sessions", None)
    if manager is None:
        manager = RuntimeConsentSessionManager()
        request.app.state.runtime_consent_sessions = manager
    return manager


def _comfyui_umrp_service(request: Request):
    """Resolve the app-owned ComfyUI catalog and existing Runtime trust authority."""
    from agent.inference.comfyui_catalog import ComfyUINodeAdmissionCatalog
    from agent.inference.comfyui_umrp_service import ComfyUIUMRPService
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )

    catalog = getattr(request.app.state, "comfyui_node_admission_catalog", None)
    if not isinstance(catalog, ComfyUINodeAdmissionCatalog):
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_NODE_ADMISSION_CATALOG_UNAVAILABLE"},
        )
    provider = _candidate_provider(request)
    try:
        storage = ManagedInferenceStorage.from_environment()
        if storage.app_state_root.is_symlink() or not storage.app_state_root.is_dir():
            raise ManagedInferenceStorageError("application_state_root_unavailable")
        return ComfyUIUMRPService(
            candidate_provider=provider,
            node_catalog=catalog,
            package_store_root=storage.app_state_root / "comfyui-node-packages",
        )
    except (ManagedInferenceStorageError, OSError, RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_UMRP_STORAGE_UNAVAILABLE"},
        ) from exc


def _decision_store() -> RuntimeConsentDecisionStore:
    from agent.inference.managed_storage import (
        ManagedInferenceStorage,
        ManagedInferenceStorageError,
    )

    try:
        storage = ManagedInferenceStorage.from_environment()
        if storage.app_state_root.is_symlink() or not storage.app_state_root.is_dir():
            raise ManagedInferenceStorageError("application_state_root_unavailable")
        return RuntimeConsentDecisionStore(storage.app_state_root)
    except (ManagedInferenceStorageError, OSError, RuntimeError, ValueError) as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_CONSENT_STORAGE_UNAVAILABLE"}
        ) from exc


@router.post("/review")
async def review_runtime_candidates(
    request: Request,
    model_id: str | None = Query(default=None, min_length=1, max_length=512),
    task: str | None = Query(default=None, min_length=1, max_length=128),
    source_kind: str | None = Query(default=None, min_length=1, max_length=32),
    revision: str | None = Query(default=None, min_length=1, max_length=71),
    artifact_id: str | None = Query(default=None, min_length=1, max_length=512),
    runtime_id: str | None = Query(default=None, min_length=1, max_length=128),
):
    """Return exact trusted candidates for a canonical model source selector."""
    provider = _candidate_provider(request)
    source_scoped = source_kind is not None
    if source_scoped:
        if model_id is None or source_kind not in {
            "hugging_face",
            "ollama",
            "local_file",
        }:
            raise HTTPException(
                status_code=422, detail={"code": "MODEL_SOURCE_SELECTOR_INVALID"}
            )
    elif revision is not None or artifact_id is not None:
        raise HTTPException(
            status_code=422, detail={"code": "MODEL_SOURCE_KIND_REQUIRED"}
        )
    elif (model_id is None) != (task is None):
        raise HTTPException(
            status_code=422, detail={"code": "MODEL_ID_AND_TASK_REQUIRED_TOGETHER"}
        )
    if task is not None and not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", task):
        raise HTTPException(status_code=422, detail={"code": "MODEL_TASK_INVALID"})
    if runtime_id is not None and not re.fullmatch(
        r"[a-z0-9][a-z0-9._-]{0,127}", runtime_id
    ):
        raise HTTPException(status_code=422, detail={"code": "RUNTIME_ID_INVALID"})
    compatibility = None
    source_identity = None
    try:
        runtime_scoped_review = getattr(provider, "list_reviews_for_runtime", None)
        if runtime_id in {
            "diffusers",
            "llama.cpp-cli",
            "stable-diffusion.cpp",
        } and callable(runtime_scoped_review):
            reviews = await runtime_scoped_review(runtime_id)
        else:
            reviews = await provider.list_reviews()
        if not isinstance(reviews, tuple):
            raise RuntimeConsentWorkflowError("trusted_runtime_review_list_required")
        if source_scoped:
            # Reuse the exact T3 selector, approved-root inspection, signed-profile,
            # measured-target and adapter/installability decision. Never duplicate
            # model-source resolution or accept a Desktop path here.
            from api.native_inference import (
                ModelRuntimeCompatibilityPayload,
                inspect_managed_model_runtime_compatibility,
            )

            compatibility = await inspect_managed_model_runtime_compatibility(
                ModelRuntimeCompatibilityPayload(
                    model_id=model_id,
                    task=task,
                    source_kind=source_kind,
                    revision=revision,
                    artifact_id=artifact_id,
                ),
                request,
            )
            expected_source_identity = {
                "source_kind": source_kind,
                "revision": revision,
                "artifact_id": artifact_id,
            }
            if compatibility.get("source_identity") != expected_source_identity:
                raise HTTPException(
                    status_code=409, detail={"code": "MODEL_SOURCE_IDENTITY_CHANGED"}
                )
            source_identity = {
                **expected_source_identity,
                "model_id": model_id,
            }
            compatible_identities = set()
            compatible_candidates = compatibility.get("candidates")
            for item in (
                compatible_candidates if isinstance(compatible_candidates, list) else ()
            ):
                if (
                    not isinstance(item, dict)
                    or item.get("installable") is not True
                    or item.get("inference_adapter_available") is not True
                    or type(item.get("manifest_sequence")) is not int
                    or item["manifest_sequence"] <= 0
                    or not isinstance(item.get("manifest_sha256"), str)
                    or not re.fullmatch(r"[0-9a-f]{64}", item["manifest_sha256"])
                    or not isinstance(item.get("runtime_id"), str)
                    or not isinstance(item.get("version"), str)
                    or not isinstance(item.get("target"), list)
                    or len(item["target"]) != 4
                    or any(not isinstance(part, str) for part in item["target"])
                    or not isinstance(item.get("candidate_fingerprint"), str)
                    or not re.fullmatch(r"[0-9a-f]{64}", item["candidate_fingerprint"])
                ):
                    continue
                compatible_identities.add(
                    (
                        item["manifest_sequence"],
                        item["manifest_sha256"],
                        item["runtime_id"],
                        item["version"],
                        tuple(item["target"]),
                        item["candidate_fingerprint"],
                    )
                )
            reviews = tuple(
                review
                for review in reviews
                if (
                    review.identity.manifest_sequence,
                    review.identity.manifest_sha256,
                    review.identity.runtime_id,
                    review.identity.version,
                    review.identity.target,
                    review.identity.candidate_fingerprint,
                )
                in compatible_identities
            )
        elif model_id is not None and task is not None:
            # Backward-compatible managed-GGUF selector for existing clients.
            from api.native_inference import list_managed_gguf_models

            inventory = await list_managed_gguf_models()
            models = inventory.get("models") if isinstance(inventory, dict) else None
            selected = (
                next(
                    (
                        item
                        for item in models
                        if isinstance(item, dict) and item.get("model_id") == model_id
                    ),
                    None,
                )
                if isinstance(models, list)
                else None
            )
            if selected is None:
                raise HTTPException(
                    status_code=404, detail={"code": "MANAGED_MODEL_NOT_FOUND"}
                )
            if not isinstance(selected.get("path"), str):
                raise HTTPException(
                    status_code=409,
                    detail={"code": "MODEL_PRIMARY_ARTIFACT_UNRESOLVED"},
                )
            metadata = selected.get("model_metadata")
            source_task = selected.get("task")
            if source_task is None and isinstance(metadata, dict):
                source_task = metadata.get("pipeline_tag")
            if source_task is not None:
                if not isinstance(source_task, str) or not re.fullmatch(
                    r"[a-z][a-z0-9._-]{0,127}", source_task
                ):
                    raise HTTPException(
                        status_code=409, detail={"code": "MODEL_TASK_METADATA_INVALID"}
                    )
                if task != source_task:
                    raise HTTPException(
                        status_code=409, detail={"code": "MODEL_TASK_SOURCE_MISMATCH"}
                    )
                selected_task = source_task
            else:
                selected_task = task
            compatibility = await provider.inspect_model_compatibility(
                selected["path"],
                task=selected_task,
            )
            model_compatibility = compatibility.get("model", {})
            model_format = (
                model_compatibility.get("format")
                if isinstance(model_compatibility, dict)
                else selected.get("format")
            )
            adapters = getattr(
                request.app.state, "managed_runtime_inference_adapters", None
            )
            compatible_identities = set()
            for item in compatibility.get("candidates", []):
                if not isinstance(item, dict) or not isinstance(model_format, str):
                    continue
                adapter = (
                    adapters.resolve(
                        item.get("runtime_id"),
                        model_format=model_format,
                        task=selected_task,
                    )
                    if callable(getattr(adapters, "resolve", None))
                    and isinstance(item.get("runtime_id"), str)
                    else None
                )
                if adapter is not None:
                    compatible_identities.add(
                        (
                            item["runtime_id"],
                            item["version"],
                            tuple(item["target"]),
                            item["candidate_fingerprint"],
                        )
                    )
            reviews = tuple(
                review
                for review in reviews
                if (
                    review.identity.runtime_id,
                    review.identity.version,
                    review.identity.target,
                    review.identity.candidate_fingerprint,
                )
                in compatible_identities
            )
        if runtime_id is not None:
            reviews = tuple(
                review for review in reviews if review.identity.runtime_id == runtime_id
            )
        candidates = _session_manager(request).create(
            reviews,
            source_identity=source_identity,
            task=task if source_identity is not None else None,
        )
    except HTTPException:
        raise
    except Exception as exc:
        # Provider errors are already sanitized stable reason codes. Preserve
        # them for the Runtime-scoped Desktop review instead of hiding host or
        # storage prerequisite failures behind an empty-candidate message.
        reason_code = str(exc)
        if not re.fullmatch(r"[a-z0-9_]{1,96}", reason_code):
            reason_code = "runtime_candidate_review_unavailable"
        raise HTTPException(
            status_code=503,
            detail={"code": reason_code.upper()},
        ) from exc
    return {
        "candidates": candidates,
        "model_compatibility": compatibility,
        "source_identity": source_identity,
        "consent_required": True,
        "download_started": False,
        "install_started": False,
    }


class ComfyUIDirectInstallPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    bundle_path: StrictStr = Field(min_length=1, max_length=4096)
    bundle_sha256: StrictStr = Field(pattern=r"^[0-9a-f]{64}$")


@router.post("/comfyui-direct-upstream-acquire")
async def acquire_comfyui_direct_upstream(request: Request, response: Response):
    """Start a durable official-source and offline-wheelhouse acquisition."""
    import hashlib

    from agent.inference.comfyui_direct_upstream import download_offline_bundle
    from agent.inference.managed_storage import ManagedInferenceStorage

    storage = ManagedInferenceStorage.from_environment()
    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations

    async def runner(_operation_id, cancel_event, report_progress):
        result = await download_offline_bundle(
            storage.app_state_root / "comfyui-upstream-bundles",
            progress_callback=report_progress,
            cancel_event=cancel_event,
        )
        return {
            "status": "downloaded",
            "revision": result["revision"],
            "bundle_sha256": result["bundle_sha256"],
            "wheel_count": result["wheel_count"],
            "size_bytes": result["size_bytes"],
        }

    try:
        operation = manager.start(
            runtime_id="comfyui",
            version="official-upstream",
            candidate_fingerprint=hashlib.sha256(
                b"comfyui-direct-upstream-acquisition-v1"
            ).hexdigest(),
            runner=runner,
        )
    except RuntimeError as exc:
        code = str(exc)
        status = 409 if code == "runtime_install_already_in_progress" else 503
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
    response.status_code = 202
    return {
        "status": "acquiring",
        "operation_id": operation["operation_id"],
        "operation": operation,
    }


@router.get("/comfyui-direct-upstream-acquire/{operation_id}/result")
async def get_comfyui_direct_upstream_acquisition_result(
    operation_id: str, request: Request
):
    """Return the verified bundle path only to the authenticated local Desktop."""
    import hashlib
    from pathlib import Path

    from agent.inference.managed_storage import ManagedInferenceStorage

    if not isinstance(operation_id, str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", operation_id
    ):
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations
    try:
        operation = manager.get(operation_id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}
        ) from exc
    if operation is None or operation.get("runtime_id") != "comfyui":
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    if operation.get("status") in {"queued", "running"}:
        raise HTTPException(
            status_code=409, detail={"code": "COMFYUI_ACQUISITION_NOT_COMPLETE"}
        )
    if operation.get("status") != "completed" or not isinstance(
        operation.get("result"), dict
    ):
        code = operation.get("error_code") or "COMFYUI_DIRECT_ACQUISITION_FAILED"
        raise HTTPException(status_code=503, detail={"code": code})
    result = operation["result"]
    revision = result.get("revision")
    expected_digest = result.get("bundle_sha256")
    if (
        not isinstance(revision, str)
        or not re.fullmatch(r"[0-9a-f]{40}", revision)
        or not isinstance(expected_digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", expected_digest)
    ):
        raise HTTPException(
            status_code=503, detail={"code": "COMFYUI_ACQUISITION_RESULT_INVALID"}
        )
    storage = ManagedInferenceStorage.from_environment()
    bundle = (
        Path(storage.app_state_root)
        / "comfyui-upstream-bundles"
        / (f"comfyui-{revision[:12]}-macos-arm64-offline.zip")
    )
    if bundle.parent.is_symlink() or bundle.is_symlink() or not bundle.is_file():
        raise HTTPException(
            status_code=503, detail={"code": "COMFYUI_ACQUISITION_BUNDLE_MISSING"}
        )
    expected_size = result.get("size_bytes")
    actual_size = bundle.stat().st_size
    if (
        isinstance(expected_size, bool)
        or not isinstance(expected_size, int)
        or expected_size < 1
        or expected_size > 12 * 1024**3
        or actual_size != expected_size
    ):
        raise HTTPException(
            status_code=503, detail={"code": "COMFYUI_ACQUISITION_BUNDLE_SIZE_MISMATCH"}
        )

    def file_digest() -> str:
        digest = hashlib.sha256()
        with bundle.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    if await asyncio.to_thread(file_digest) != expected_digest:
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_ACQUISITION_BUNDLE_DIGEST_MISMATCH"},
        )
    return {
        "status": "downloaded",
        "bundle_path": str(bundle),
        "bundle_sha256": expected_digest,
        "revision": revision,
        "wheel_count": result.get("wheel_count"),
        "size_bytes": result.get("size_bytes"),
        "offline_install_available": True,
    }


@router.post("/comfyui-direct-upstream-install")
async def install_comfyui_direct_upstream(
    payload: ComfyUIDirectInstallPayload, request: Request
):
    """Install a downloaded ComfyUI bundle without contacting the network."""
    import asyncio
    from pathlib import Path

    from agent.inference.comfyui_direct_upstream import (
        ComfyUIDirectInstallError,
        install_offline_bundle,
    )
    from agent.inference.managed_storage import ManagedInferenceStorage

    try:
        storage = ManagedInferenceStorage.from_environment()
        storage.provision()
        bundle_root = storage.app_state_root / "comfyui-upstream-bundles"
        bundle = Path(payload.bundle_path).expanduser()
        if (
            not bundle.is_absolute()
            or bundle.is_symlink()
            or bundle.resolve().parent != bundle_root.resolve()
        ):
            raise ComfyUIDirectInstallError("comfyui_bundle_path_invalid")
        target_root = storage.runtime_root / "comfyui-direct-upstream"
        result = await asyncio.to_thread(
            install_offline_bundle,
            bundle,
            target_root,
            expected_bundle_sha256=payload.bundle_sha256,
        )
        import hashlib
        from datetime import UTC, datetime

        from agent.inference.runtime_registry import (
            ManagedRuntimeRegistry,
            PlatformTarget,
            RuntimeRecord,
        )

        def _bundle_digest() -> str:
            digest = hashlib.sha256()
            with bundle.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            return digest.hexdigest()

        bundle_digest = await asyncio.to_thread(_bundle_digest)
        fingerprint = hashlib.sha256(
            ("comfyui:" + str(result["revision"]) + ":" + bundle_digest).encode("utf-8")
        ).hexdigest()
        record = RuntimeRecord(
            runtime_id="comfyui",
            version=str(result["revision"]),
            target=PlatformTarget("darwin", "arm64", "metal", "macos-arm64"),
            package_sha256=None,
            manifest_sequence=None,
            manifest_sha256=None,
            candidate_fingerprint=fingerprint,
            package_directory=target_root.name,
            entrypoint="venv/bin/python",
            installed_at=datetime.now(UTC).isoformat(),
            active=False,
            installed_packages=(),
            source_kind="comfyui_offline_bundle",
            python_version="3.13",
            bundle_fingerprint=fingerprint,
            bundle_sha256=bundle_digest,
            bundle_size_bytes=bundle.stat().st_size,
        )
        await asyncio.to_thread(
            ManagedRuntimeRegistry(storage.app_state_root).register, record
        )
        return {"status": "installed", **result, "registered": True}
    except Exception as exc:
        code = str(exc).strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{1,96}", code):
            code = "comfyui_direct_install_failed"
        raise HTTPException(status_code=503, detail={"code": code.upper()}) from exc


@router.post("/comfyui-unsigned-offline-bundle-review")
async def review_comfyui_unsigned_offline_bundle(
    payload: RuntimeOfflineComfyUIBundleReviewPayload,
    request: Request,
):
    """Import and verify one unsigned ComfyUI archive, then create a non-installable review."""
    provider = _candidate_provider(request)
    review_method = getattr(provider, "review_comfyui_unsigned_offline_bundle", None)
    if not callable(review_method):
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_UNSIGNED_BUNDLE_REVIEW_UNAVAILABLE"},
        )
    try:
        review = await review_method(payload.archive_path, payload.archive_sha256)
        if not isinstance(review, RuntimeConsentReview):
            raise RuntimeConsentWorkflowError("trusted_runtime_review_required")
        candidates = _session_manager(request).create((review,))
    except HTTPException:
        raise
    except Exception as exc:
        code = str(exc).strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{1,96}", code):
            code = "comfyui_unsigned_bundle_review_unavailable"
        raise HTTPException(
            status_code=503,
            detail={"code": code.upper()},
        ) from exc
    return {
        "candidates": candidates,
        "consent_required": True,
        "publisher_identity_verified": False,
        "signed_candidate_bound": False,
        "installable": False,
        "download_started": False,
        "install_started": False,
    }


@router.post("/diffusers-offline-bundle-review")
async def review_diffusers_offline_bundle(
    payload: RuntimeOfflineDiffusersBundleReviewPayload,
    request: Request,
):
    """Persist, verify and create a consent review for one transferred ZIP."""
    provider = _candidate_provider(request)
    review_method = getattr(provider, "review_diffusers_offline_bundle", None)
    if not callable(review_method):
        raise HTTPException(
            status_code=503,
            detail={"code": "DIFFUSERS_OFFLINE_BUNDLE_REVIEW_UNAVAILABLE"},
        )
    try:
        review = await review_method(
            payload.archive_path,
            payload.archive_sha256,
        )
        if not isinstance(review, RuntimeConsentReview):
            raise RuntimeConsentWorkflowError("trusted_runtime_review_required")
        candidates = _session_manager(request).create((review,))
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise
        code = str(exc).strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{1,96}", code):
            code = "diffusers_offline_bundle_review_unavailable"
        raise HTTPException(
            status_code=503,
            detail={"code": code.upper()},
        ) from exc
    return {
        "candidates": candidates,
        "consent_required": True,
        "download_started": False,
        "install_started": False,
        "activation_started": False,
    }


@router.post("/extension-review")
async def review_signed_runtime_extension_candidate(
    payload: RuntimeExtensionCandidateReviewPayload,
    request: Request,
):
    """Bind publisher-signed descriptors to one current signed UMRMP v2 candidate."""
    from agent.inference.runtime_consent_provider import (
        RuntimeConsentCandidateProviderError,
    )
    from agent.inference.runtime_extension_contract import MAX_DESCRIPTOR_BYTES
    from agent.inference.runtime_extension_descriptor_trust import (
        RuntimeExtensionDescriptorTrustError,
    )
    from agent.inference.runtime_extension_discovery import (
        RuntimeExtensionDiscoveryError,
        RuntimeExtensionDiscoveryService,
    )
    from agent.inference.runtime_extension_resolution import RuntimePlanError
    from agent.inference.runtime_extension_umrmp_bridge import (
        RuntimeExtensionUMRMPBridgeError,
    )

    provider = _candidate_provider(request)
    policy = getattr(
        request.app.state, "runtime_extension_descriptor_trust_policy", None
    )
    registry = getattr(request.app.state, "runtime_extension_source_connectors", None)
    discovery = getattr(request.app.state, "runtime_extension_discovery_service", None)
    if (
        policy is None
        or not callable(getattr(policy, "verify", None))
        or registry is None
        or not callable(getattr(registry, "allows_source", None))
        or not isinstance(discovery, RuntimeExtensionDiscoveryService)
        or not callable(getattr(provider, "resolve_extension_candidate", None))
    ):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_EXTENSION_UMRMP_BRIDGE_UNAVAILABLE"},
        )

    verified = []
    identities = set()
    descriptor_ids = set()
    total_payload_bytes = 0
    root_descriptor = None
    try:
        for item in payload.descriptors:
            encoded = item.payload_base64url
            if not re.fullmatch(r"[A-Za-z0-9_-]+", encoded):
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_payload_encoding_invalid"
                )
            try:
                raw = base64.b64decode(
                    encoded + "=" * (-len(encoded) % 4),
                    altchars=b"-_",
                    validate=True,
                )
            except (binascii.Error, ValueError) as exc:
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_payload_encoding_invalid"
                ) from exc
            total_payload_bytes += len(raw)
            if (
                not raw
                or len(raw) > MAX_DESCRIPTOR_BYTES
                or total_payload_bytes > 4 * 1024 * 1024
                or base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != encoded
            ):
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_payload_encoding_invalid"
                )
            signed = await asyncio.to_thread(
                policy.verify, raw, item.signature.model_dump()
            )
            descriptor = signed.descriptor
            identity = (descriptor.runtime_id, descriptor.version)
            if descriptor.descriptor_id in descriptor_ids:
                raise RuntimeExtensionDescriptorTrustError("descriptor_id_ambiguous")
            descriptor_ids.add(descriptor.descriptor_id)
            if identity in identities:
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_dependency_identity_ambiguous"
                )
            identities.add(identity)
            if not registry.allows_source(
                descriptor.source_kind,
                descriptor.source_origin,
                descriptor.source_repository,
            ):
                raise RuntimeExtensionDescriptorTrustError(
                    "descriptor_source_origin_not_registered"
                )
            verified.append(signed)
            if descriptor.descriptor_id == payload.root_descriptor_id:
                root_descriptor = signed

        if root_descriptor is None:
            raise RuntimeExtensionDescriptorTrustError(
                "root_descriptor_not_in_signed_set"
            )
        plan = await asyncio.to_thread(
            discovery.compile_plan,
            [item.descriptor for item in verified],
            runtime_id=root_descriptor.descriptor.runtime_id,
            version=root_descriptor.descriptor.version,
        )
        planned_identities = {
            (item.descriptor.runtime_id, item.descriptor.version)
            for item in plan.runtimes
        }
        if planned_identities != identities:
            raise RuntimePlanError("runtime_extension_descriptor_set_unreferenced")
        if not plan.installable:
            raise RuntimePlanError("runtime_extension_plan_not_installable")
        review = await asyncio.to_thread(
            provider.resolve_extension_candidate,
            root_descriptor,
            plan,
        )
        candidates = _session_manager(request).create((review,))
    except HTTPException:
        raise
    except (
        RuntimeExtensionDescriptorTrustError,
        RuntimeExtensionDiscoveryError,
        RuntimePlanError,
        RuntimeExtensionUMRMPBridgeError,
    ) as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": str(exc).upper()},
        ) from exc
    except RuntimeConsentCandidateProviderError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": str(exc).upper()},
        ) from exc
    except RuntimeConsentWorkflowError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": str(exc).upper()},
        ) from exc
    return {
        "candidates": candidates,
        "descriptor_id": root_descriptor.descriptor.descriptor_id,
        "publisher_id": root_descriptor.descriptor.publisher_id,
        "signing_key_id": root_descriptor.signing_key_id,
        "descriptor_sha256": root_descriptor.payload_sha256,
        "descriptor_signature_verified": True,
        "manifest_signature_verified": True,
        "manifest_replay_checked": True,
        "candidate_binding_verified": True,
        "consent_required": True,
        "download_started": False,
        "install_started": False,
        "activation_started": False,
    }


@router.post("/comfyui/node-package-review")
async def review_comfyui_node_package_set(
    payload: ComfyUINodePackageReviewPayload,
    request: Request,
):
    """Create a short-lived UMRP review for an exact admitted ComfyUI node closure."""
    from agent.inference.comfyui_umrp_service import ComfyUIUMRPServiceError

    service = _comfyui_umrp_service(request)
    try:
        root_ids = tuple(payload.root_package_ids)
        review, context = await asyncio.to_thread(
            service.create_review,
            runtime_version=payload.runtime_version,
            root_package_ids=root_ids,
        )
        candidates = _session_manager(request).create(
            (review,),
            contexts=(context,),
        )
    except ComfyUIUMRPServiceError as exc:
        code = str(exc).upper()
        status = 409 if "STALE" in code or "DRIFT" in code else 422
        raise HTTPException(status_code=status, detail={"code": code}) from exc
    except RuntimeConsentWorkflowError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": str(exc).upper()},
        ) from exc
    return {
        "candidates": candidates,
        "consent_required": True,
        "download_started": False,
        "install_started": False,
        "activation_started": False,
        "generation_enabled": False,
    }


@router.post("/decisions")
async def decide_runtime_candidate(
    payload: RuntimeConsentDecisionPayload,
    request: Request,
    response: Response,
):
    """Record one short-lived decision after server-side candidate re-resolution."""
    provider = _candidate_provider(request)
    session = _session_manager(request).take(payload.review_id)
    if session is None:
        raise HTTPException(
            status_code=409, detail={"code": "RUNTIME_CONSENT_REVIEW_EXPIRED"}
        )
    try:
        if session.comfyui_context is not None:
            from agent.inference.comfyui_umrp_service import ComfyUIUMRPServiceError

            service = _comfyui_umrp_service(request)
            try:
                current = await asyncio.to_thread(
                    service.resolve_current,
                    session.comfyui_context,
                )
            except ComfyUIUMRPServiceError:
                current = None
        else:
            current = await provider.resolve_current(session.review.identity)
        if current is not None and not isinstance(current, RuntimeConsentReview):
            raise RuntimeConsentWorkflowError("trusted_runtime_review_required")
        if (
            payload.action == "approve"
            and current is not None
            and session.source_identity is not None
        ):
            # Recheck the exact model/source compatibility at decision time. A
            # valid runtime candidate cannot be approved through a stale or
            # substituted Downloaded Models source selector.
            from api.native_inference import (
                ModelRuntimeCompatibilityPayload,
                inspect_managed_model_runtime_compatibility,
            )

            source = session.source_identity
            try:
                compatibility = await inspect_managed_model_runtime_compatibility(
                    ModelRuntimeCompatibilityPayload(
                        model_id=source["model_id"],
                        source_kind=source["source_kind"],
                        revision=source["revision"],
                        artifact_id=source["artifact_id"],
                        task=session.task,
                    ),
                    request,
                )
            except HTTPException as exc:
                if exc.status_code in {404, 409, 422}:
                    current = None
                else:
                    raise
            else:
                expected_source_identity = {
                    "source_kind": source["source_kind"],
                    "revision": source["revision"],
                    "artifact_id": source["artifact_id"],
                }
                candidate_items = compatibility.get("candidates")
                matching_candidate = isinstance(candidate_items, list) and any(
                    isinstance(item, dict)
                    and item.get("installable") is True
                    and item.get("inference_adapter_available") is True
                    and item.get("manifest_sequence")
                    == session.review.identity.manifest_sequence
                    and item.get("manifest_sha256")
                    == session.review.identity.manifest_sha256
                    and item.get("runtime_id") == session.review.identity.runtime_id
                    and item.get("version") == session.review.identity.version
                    and item.get("target") == list(session.review.identity.target)
                    and item.get("candidate_fingerprint")
                    == session.review.identity.candidate_fingerprint
                    for item in candidate_items
                )
                if (
                    compatibility.get("source_identity") != expected_source_identity
                    or not matching_candidate
                ):
                    current = None
        store = _decision_store()
        decision = store.decide(
            reviewed=session.review,
            current=current,
            submitted_identity=session.review.identity,
            action=payload.action,
            explicit_update_approval=(
                payload.explicit_update_approval
                or (
                    payload.action == "approve"
                    and session.review.identity.source_kind
                    in {"direct_upstream_pypi", "direct_upstream_release"}
                    and session.review.is_update
                )
            ),
        )
    except RuntimeConsentWorkflowError as exc:
        code = str(exc)
        status = (
            409
            if code
            in {
                "explicit_update_approval_required",
                "runtime_candidate_review_metadata_incomplete",
            }
            else 422
        )
        raise HTTPException(status_code=status, detail={"code": code.upper()}) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_CONSENT_UNAVAILABLE"}
        ) from exc

    if decision.action != "approve":
        return {
            "decision_id": decision.decision_id,
            "status": decision.action,
            "manifest_sequence": decision.identity.manifest_sequence,
            "manifest_sha256": decision.identity.manifest_sha256,
            "candidate_fingerprint": decision.identity.candidate_fingerprint,
            "source_kind": decision.identity.source_kind,
            **(
                {
                    "bundle_fingerprint": decision.identity.bundle_fingerprint,
                    "archive_sha256": decision.identity.archive_sha256,
                    "archive_size_bytes": decision.identity.archive_size_bytes,
                    "python_version": decision.identity.python_version,
                }
                if decision.identity.source_kind == "offline_bundle"
                else {}
            ),
            "runtime_id": decision.identity.runtime_id,
            "version": decision.identity.version,
            "expires_at": decision.expires_at.isoformat(),
            "explicit_update_approval": decision.explicit_update_approval,
            "installed_version": decision.installed_version,
            "operation_started": False,
            "download_started": False,
            "install_started": False,
            "activation_started": False,
        }

    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations
    if session.comfyui_context is not None:
        service = _comfyui_umrp_service(request)

        async def comfyui_runner(_operation_id, cancel_event, report_progress):
            return await service.install_approved(
                context=session.comfyui_context,
                decision_id=decision.decision_id,
                decision_store=store,
                cancel_event=cancel_event,
                progress=report_progress,
            )

        try:
            operation = manager.start(
                runtime_id=decision.identity.runtime_id,
                version=decision.identity.version,
                candidate_fingerprint=decision.identity.candidate_fingerprint,
                runner=comfyui_runner,
            )
        except RuntimeError as exc:
            code = str(exc)
            status = 409 if code == "runtime_install_already_in_progress" else 503
            raise HTTPException(
                status_code=status,
                detail={"code": code.upper()},
            ) from exc
        response.status_code = 202
        return {
            "decision_id": decision.decision_id,
            "status": "installing",
            "operation_id": operation["operation_id"],
            "operation": operation,
            "manifest_sequence": decision.identity.manifest_sequence,
            "manifest_sha256": decision.identity.manifest_sha256,
            "candidate_fingerprint": decision.identity.candidate_fingerprint,
            "runtime_id": decision.identity.runtime_id,
            "version": decision.identity.version,
            "expires_at": decision.expires_at.isoformat(),
            "explicit_update_approval": decision.explicit_update_approval,
            "installed_version": decision.installed_version,
            "operation_started": True,
            "download_started": False,
            "install_started": False,
            "activation_started": False,
            "generation_enabled": False,
        }

    async def runner(_operation_id, cancel_event, report_progress):
        if cancel_event.is_set():
            raise RuntimeError("runtime_install_cancelled")
        report_progress({"stage": "validating", "completed": 0, "total": 1})
        installed_records = await provider.install_approved(
            decision.decision_id,
            checkpoint=report_progress,
            cancelled=cancel_event.is_set,
        )
        if not installed_records or any(
            not isinstance(getattr(item, "runtime_id", None), str)
            or not isinstance(getattr(item, "version", None), str)
            for item in installed_records
        ):
            raise RuntimeError("runtime_install_result_invalid")
        root_records = [
            item
            for item in installed_records
            if item.runtime_id == decision.identity.runtime_id
            and item.version == decision.identity.version
            and getattr(item, "candidate_fingerprint", None)
            == decision.identity.candidate_fingerprint
        ]
        if len(root_records) != 1:
            raise RuntimeError("runtime_install_root_record_invalid")
        if decision.identity.source_kind == "direct_upstream_release":
            root = root_records[0]
            if (
                len(installed_records) != 1
                or getattr(root, "source_kind", None) != "direct_upstream_release"
                or getattr(root, "release_repository", None)
                != decision.identity.release_repository
                or getattr(root, "release_tag", None) != decision.identity.release_tag
                or getattr(root, "asset_name", None) != decision.identity.asset_name
                or getattr(root, "asset_url", None) != decision.identity.asset_url
                or getattr(root, "asset_size_bytes", None)
                != decision.identity.asset_size_bytes
                or getattr(root, "candidate_fingerprint", None)
                != decision.identity.candidate_fingerprint
                or not isinstance(getattr(root, "asset_sha256", None), str)
                or not re.fullmatch(r"[0-9a-f]{64}", root.asset_sha256)
                or getattr(root, "entrypoint", None) is None
            ):
                raise RuntimeError("runtime_install_release_provenance_invalid")
        if decision.identity.source_kind == "offline_bundle":
            root = root_records[0]
            package_versions = dict(getattr(root, "installed_packages", ()))
            required_roots = {"torch", "diffusers", "transformers", "accelerate"}
            if (
                len(installed_records) != 1
                or getattr(root, "source_kind", None) != "offline_bundle"
                or getattr(root, "bundle_fingerprint", None)
                != decision.identity.bundle_fingerprint
                or getattr(root, "bundle_sha256", None)
                != decision.identity.archive_sha256
                or getattr(root, "bundle_size_bytes", None)
                != decision.identity.archive_size_bytes
                or getattr(root, "python_version", None)
                != decision.identity.python_version
                or not required_roots.issubset(package_versions)
                or package_versions.get("diffusers") != decision.identity.version
            ):
                raise RuntimeError("diffusers_offline_install_provenance_invalid")
        if decision.identity.source_kind == "direct_upstream_pypi":
            root = root_records[0]
            package_versions = dict(getattr(root, "installed_packages", ()))
            direct_package_roots = {
                "openvino": (
                    {"openvino", "openvino-genai", "openvino-tokenizers"},
                    "openvino",
                ),
                "mlx-lm": ({"mlx-lm"}, "mlx-lm"),
                "diffusers": (
                    {"torch", "diffusers", "transformers", "accelerate"},
                    "diffusers",
                ),
            }
            root_contract = direct_package_roots.get(decision.identity.runtime_id)
            if (
                len(installed_records) != 1
                or getattr(root, "source_kind", None) != "direct_upstream_pypi"
                or root_contract is None
                or not root_contract[0].issubset(package_versions)
                or package_versions.get(root_contract[1]) != decision.identity.version
            ):
                raise RuntimeError("runtime_install_package_map_invalid")
        # Returning from the installer means the inactive registry publication
        # committed. A later cancellation request must not rewrite that success.
        return {
            "status": "installed",
            "runtime_id": decision.identity.runtime_id,
            "version": decision.identity.version,
            "candidate_fingerprint": decision.identity.candidate_fingerprint,
            "source_kind": decision.identity.source_kind,
            **(
                {
                    "bundle_fingerprint": decision.identity.bundle_fingerprint,
                    "archive_sha256": decision.identity.archive_sha256,
                    "archive_size_bytes": decision.identity.archive_size_bytes,
                    "python_version": decision.identity.python_version,
                }
                if decision.identity.source_kind == "offline_bundle"
                else {}
            ),
            "installed_packages": [
                {
                    "runtime_id": item.runtime_id,
                    "version": item.version,
                    **(
                        {"packages": dict(item.installed_packages)}
                        if getattr(item, "installed_packages", ())
                        else {}
                    ),
                }
                for item in installed_records
            ],
            "download_started": (
                decision.identity.source_kind != "direct_upstream_pypi"
                and decision.identity.source_kind != "offline_bundle"
            )
            or (
                decision.identity.source_kind == "direct_upstream_pypi"
                and decision.identity.runtime_id == "diffusers"
            ),
            "installation_enabled": True,
            "generation_enabled": False,
        }

    try:
        operation = manager.start(
            runtime_id=decision.identity.runtime_id,
            version=decision.identity.version,
            candidate_fingerprint=decision.identity.candidate_fingerprint,
            runner=runner,
        )
    except RuntimeError as exc:
        code = str(exc)
        status = 409 if code == "runtime_install_already_in_progress" else 503
        raise HTTPException(
            status_code=status,
            detail={"code": code.upper()},
        ) from exc

    response.status_code = 202
    return {
        "decision_id": decision.decision_id,
        "status": "installing",
        "operation_id": operation["operation_id"],
        "operation": operation,
        "manifest_sequence": decision.identity.manifest_sequence,
        "manifest_sha256": decision.identity.manifest_sha256,
        "candidate_fingerprint": decision.identity.candidate_fingerprint,
        "source_kind": decision.identity.source_kind,
        **(
            {
                "bundle_fingerprint": decision.identity.bundle_fingerprint,
                "archive_sha256": decision.identity.archive_sha256,
                "archive_size_bytes": decision.identity.archive_size_bytes,
                "python_version": decision.identity.python_version,
            }
            if decision.identity.source_kind == "offline_bundle"
            else {}
        ),
        "runtime_id": decision.identity.runtime_id,
        "version": decision.identity.version,
        "expires_at": decision.expires_at.isoformat(),
        "explicit_update_approval": decision.explicit_update_approval,
        "installed_version": decision.installed_version,
        "operation_started": True,
        "download_started": False,
        "install_started": False,
        "activation_started": False,
    }


@router.get("/operations")
async def get_latest_runtime_install_operation(request: Request):
    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations
    try:
        operation = manager.latest()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}
        ) from exc
    return {"operation": operation}


@router.get("/operations/{operation_id}")
async def get_runtime_install_operation(operation_id: str, request: Request):
    if not isinstance(operation_id, str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        operation_id,
    ):
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations
    try:
        operation = manager.get(operation_id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}
        ) from exc
    if operation is None:
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    return {"operation": operation}


@router.post("/operations/{operation_id}/cancel")
async def cancel_runtime_install_operation(operation_id: str, request: Request):
    if not isinstance(operation_id, str) or not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        operation_id,
    ):
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    manager = getattr(request.app.state, "runtime_install_operations", None)
    if manager is None:
        manager = runtime_install_operations
    try:
        operation = manager.request_cancel(operation_id)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503, detail={"code": "RUNTIME_OPERATION_STATE_UNAVAILABLE"}
        ) from exc
    if operation is None:
        raise HTTPException(
            status_code=404, detail={"code": "RUNTIME_OPERATION_NOT_FOUND"}
        )
    return {"operation": operation}
