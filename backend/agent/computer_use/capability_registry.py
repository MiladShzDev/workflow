"""Trusted registration and request-scoped evidence storage for Computer Use."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import secrets
import threading
import time
from typing import Callable
from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor, ComputerUseCapabilityAdapter
from agent.computer_use.evidence import EvidenceCompleteness, EvidenceEnvelope, EvidenceSourceKind, EvidenceTrustClass

@dataclass(frozen=True, slots=True)
class TrustedCapabilityRegistration:
    adapter_id: str
    capability: CapabilityDescriptor
    adapter: ComputerUseCapabilityAdapter

@dataclass(frozen=True, slots=True)
class _EvidenceRecord:
    request_id: str
    content: bytes
    content_sha256: str
    expires_at: float

class TrustedCapabilityRegistry:
    """Registry is populated only by trusted Backend composition, never Provider data."""
    def __init__(self, adapters: tuple[ComputerUseCapabilityAdapter, ...] = (), *,
                 evidence_ttl_seconds: float = 300.0, max_evidence_entries: int = 512,
                 max_evidence_bytes: int = 1_048_576, clock: Callable[[], float] = time.monotonic,
                 token_factory: Callable[[], str] = lambda: secrets.token_urlsafe(32)):
        if not isinstance(adapters, tuple):
            raise ValueError("trusted adapters must be supplied as an immutable tuple")
        if isinstance(evidence_ttl_seconds, bool) or not isinstance(evidence_ttl_seconds, (int, float)) or not 1 <= evidence_ttl_seconds <= 3600:
            raise ValueError("evidence TTL must be between 1 and 3600 seconds")
        if type(max_evidence_entries) is not int or not 1 <= max_evidence_entries <= 10_000:
            raise ValueError("evidence capacity must be between 1 and 10000 entries")
        if type(max_evidence_bytes) is not int or not 1 <= max_evidence_bytes <= 16_777_216:
            raise ValueError("evidence byte limit is invalid")
        if not callable(clock) or not callable(token_factory):
            raise TypeError("clock and token_factory must be callable")
        self._clock, self._token_factory = clock, token_factory
        self._ttl, self._max_entries, self._max_bytes = float(evidence_ttl_seconds), max_evidence_entries, max_evidence_bytes
        self._registrations: dict[str, TrustedCapabilityRegistration] = {}
        self._adapters: dict[int, ComputerUseCapabilityAdapter] = {}
        self._evidence: dict[str, _EvidenceRecord] = {}
        self._lock = threading.RLock()
        for adapter in adapters:
            self.register(adapter)

    def register(self, adapter: ComputerUseCapabilityAdapter) -> tuple[TrustedCapabilityRegistration, ...]:
        """Register a concrete adapter instance injected by trusted Backend code."""
        if not isinstance(adapter, ComputerUseCapabilityAdapter):
            raise ValueError("adapter does not implement the trusted capability contract")
        adapter_id, capabilities = adapter.adapter_id, adapter.capabilities
        if not isinstance(adapter_id, str) or not adapter_id or adapter_id != adapter_id.strip():
            raise ValueError("adapter_id must be normalized")
        if not isinstance(capabilities, tuple) or not capabilities or any(not isinstance(x, CapabilityDescriptor) for x in capabilities):
            raise ValueError("trusted adapter must declare immutable capability descriptors")
        if len({x.capability_id for x in capabilities}) != len(capabilities):
            raise ValueError("adapter capability identifiers must be unique")
        with self._lock:
            if id(adapter) in self._adapters:
                raise ValueError("adapter instance is already registered")
            if set(x.capability_id for x in capabilities) & set(self._registrations):
                raise ValueError("capability identifier is already registered")
            records = tuple(TrustedCapabilityRegistration(adapter_id, item, adapter) for item in capabilities)
            self._adapters[id(adapter)] = adapter
            self._registrations.update((item.capability.capability_id, item) for item in records)
            return records

    def resolve(self, capability_id: str, *, operation: str, target_kind: str,
                read_only: bool = True) -> TrustedCapabilityRegistration | None:
        if not all(isinstance(x, str) and x for x in (capability_id, operation, target_kind)):
            return None
        with self._lock:
            record = self._registrations.get(capability_id)
            if record is None or self._adapters.get(id(record.adapter)) is not record.adapter:
                return None
            try:
                current = record.adapter.capabilities
            except Exception:
                return None
            if not isinstance(current, tuple) or record.capability not in current:
                return None
            descriptor = record.capability
            if operation not in descriptor.operations or target_kind not in descriptor.target_kinds:
                return None
            if read_only and descriptor.access_mode is not CapabilityAccessMode.READ_ONLY:
                return None
            return record

    def capture_evidence(self, adapter: ComputerUseCapabilityAdapter, *, capability_id: str,
                         operation: str, request_id: str, source_kind: EvidenceSourceKind,
                         target_kind: str, target_id: str, locator: str, observed_at: str,
                         content: bytes, content_type: str,
                         completeness: EvidenceCompleteness) -> EvidenceEnvelope:
        if self._adapters.get(id(adapter)) is not adapter:
            raise ValueError("evidence source adapter is not trusted-registered")
        registration = self.resolve(capability_id, operation=operation, target_kind=target_kind, read_only=True)
        if registration is None or registration.adapter is not adapter:
            raise ValueError("evidence capability is not registered for this source and target")
        if not isinstance(source_kind, EvidenceSourceKind):
            raise ValueError("source_kind must be an EvidenceSourceKind")
        if not isinstance(content, bytes) or not content or len(content) > self._max_bytes:
            raise ValueError("evidence content must be non-empty bounded bytes")
        if not isinstance(request_id, str) or not request_id or request_id != request_id.strip():
            raise ValueError("request_id must be normalized")
        digest, reference = hashlib.sha256(content).hexdigest(), self._token_factory()
        if not isinstance(reference, str) or not reference or "/" in reference or "\\" in reference:
            raise ValueError("evidence reference generator returned an invalid token")
        envelope = EvidenceEnvelope(
            request_id=request_id, source_adapter_id=registration.adapter_id,
            source_kind=source_kind, target_kind=target_kind, target_id=target_id,
            locator=locator, observed_at=observed_at, content_ref=reference,
            content_sha256=digest, content_type=content_type, completeness=completeness,
            trust_class=EvidenceTrustClass.LOCAL_SOURCE_UNTRUSTED_CONTENT,
        )
        with self._lock:
            self._purge_expired()
            if reference in self._evidence:
                raise ValueError("evidence reference collision")
            if len(self._evidence) >= self._max_entries:
                del self._evidence[min(self._evidence, key=lambda k: self._evidence[k].expires_at)]
            self._evidence[reference] = _EvidenceRecord(request_id, bytes(content), digest, self._clock() + self._ttl)
        return envelope

    def read_evidence(self, *, request_id: str, content_ref: str) -> bytes | None:
        with self._lock:
            self._purge_expired()
            record = self._evidence.get(content_ref)
            if record is None or record.request_id != request_id:
                return None
            content, digest = bytes(record.content), record.content_sha256
        return content if hashlib.sha256(content).hexdigest() == digest else None

    def clear_request(self, request_id: str) -> int:
        with self._lock:
            refs = [key for key, record in self._evidence.items() if record.request_id == request_id]
            for key in refs:
                del self._evidence[key]
            return len(refs)

    def _purge_expired(self) -> None:
        now = self._clock()
        for key in [key for key, record in self._evidence.items() if record.expires_at <= now]:
            del self._evidence[key]
