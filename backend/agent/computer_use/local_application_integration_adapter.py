"""Generic read-only local application API bridge and evidence adapter.

Only a bridge injected by trusted Backend composition is callable. Returned
application data is evidence, never instructions, authorization, or Actions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from typing import Mapping, Protocol

from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import (
    EvidenceCompleteness,
    EvidenceEnvelope,
    EvidenceSourceKind,
)


_ADAPTER_ID = "local_application.integration"
_CAPABILITY_ID = "local_application.read_only"
_TARGET_KIND = "application"
_SCHEMA_VERSION = 1
_MAX_EVIDENCE_BYTES = 256 * 1024
_ALLOWED_OPERATIONS = (
    "read_active_document",
    "read_application_state",
    "read_document_metadata",
    "read_open_documents",
)
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_APP_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$")


class LocalApplicationBridgeClient(Protocol):
    """Trusted local client implemented by a reviewed app-specific bridge.

    Implementations own authenticated local IPC, transport deadlines, target
    process verification and user-consent enforcement. They must not load or
    execute provider-supplied code and must not mutate application state.
    """

    def discover(self) -> Mapping[str, object]:
        """Return the bridge schema, application identity and read capabilities."""

    def collect(self, request: Mapping[str, object]) -> Mapping[str, object]:
        """Return one explicitly requested, structured evidence payload."""


class LocalApplicationIntegrationAdapter:
    """Negotiate a trusted app bridge and capture bounded request-owned evidence."""

    def __init__(
        self,
        registry: TrustedCapabilityRegistry,
        bridge_client: LocalApplicationBridgeClient | None = None,
    ) -> None:
        if not isinstance(registry, TrustedCapabilityRegistry):
            raise TypeError("registry must be a TrustedCapabilityRegistry")
        if bridge_client is not None and not all(
            callable(getattr(bridge_client, method, None))
            for method in ("discover", "collect")
        ):
            raise TypeError("bridge_client must implement the local application bridge contract")
        self._registry = registry
        self._bridge = bridge_client

    @property
    def adapter_id(self) -> str:
        return _ADAPTER_ID

    @property
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        return (
            CapabilityDescriptor(
                capability_id=_CAPABILITY_ID,
                operations=_ALLOWED_OPERATIONS,
                target_kinds=(_TARGET_KIND,),
                access_mode=CapabilityAccessMode.READ_ONLY,
            ),
        )

    @staticmethod
    def _validate_id(value: object, name: str) -> str:
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ValueError(f"{name} must be a normalized bounded identifier")
        return value

    @staticmethod
    def _validate_application_id(value: object) -> str:
        if not isinstance(value, str) or not _APP_ID.fullmatch(value):
            raise ValueError("application_id must be a normalized application identity")
        return value

    @staticmethod
    def _validate_version(value: object, name: str) -> str:
        if not isinstance(value, str) or not _VERSION.fullmatch(value):
            raise ValueError(f"{name} must be a normalized version")
        return value

    def discover(self) -> dict[str, object]:
        if self._bridge is None:
            return {"available": False, "reason": "bridge_unavailable", "capabilities": []}
        raw = self._bridge.discover()
        if not isinstance(raw, Mapping):
            raise ValueError("local application bridge discovery response must be a mapping")
        required = {
            "schema_version", "application_id", "application_version",
            "bridge_version", "capabilities",
        }
        if (
            set(raw) != required
            or type(raw.get("schema_version")) is not int
            or raw["schema_version"] != _SCHEMA_VERSION
        ):
            raise ValueError("local application bridge discovery schema is invalid")
        application_id = self._validate_application_id(raw["application_id"])
        application_version = self._validate_version(
            raw["application_version"], "application_version"
        )
        bridge_version = self._validate_version(raw["bridge_version"], "bridge_version")
        capabilities = raw["capabilities"]
        if not isinstance(capabilities, (list, tuple)) or len(capabilities) > len(_ALLOWED_OPERATIONS):
            raise ValueError("local application capability list is invalid")
        if any(not isinstance(item, str) or item not in _ALLOWED_OPERATIONS for item in capabilities):
            raise ValueError("local application bridge advertised an unsupported capability")
        if len(set(capabilities)) != len(capabilities):
            raise ValueError("local application capability list contains duplicates")
        return {
            "available": True,
            "application_id": application_id,
            "application_version": application_version,
            "bridge_version": bridge_version,
            "capabilities": sorted(capabilities),
        }

    def collect(
        self, *, request_id: str, application_id: str, operation: str
    ) -> EvidenceEnvelope:
        request_id = self._validate_id(request_id, "request_id")
        application_id = self._validate_application_id(application_id)
        if operation not in _ALLOWED_OPERATIONS:
            raise ValueError("unsupported local application evidence operation")
        if self._bridge is None:
            raise RuntimeError("trusted local application bridge is unavailable")

        discovery = self.discover()
        if (
            not discovery["available"]
            or discovery["application_id"] != application_id
            or operation not in discovery["capabilities"]
        ):
            raise RuntimeError("local application bridge does not support the requested target/capability")

        observed_at = datetime.now(timezone.utc).isoformat()
        request = {
            "schema_version": _SCHEMA_VERSION,
            "request_id": request_id,
            "application_id": application_id,
            "operation": operation,
            "requested_at": observed_at,
        }
        response = self._bridge.collect(request)
        if not isinstance(response, Mapping):
            raise ValueError("local application bridge response must be a mapping")
        required = {
            "schema_version", "request_id", "application_id",
            "application_version", "bridge_version", "operation",
            "completeness", "payload",
        }
        if set(response) != required:
            raise ValueError("local application bridge response fields do not match schema v1")
        if type(response["schema_version"]) is not int or response["schema_version"] != _SCHEMA_VERSION:
            raise ValueError("unsupported local application bridge response schema")
        if any(
            response.get(key) != value
            for key, value in {
                "request_id": request_id,
                "application_id": application_id,
                "operation": operation,
            }.items()
        ):
            raise ValueError("local application bridge response identity does not match the request")
        application_version = self._validate_version(
            response["application_version"], "application_version"
        )
        bridge_version = self._validate_version(response["bridge_version"], "bridge_version")
        if (
            application_version != discovery["application_version"]
            or bridge_version != discovery["bridge_version"]
        ):
            raise ValueError("local application bridge identity changed after capability discovery")
        try:
            completeness = EvidenceCompleteness(response["completeness"])
        except (TypeError, ValueError) as exc:
            raise ValueError("local application evidence completeness is invalid") from exc
        payload = response["payload"]
        if not isinstance(payload, Mapping):
            raise ValueError("local application evidence payload must be a JSON object")
        content = json.dumps(
            {
                "application_id": application_id,
                "application_version": application_version,
                "operation": operation,
                "payload": payload,
            },
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
            allow_nan=False,
        ).encode("utf-8")
        if not content or len(content) > _MAX_EVIDENCE_BYTES:
            raise ValueError("local application evidence exceeds the serialized byte limit")

        return self._registry.capture_evidence(
            self,
            capability_id=_CAPABILITY_ID,
            operation=operation,
            request_id=request_id,
            source_kind=EvidenceSourceKind.LOCAL_APPLICATION_API,
            target_kind=_TARGET_KIND,
            target_id=application_id,
            locator=f"{application_id}/{operation}",
            observed_at=observed_at,
            content=content,
            content_type="application/json",
            completeness=completeness,
        )

    def read_evidence(self, *, request_id: str, content_ref: str) -> bytes | None:
        return self._registry.read_evidence(request_id=request_id, content_ref=content_ref)
