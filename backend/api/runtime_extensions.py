"""Authenticated Runtime Extension package review and capability-consent API."""
from __future__ import annotations

import asyncio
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
)
from agent.inference.runtime_extension_package import (
    MAX_EXTENSION_ARCHIVE_BYTES,
    parse_runtime_extension_package,
)
from agent.inference.runtime_extension_runtime import (
    RuntimeExtensionStateError,
    RuntimeExtensionStateStore,
)
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/runtime-extensions",
    tags=["runtime-extensions"],
    dependencies=[Depends(require_local_desktop_client)],
)
_SUPPORTED_CAPABILITIES = frozenset({"inference.custom_protocol"})
_REVIEW_TTL = timedelta(minutes=10)
_MAX_REVIEWS = 32
_MAX_REVIEW_MODULE_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class _Review:
    extension: VerifiedRuntimeExtension
    manifest_payload: bytes
    signature_envelope: dict
    module: bytes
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
            retained_module_bytes = sum(len(item.module) for item in self._items.values())
            if (
                len(self._items) >= _MAX_REVIEWS
                or retained_module_bytes + len(review.module) > _MAX_REVIEW_MODULE_BYTES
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
                expires_at=now + _REVIEW_TTL,
            )
            review_id, expires_at = sessions.create(review)
    except RuntimeExtensionError as exc:
        raise HTTPException(status_code=422, detail={"code": str(exc).upper()}) from exc
    except RuntimeExtensionStateError as exc:
        raise HTTPException(status_code=503, detail={"code": str(exc).upper()}) from exc
    manifest = extension.manifest
    grantable = sorted(set(manifest.capabilities).intersection(_SUPPORTED_CAPABILITIES))
    return {
        "review_id": review_id,
        "extension_id": manifest.extension_id,
        "version": manifest.version,
        "publisher_id": manifest.publisher_id,
        "signing_key_id": extension.signing_key_id,
        "module_sha256": manifest.module_sha256,
        "module_size_bytes": manifest.module_size_bytes,
        "abi": manifest.abi,
        "requested_capabilities": list(manifest.capabilities),
        "grantable_capabilities": grantable,
        "unsupported_capabilities": sorted(set(manifest.capabilities) - _SUPPORTED_CAPABILITIES),
        "expires_at": expires_at.isoformat(),
        "signature_verified": True,
        "module_digest_verified": True,
        "execution_started": False,
        "installation_started": False,
        "activation_started": False,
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
        "granted_capabilities": sorted(selected),
        "consent_id": consent_id,
        "consent_persisted": True,
        "execution_started": False,
        "installation_started": False,
        "activation_started": False,
    }
