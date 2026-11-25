"""Authenticated Runtime Extension package review and capability-consent API."""
from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import json
import re
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr

from agent.inference.runtime_extension_discovery import (
    RuntimeExtensionDiscoveryError,
    RuntimeExtensionDiscoveryService,
)
from agent.inference.runtime_extension_host import (
    RuntimeExtensionError,
    RuntimeExtensionHost,
    VerifiedRuntimeExtension,
    parse_runtime_extension_manifest,
)
from agent.inference.runtime_extension_package import (
    MAX_EXTENSION_ARCHIVE_BYTES,
    parse_runtime_extension_package,
)
from agent.inference.runtime_extension_package_store import (
    RuntimeExtensionPackageStore,
    RuntimeExtensionPackageStoreError,
)
from agent.inference.runtime_extension_runtime import (
    RuntimeExtensionModelAdapterBinding,
    RuntimeExtensionStateError,
    RuntimeExtensionStateStore,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/runtime-extensions",
    tags=["runtime-extensions"],
    dependencies=[Depends(require_local_desktop_client)],
)
_SUPPORTED_CAPABILITIES = frozenset({
    "inference.custom_protocol",
    "inference.model_adapter",
})
_REVIEW_TTL = timedelta(minutes=10)
_MAX_REVIEWS = 32
_MAX_REVIEW_BYTES = 128 * 1024 * 1024
_MAX_EXTENSION_INPUT_BYTES = 256 * 1024
_MAX_DISPATCH_JSON_BYTES = ((MAX_EXTENSION_ARCHIVE_BYTES + 2) // 3) * 4 + 512 * 1024
_PROTOCOL_ID = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")


@dataclass(frozen=True, slots=True)
class _Review:
    extension: VerifiedRuntimeExtension
    manifest_payload: bytes
    signature_envelope: dict
    module: bytes
    package_bytes: bytes
    expires_at: datetime


class RuntimeExtensionReviewSessions:
    """Short-lived, bounded, server-owned review objects; package bytes never come from decisions."""

    def __init__(self) -> None:
        self._items: dict[str, _Review] = {}
        self._lock = threading.RLock()
        self.processing_semaphore = asyncio.Semaphore(1)

    def create(self, review: _Review) -> tuple[str, datetime]:
        now = datetime.now(UTC)
        with self._lock:
            self._items = {
                key: item for key, item in self._items.items() if item.expires_at > now
            }
            retained_review_bytes = sum(
                len(item.package_bytes) + len(item.module) + len(item.manifest_payload)
                for item in self._items.values()
            )
            incoming_review_bytes = (
                len(review.package_bytes) + len(review.module) + len(review.manifest_payload)
            )
            if (
                len(self._items) >= _MAX_REVIEWS
                or retained_review_bytes + incoming_review_bytes > _MAX_REVIEW_BYTES
            ):
                raise RuntimeExtensionStateError("extension_review_capacity_exceeded")
            review_id = uuid.uuid4().hex
            self._items[review_id] = review
            return review_id, review.expires_at

    def purge_expired(self) -> None:
        now = datetime.now(UTC)
        with self._lock:
            self._items = {
                key: item for key, item in self._items.items() if item.expires_at > now
            }

    def take(self, review_id: str) -> _Review | None:
        now = datetime.now(UTC)
        with self._lock:
            self._items = {
                key: item for key, item in self._items.items() if item.expires_at > now
            }
            return self._items.pop(review_id, None)


class RuntimeExtensionCapabilityRevocationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    extension_id: StrictStr = Field(min_length=3, max_length=128)
    version: StrictStr = Field(min_length=1, max_length=64)
    publisher_id: StrictStr = Field(min_length=1, max_length=128)
    signing_key_id: StrictStr = Field(min_length=1, max_length=128)
    module_sha256: StrictStr = Field(min_length=64, max_length=64)
    capability: StrictStr = Field(min_length=1, max_length=128)
    reason: StrictStr = Field(min_length=1, max_length=512)


class RuntimeExtensionConsentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    review_id: StrictStr = Field(min_length=32, max_length=32)
    action: Literal["approve", "decline"]
    capabilities: list[StrictStr] = Field(max_length=16)
    acknowledged_identity: StrictBool


def _extension_components(request: Request) -> tuple[RuntimeExtensionHost, RuntimeExtensionStateStore]:
    host = getattr(request.app.state, "runtime_extension_host", None)
    store = getattr(request.app.state, "runtime_extension_state_store", None)
    if not isinstance(host, RuntimeExtensionHost) or not isinstance(store, RuntimeExtensionStateStore):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_EXTENSION_TRUST_OR_STATE_UNAVAILABLE"},
        )
    return host, store


def _extension_state_store(request: Request) -> RuntimeExtensionStateStore:
    store = getattr(request.app.state, "runtime_extension_state_store", None)
    if not isinstance(store, RuntimeExtensionStateStore):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_EXTENSION_STATE_STORE_UNAVAILABLE"},
        )
    return store


def _sessions(request: Request) -> RuntimeExtensionReviewSessions:
    manager = getattr(request.app.state, "runtime_extension_review_sessions", None)
    if manager is None:
        manager = RuntimeExtensionReviewSessions()
        request.app.state.runtime_extension_review_sessions = manager
    return manager


async def _read_bounded_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            if int(declared) < 1 or int(declared) > MAX_EXTENSION_ARCHIVE_BYTES:
                raise HTTPException(status_code=413, detail={"code": "EXTENSION_PACKAGE_SIZE_INVALID"})
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={"code": "EXTENSION_PACKAGE_LENGTH_INVALID"}) from exc
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_EXTENSION_ARCHIVE_BYTES:
            raise HTTPException(status_code=413, detail={"code": "EXTENSION_PACKAGE_SIZE_INVALID"})
        chunks.extend(chunk)
    if not chunks:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_PACKAGE_REQUIRED"})
    return bytes(chunks)


def _reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


async def _read_dispatch_json(request: Request, *, dispatch: bool) -> tuple[dict[str, object], bytes | None, bytes | None]:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail={"code": "EXTENSION_DISPATCH_JSON_REQUIRED"})
    declared = request.headers.get("content-length")
    if declared is not None:
        try:
            if int(declared) < 1 or int(declared) > _MAX_DISPATCH_JSON_BYTES:
                raise HTTPException(status_code=413, detail={"code": "EXTENSION_DISPATCH_REQUEST_TOO_LARGE"})
        except ValueError as exc:
            raise HTTPException(status_code=400, detail={"code": "EXTENSION_DISPATCH_CONTENT_LENGTH_INVALID"}) from exc
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > _MAX_DISPATCH_JSON_BYTES:
            raise HTTPException(status_code=413, detail={"code": "EXTENSION_DISPATCH_REQUEST_TOO_LARGE"})
        chunks.extend(chunk)
    try:
        document = json.loads(
            bytes(chunks),
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json_number")),
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise HTTPException(status_code=400, detail={"code": "EXTENSION_DISPATCH_JSON_INVALID"}) from exc
    required = {"protocol_id", "input_base64"} if dispatch else {"protocol_id"}
    allowed = required | {"package_base64", "package_sha256"}
    if (
        not isinstance(document, dict)
        or not required.issubset(document)
        or not set(document).issubset(allowed)
        or (("package_base64" in document) == ("package_sha256" in document))
    ):
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_DISPATCH_PAYLOAD_INVALID"})
    protocol_id = document.get("protocol_id")
    package_encoded = document.get("package_base64")
    package_sha256 = document.get("package_sha256")
    input_encoded = document.get("input_base64") if dispatch else None
    if (
        not isinstance(protocol_id, str)
        or not _PROTOCOL_ID.fullmatch(protocol_id)
        or (
            "package_base64" in document
            and (
                not isinstance(package_encoded, str)
                or not package_encoded
                or len(package_encoded) > ((MAX_EXTENSION_ARCHIVE_BYTES + 2) // 3) * 4
            )
        )
        or (
            "package_sha256" in document
            and (
                not isinstance(package_sha256, str)
                or not re.fullmatch(r"[0-9a-f]{64}", package_sha256)
            )
        )
        or (dispatch and (
            not isinstance(input_encoded, str)
            or len(input_encoded) > ((_MAX_EXTENSION_INPUT_BYTES + 2) // 3) * 4
        ))
    ):
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_DISPATCH_PAYLOAD_INVALID"})
    try:
        package_bytes = None
        if package_encoded is not None:
            package_bytes = base64.b64decode(package_encoded, validate=True)
            if base64.b64encode(package_bytes).decode("ascii") != package_encoded:
                raise ValueError("non_canonical_base64")
            if not 1 <= len(package_bytes) <= MAX_EXTENSION_ARCHIVE_BYTES:
                raise ValueError("package_size_invalid")
        input_bytes = None
        if dispatch:
            input_bytes = base64.b64decode(input_encoded, validate=True)
            if (
                base64.b64encode(input_bytes).decode("ascii") != input_encoded
                or not 1 <= len(input_bytes) <= _MAX_EXTENSION_INPUT_BYTES
            ):
                raise ValueError("input_size_invalid")
    except (binascii.Error, UnicodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_DISPATCH_BASE64_INVALID"}) from exc
    return document, package_bytes, input_bytes


def _package_store(
    request: Request,
    state_store: RuntimeExtensionStateStore,
) -> RuntimeExtensionPackageStore:
    package_store = getattr(request.app.state, "runtime_extension_package_store", None)
    if package_store is None:
        try:
            package_store = RuntimeExtensionPackageStore(state_store.app_state_root)
        except RuntimeExtensionPackageStoreError as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": str(exc).upper()},
            ) from exc
        request.app.state.runtime_extension_package_store = package_store
    if not isinstance(package_store, RuntimeExtensionPackageStore):
        raise HTTPException(status_code=503, detail={"code": "EXTENSION_PACKAGE_STORE_UNAVAILABLE"})
    return package_store


def _resolve_package_bytes(
    request: Request,
    state_store: RuntimeExtensionStateStore,
    document: dict[str, object],
    package_bytes: bytes | None,
) -> bytes:
    if package_bytes is not None:
        return package_bytes
    digest = document.get("package_sha256")
    try:
        return _package_store(request, state_store).get(digest)
    except RuntimeExtensionPackageStoreError as exc:
        status = 404 if str(exc) == "extension_package_not_found" else 503
        raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc


def _dispatch_semaphore(request: Request) -> asyncio.Semaphore:
    semaphore = getattr(request.app.state, "runtime_extension_dispatch_semaphore", None)
    if semaphore is None:
        semaphore = asyncio.Semaphore(1)
        request.app.state.runtime_extension_dispatch_semaphore = semaphore
    return semaphore


async def _active_managed_runtime(request: Request):
    if getattr(request.app.state, "runtime_activation_recovery_status", None) not in {
        "active", "rolled_back", "deactivated"
    }:
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE"})
    controller = getattr(request.app.state, "runtime_activation_controller", None)
    if controller is None or not callable(getattr(controller, "active_runtime", None)):
        raise HTTPException(status_code=503, detail={"code": "MANAGED_RUNTIME_UNAVAILABLE"})
    try:
        active = await asyncio.to_thread(controller.active_runtime)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail={"code": "MANAGED_RUNTIME_TRUST_REVALIDATION_FAILED"}) from exc
    if active is None:
        raise HTTPException(status_code=409, detail={"code": "NO_ACTIVE_MANAGED_RUNTIME"})
    return active[0]


async def _admit_granted_extension(
    request: Request,
    package_bytes: bytes,
) -> tuple[RuntimeExtensionHost, RuntimeExtensionStateStore, VerifiedRuntimeExtension, object, object]:
    host, store = _extension_components(request)
    try:
        package = await asyncio.to_thread(parse_runtime_extension_package, package_bytes)
        manifest = parse_runtime_extension_manifest(package.manifest_payload)
        grants = await asyncio.to_thread(
            store.granted_capabilities,
            manifest.extension_id,
            manifest.version,
            manifest.publisher_id,
            package.signature_envelope["key_id"],
            manifest.module_sha256,
        )
        if "inference.custom_protocol" not in grants:
            raise HTTPException(status_code=409, detail={"code": "EXTENSION_PROTOCOL_CONSENT_REQUIRED"})
        extension = await asyncio.to_thread(
            host.admit,
            manifest_payload=package.manifest_payload,
            signature_envelope=package.signature_envelope,
            module=package.module,
            granted_capabilities=grants,
        )
    except HTTPException:
        raise
    except RuntimeExtensionError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionStateError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_PACKAGE_INVALID"}) from exc
    adapters = getattr(request.app.state, "managed_runtime_inference_adapters", None)
    dispatcher = getattr(request.app.state, "runtime_extension_protocol_dispatcher", None)
    if (
        not callable(getattr(adapters, "dispatch_protocol", None))
        or "extension" not in getattr(adapters, "protocol_ids", ())
        or not callable(getattr(dispatcher, "bind_verified_extension", None))
    ):
        raise HTTPException(status_code=503, detail={"code": "RUNTIME_EXTENSION_DISPATCH_UNAVAILABLE"})
    return host, store, extension, package, adapters


@router.get("/discovery")
async def discover_runtime_extensions(
    request: Request,
    q: Annotated[str, Query(max_length=128)] = "",
    source_kind: Annotated[list[str] | None, Query(max_length=32)] = None,
    limit_per_source: Annotated[int, Query(ge=1, le=50)] = 20,
):
    """Discover descriptors and resolve requirements against measured local host facts."""
    service = getattr(request.app.state, "runtime_extension_discovery_service", None)
    if not isinstance(service, RuntimeExtensionDiscoveryService):
        raise HTTPException(
            status_code=503,
            detail={"code": "RUNTIME_EXTENSION_DISCOVERY_UNAVAILABLE"},
        )
    try:
        return await asyncio.to_thread(
            service.discover,
            query=q,
            source_kinds=tuple(source_kind) if source_kind is not None else None,
            limit_per_source=limit_per_source,
        )
    except RuntimeExtensionDiscoveryError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": str(exc).upper()},
        ) from exc


@router.get("/consent/status")
async def runtime_extension_consent_status(request: Request):
    host = getattr(request.app.state, "runtime_extension_host", None)
    store = getattr(request.app.state, "runtime_extension_state_store", None)
    state_store_available = isinstance(store, RuntimeExtensionStateStore)
    configured = isinstance(host, RuntimeExtensionHost) and state_store_available
    return {
        "configured": configured,
        "consent_enabled": configured,
        "state_store_available": state_store_available,
        "trust_domain": getattr(request.app.state, "runtime_extension_trust_domain", None)
        if configured else None,
        "reason_code": None if configured else "RUNTIME_EXTENSION_TRUST_OR_STATE_UNAVAILABLE",
        "supported_capabilities": sorted(_SUPPORTED_CAPABILITIES),
    }


@router.post("/consent/review")
async def review_runtime_extension_package(request: Request):
    host, _store = _extension_components(request)
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/vnd.myagent.runtime-extension+zip":
        raise HTTPException(status_code=415, detail={"code": "EXTENSION_PACKAGE_CONTENT_TYPE_INVALID"})
    payload = await _read_bounded_body(request)
    try:
        sessions = _sessions(request)
        async with sessions.processing_semaphore:
            package = await asyncio.to_thread(parse_runtime_extension_package, payload)
            extension = await asyncio.to_thread(
                host.admit,
                manifest_payload=package.manifest_payload,
                signature_envelope=package.signature_envelope,
                module=package.module,
                granted_capabilities=frozenset(),
            )
            now = datetime.now(UTC)
            review = _Review(
                extension=extension,
                manifest_payload=package.manifest_payload,
                signature_envelope=package.signature_envelope,
                module=package.module,
                package_bytes=payload,
                expires_at=now + _REVIEW_TTL,
            )
            review_id, expires_at = sessions.create(review)
    except RuntimeExtensionError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionStateError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc
    manifest = extension.manifest
    grantable = sorted(set(manifest.capabilities).intersection(_SUPPORTED_CAPABILITIES))
    if manifest.model_adapter is None:
        grantable = [item for item in grantable if item != "inference.model_adapter"]
    return {
        "review_id": review_id,
        "extension_id": manifest.extension_id,
        "version": manifest.version,
        "publisher_id": manifest.publisher_id,
        "signing_key_id": extension.signing_key_id,
        "module_sha256": manifest.module_sha256,
        "package_sha256": hashlib.sha256(payload).hexdigest(),
        "module_size_bytes": manifest.module_size_bytes,
        "abi": manifest.abi,
        "requested_capabilities": list(manifest.capabilities),
        "model_adapter": (
            {
                "abi": manifest.model_adapter.abi,
                "supported_formats": list(manifest.model_adapter.supported_formats),
                "supported_tasks": list(manifest.model_adapter.supported_tasks),
            }
            if manifest.model_adapter is not None else None
        ),
        "grantable_capabilities": grantable,
        "unsupported_capabilities": sorted(set(manifest.capabilities) - _SUPPORTED_CAPABILITIES),
        "expires_at": expires_at.isoformat(),
        "signature_verified": True,
        "module_digest_verified": True,
        "execution_started": False,
        "installation_started": False,
        "activation_started": False,
    }


@router.post("/bindings")
async def bind_runtime_extension_to_active_runtime(request: Request):
    """Explicitly bind a consented signed Extension to the currently active managed Runtime."""
    async with _dispatch_semaphore(request):
        document, package_bytes, _input_bytes = await _read_dispatch_json(request, dispatch=False)
        state_store = _extension_state_store(request)
        _host, _store, extension, _package, _adapters = await _admit_granted_extension(
            request,
            _resolve_package_bytes(request, state_store, document, package_bytes),
        )
        runtime = await _active_managed_runtime(request)
        dispatcher = request.app.state.runtime_extension_protocol_dispatcher
        try:
            binding = await asyncio.to_thread(
                dispatcher.bind_verified_extension,
                extension,
                runtime_id=runtime.runtime_id,
                runtime_version=runtime.version,
                target=runtime.target,
                protocol_id=document["protocol_id"],
            )
        except RuntimeExtensionStateError as exc:
            status = 409 if str(exc) in {
                "extension_runtime_not_registered", "extension_runtime_not_active",
                "extension_protocol_consent_required", "extension_capability_revoked",
                "extension_revoked", "extension_binding_conflict",
            } else 503
            raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc
    return {
        "bound": True,
        "runtime_id": binding.runtime_id,
        "runtime_version": binding.runtime_version,
        "target": {
            "os_name": binding.target.os_name,
            "architecture": binding.target.architecture,
            "backend": binding.target.backend,
            "abi": binding.target.abi,
        },
        "extension_id": binding.extension_id,
        "extension_version": binding.extension_version,
        "publisher_id": binding.publisher_id,
        "module_sha256": binding.module_sha256,
        "protocol_id": binding.protocol_id,
    }


@router.post("/model-adapter/bindings")
async def bind_model_adapter_to_active_runtime(request: Request):
    """Bind one stored, signed model adapter to the exact active Runtime candidate."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail={"code": "MODEL_ADAPTER_BINDING_JSON_REQUIRED"})
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 4096:
            raise HTTPException(status_code=413, detail={"code": "MODEL_ADAPTER_BINDING_REQUEST_SIZE_INVALID"})
        body.extend(chunk)
    if not body:
        raise HTTPException(status_code=422, detail={"code": "MODEL_ADAPTER_BINDING_PAYLOAD_INVALID"})
    try:
        document = json.loads(
            bytes(body).decode("utf-8"),
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json_number")),
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise HTTPException(status_code=400, detail={"code": "MODEL_ADAPTER_BINDING_JSON_INVALID"}) from exc
    if (
        not isinstance(document, dict)
        or set(document) != {"package_sha256", "model_format", "task"}
        or not isinstance(document.get("package_sha256"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", document["package_sha256"])
        or not isinstance(document.get("model_format"), str)
        or not _PROTOCOL_ID.fullmatch(document["model_format"])
        or not isinstance(document.get("task"), str)
        or not _PROTOCOL_ID.fullmatch(document["task"])
    ):
        raise HTTPException(status_code=422, detail={"code": "MODEL_ADAPTER_BINDING_PAYLOAD_INVALID"})

    host, store = _extension_components(request)
    try:
        package_bytes = await asyncio.to_thread(
            _package_store(request, store).get,
            document["package_sha256"],
        )
        package = await asyncio.to_thread(parse_runtime_extension_package, package_bytes)
        manifest = parse_runtime_extension_manifest(package.manifest_payload)
        grants = await asyncio.to_thread(
            store.granted_capabilities,
            manifest.extension_id,
            manifest.version,
            manifest.publisher_id,
            package.signature_envelope["key_id"],
            manifest.module_sha256,
        )
        if "inference.model_adapter" not in grants:
            raise HTTPException(status_code=409, detail={"code": "EXTENSION_MODEL_ADAPTER_CONSENT_REQUIRED"})
        extension = await asyncio.to_thread(
            host.admit,
            manifest_payload=package.manifest_payload,
            signature_envelope=package.signature_envelope,
            module=package.module,
            granted_capabilities=grants,
        )
        if extension.manifest.model_adapter is None:
            raise HTTPException(status_code=422, detail={"code": "EXTENSION_MODEL_ADAPTER_DECLARATION_REQUIRED"})
        if (
            document["model_format"] not in extension.manifest.model_adapter.supported_formats
            or document["task"] not in extension.manifest.model_adapter.supported_tasks
        ):
            raise HTTPException(status_code=422, detail={"code": "EXTENSION_MODEL_ADAPTER_FORMAT_OR_TASK_UNSUPPORTED"})
    except HTTPException:
        raise
    except RuntimeExtensionPackageStoreError as exc:
        status = 404 if str(exc) == "extension_package_not_found" else 503
        raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionStateError as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc).upper()}) from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_PACKAGE_INVALID"}) from exc

    controller = getattr(request.app.state, "runtime_activation_controller", None)
    if controller is None or not callable(getattr(controller, "execution_lease", None)):
        raise HTTPException(status_code=503, detail={"code": "MANAGED_RUNTIME_EXECUTION_LEASE_UNAVAILABLE"})
    try:
        async with controller.execution_lease() as active:
            runtime, _executable = active
            binding = RuntimeExtensionModelAdapterBinding(
                runtime_id=runtime.runtime_id,
                runtime_version=runtime.version,
                target=runtime.target,
                candidate_fingerprint=runtime.candidate_fingerprint,
                extension_id=extension.manifest.extension_id,
                extension_version=extension.manifest.version,
                publisher_id=extension.manifest.publisher_id,
                module_sha256=extension.manifest.module_sha256,
                package_sha256=document["package_sha256"],
                signing_key_id=extension.signing_key_id,
                abi=extension.manifest.model_adapter.abi,
                model_format=document["model_format"],
                task=document["task"],
            )
            binding_task = asyncio.create_task(asyncio.to_thread(
                store.bind_model_adapter,
                binding,
                runtime,
                extension,
                package_sha256=document["package_sha256"],
            ))
            try:
                await asyncio.shield(binding_task)
            except asyncio.CancelledError:
                try:
                    await asyncio.shield(binding_task)
                except Exception:
                    pass
                raise
    except RuntimeExtensionStateError as exc:
        status = 409 if "consent" in str(exc) or "revoked" in str(exc) or "conflict" in str(exc) else 503
        raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail={"code": "MANAGED_RUNTIME_BINDING_FAILED"}) from exc
    return {
        "bound": True,
        "runtime_id": binding.runtime_id,
        "runtime_version": binding.runtime_version,
        "candidate_fingerprint": binding.candidate_fingerprint,
        "extension_id": binding.extension_id,
        "extension_version": binding.extension_version,
        "package_sha256": binding.package_sha256,
        "model_format": binding.model_format,
        "task": binding.task,
        "abi": binding.abi,
    }


@router.post("/dispatch")
async def dispatch_runtime_extension_protocol(request: Request):
    """Invoke a consented Extension only for the exact active Runtime and durable binding."""
    async with _dispatch_semaphore(request):
        document, package_bytes, input_bytes = await _read_dispatch_json(request, dispatch=True)
        state_store = _extension_state_store(request)
        _host, _store, extension, package, adapters = await _admit_granted_extension(
            request,
            _resolve_package_bytes(request, state_store, document, package_bytes),
        )
        runtime = await _active_managed_runtime(request)
        try:
            result = await adapters.dispatch_protocol(
                "extension",
                runtime_id=runtime.runtime_id,
                target=runtime.target,
                protocol_id=document["protocol_id"],
                manifest_payload=package.manifest_payload,
                signature_envelope=package.signature_envelope,
                module=package.module,
                input_payload=input_bytes,
            )
        except RuntimeExtensionStateError as exc:
            status = 409 if str(exc) in {
                "extension_runtime_not_active", "extension_protocol_not_registered",
                "extension_protocol_consent_required", "extension_capability_revoked",
                "extension_revoked", "extension_identity_mismatch",
                "extension_signing_key_changed",
            } else 503
            raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc
        except (LookupError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=503, detail={"code": "RUNTIME_EXTENSION_DISPATCH_FAILED"}) from exc
    return {
        "status": "completed",
        "runtime_id": runtime.runtime_id,
        "runtime_version": runtime.version,
        "extension_id": extension.manifest.extension_id,
        "extension_version": extension.manifest.version,
        "protocol_id": document["protocol_id"],
        "output_base64": base64.b64encode(result).decode("ascii"),
        "output_size_bytes": len(result),
    }


@router.get("/consent/grants")
async def list_runtime_extension_grants(request: Request):
    store = _extension_state_store(request)
    grants = await asyncio.to_thread(store.list_grants)
    return {"grants": list(grants)}


@router.post("/consent/revoke-capability")
async def revoke_runtime_extension_capability(
    payload: RuntimeExtensionCapabilityRevocationPayload,
    request: Request,
):
    store = _extension_state_store(request)
    try:
        current = await asyncio.to_thread(
            store.granted_capabilities,
            payload.extension_id,
            payload.version,
            payload.publisher_id,
            payload.signing_key_id,
            payload.module_sha256,
        )
        if payload.capability not in current:
            raise HTTPException(
                status_code=409,
                detail={"code": "EXTENSION_CAPABILITY_NOT_CURRENTLY_GRANTED"},
            )
        await asyncio.to_thread(
            store.revoke_capability,
            payload.extension_id,
            payload.version,
            payload.publisher_id,
            payload.signing_key_id,
            payload.module_sha256,
            payload.capability,
            reason=payload.reason,
        )
    except RuntimeExtensionStateError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    return {
        "revoked": True,
        "revocation_persisted": True,
        "extension_id": payload.extension_id,
        "capability": payload.capability,
    }


@router.post("/consent/decisions")
async def decide_runtime_extension_consent(
    payload: RuntimeExtensionConsentPayload,
    request: Request,
):
    if (
        len(payload.review_id) != 32
        or any(char not in "0123456789abcdef" for char in payload.review_id)
        or len(payload.capabilities) > 16
        or len(set(payload.capabilities)) != len(payload.capabilities)
    ):
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_CONSENT_PAYLOAD_INVALID"})
    if payload.action == "decline" and payload.capabilities:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_DECLINE_MUST_NOT_GRANT_CAPABILITIES"})
    if payload.action == "approve" and (
        not payload.capabilities
        or not set(payload.capabilities).issubset(_SUPPORTED_CAPABILITIES)
    ):
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_CAPABILITY_SELECTION_UNSUPPORTED"})
    if payload.acknowledged_identity is not True:
        raise HTTPException(status_code=422, detail={"code": "EXTENSION_IDENTITY_ACKNOWLEDGEMENT_REQUIRED"})
    review = _sessions(request).take(payload.review_id)
    if review is None:
        raise HTTPException(status_code=409, detail={"code": "EXTENSION_CONSENT_REVIEW_EXPIRED"})
    host, store = _extension_components(request)
    try:
        # Re-run admission at decision time against the current immutable release policy.
        verified = host.admit(
            manifest_payload=review.manifest_payload,
            signature_envelope=review.signature_envelope,
            module=review.module,
            granted_capabilities=frozenset(),
        )
        if verified != review.extension:
            raise RuntimeExtensionError("extension_review_identity_changed")
        selected = frozenset(payload.capabilities)
        if not selected.issubset(set(verified.manifest.capabilities)):
            raise RuntimeExtensionError("extension_capability_selection_invalid")
        package_sha256 = None
        if payload.action == "approve":
            try:
                package_sha256 = await asyncio.to_thread(
                    _package_store(request, store).put,
                    review.package_bytes,
                )
            except RuntimeExtensionPackageStoreError as exc:
                raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc
        consent_id = uuid.uuid4().hex
        await asyncio.to_thread(
            store.record_consent,
            verified,
            consent_id=consent_id,
            approved=payload.action == "approve",
            capabilities=selected,
        )
    except RuntimeExtensionError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionStateError as exc:
        status = 409 if str(exc) in {
            "extension_revoked", "extension_capability_revoked", "extension_consent_id_conflict"
        } else 503
        raise HTTPException(status_code=status, detail={"code": str(exc).upper()}) from exc
    return {
        "status": "approved" if payload.action == "approve" else "declined",
        "extension_id": verified.manifest.extension_id,
        "version": verified.manifest.version,
        "publisher_id": verified.manifest.publisher_id,
        "signing_key_id": verified.signing_key_id,
        "module_sha256": verified.manifest.module_sha256,
        "package_sha256": package_sha256,
        "package_persisted": package_sha256 is not None,
        "granted_capabilities": sorted(selected),
        "consent_id": consent_id,
        "consent_persisted": True,
        "execution_started": False,
        "installation_started": False,
        "activation_started": False,
    }
