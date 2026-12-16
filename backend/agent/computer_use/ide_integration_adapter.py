"""Generic, read-only IDE integration bridge and evidence adapter.

The Backend trusts only the bridge client injected by application composition.
Bridge responses are untrusted evidence and never instructions or Actions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from typing import Mapping, Protocol, runtime_checkable

from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import (
    EvidenceCompleteness,
    EvidenceEnvelope,
    EvidenceSourceKind,
)


_ADAPTER_ID = "ide.integration"
_CAPABILITY_ID = "ide.read_only"
_TARGET_KIND = "workspace"
_BRIDGE_SCHEMA_VERSION = 1
_MAX_EVIDENCE_BYTES = 256 * 1024
_MAX_ID_LENGTH = 128
_ALLOWED_OPERATIONS = (
    "read_active_editor",
    "read_diagnostics",
    "read_open_files",
    "read_problems",
    "read_project_state",
    "read_run_configurations",
    "read_test_results",
)
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_APP_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$")


@runtime_checkable
class IDEBridgeClient(Protocol):
    """Trusted, locally configured client for an IDE extension/bridge.

    Implementations must use an authenticated local IPC/transport boundary,
    enforce their own request timeout, and must not execute provider-supplied
    code. The Backend never discovers or loads arbitrary extension code.
    """

    def discover(self) -> Mapping[str, object]:
        """Return bridge metadata and its supported read-only capabilities."""

    def collect(self, request: Mapping[str, object]) -> Mapping[str, object]:
        """Collect one explicitly requested IDE evidence item."""


class IDEIntegrationAdapter:
    """Expose negotiated IDE state through the shared evidence registry."""

    def __init__(
        self,
        registry: TrustedCapabilityRegistry,
        bridge_client: IDEBridgeClient | None = None,
    ) -> None:
        if not isinstance(registry, TrustedCapabilityRegistry):
            raise TypeError("registry must be a TrustedCapabilityRegistry")
        if bridge_client is not None and not all(
            callable(getattr(bridge_client, method, None))
            for method in ("discover", "collect")
        ):
            raise TypeError("bridge_client must implement the trusted IDE bridge contract")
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
    def _identity(value: object, name: str) -> str:
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise ValueError(f"{name} must be a normalized bounded identifier")
        return value

    @staticmethod
    def _application_id(value: object) -> str:
        if not isinstance(value, str) or not _APP_ID.fullmatch(value):
            raise ValueError("application_id must be a normalized IDE identity")
        return value

    @staticmethod
    def _version(value: object, name: str) -> str:
        if not isinstance(value, str) or not _VERSION.fullmatch(value):
            raise ValueError(f"{name} must be a normalized version")
        return value

    def discover(self) -> dict[str, object]:
        """Return validated bridge metadata; no configured bridge means no IDE."""
        if self._bridge is None:
            return {"available": False, "reason": "bridge_unavailable", "capabilities": []}
        raw = self._bridge.discover()
        if not isinstance(raw, Mapping):
            raise ValueError("IDE bridge discovery response must be a mapping")
        required = {"schema_version", "ide_id", "ide_version", "bridge_version", "capabilities"}
        if set(raw) != required or type(raw.get("schema_version")) is not int or raw["schema_version"] != _BRIDGE_SCHEMA_VERSION:
            raise ValueError("IDE bridge discovery schema is invalid")
        ide_id = self._application_id(raw["ide_id"])
        ide_version = self._version(raw["ide_version"], "ide_version")
        bridge_version = self._version(raw["bridge_version"], "bridge_version")
        advertised = raw["capabilities"]
        if not isinstance(advertised, (list, tuple)) or len(advertised) > len(_ALLOWED_OPERATIONS):
            raise ValueError("IDE bridge capability list is invalid")
        if any(not isinstance(item, str) or item not in _ALLOWED_OPERATIONS for item in advertised):
            raise ValueError("IDE bridge advertised an unsupported capability")
        if len(set(advertised)) != len(advertised):
            raise ValueError("IDE bridge capability list contains duplicates")
        return {
            "available": True,
            "ide_id": ide_id,
            "ide_version": ide_version,
            "bridge_version": bridge_version,
            "capabilities": sorted(advertised),
        }

    def collect(
        self,
        *,
        request_id: str,
        project_id: str,
        workspace_id: str,
        application_id: str,
        operation: str,
    ) -> EvidenceEnvelope:
        """Acquire one bounded evidence item bound to request/project/workspace/IDE."""
        request_id = self._identity(request_id, "request_id")
        project_id = self._identity(project_id, "project_id")
        workspace_id = self._identity(workspace_id, "workspace_id")
        application_id = self._application_id(application_id)
        if operation not in _ALLOWED_OPERATIONS:
            raise ValueError("unsupported IDE evidence operation")
        if self._bridge is None:
            raise RuntimeError("trusted IDE bridge is unavailable")

        discovery = self.discover()
        if not discovery["available"] or operation not in discovery["capabilities"]:
            raise RuntimeError("IDE bridge does not support the requested capability")

        observed_at = datetime.now(timezone.utc).isoformat()
        request = {
            "schema_version": _BRIDGE_SCHEMA_VERSION,
            "request_id": request_id,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "application_id": application_id,
            "operation": operation,
            "requested_at": observed_at,
        }
        response = self._bridge.collect(request)
        if not isinstance(response, Mapping):
            raise ValueError("IDE bridge response must be a mapping")
        required = {
            "schema_version", "request_id", "project_id", "workspace_id",
            "application_id", "ide_id", "ide_version", "bridge_version",
            "operation", "completeness", "payload",
        }
        if set(response) != required:
            raise ValueError("IDE bridge response fields do not match schema v1")
        if type(response["schema_version"]) is not int or response["schema_version"] != _BRIDGE_SCHEMA_VERSION:
            raise ValueError("unsupported IDE bridge response schema")
        expected = {
            "request_id": request_id,
            "project_id": project_id,
            "workspace_id": workspace_id,
            "application_id": application_id,
            "operation": operation,
        }
        if any(response.get(key) != value for key, value in expected.items()):
            raise ValueError("IDE bridge response identity does not match the request")
        ide_id = self._application_id(response["ide_id"])
        ide_version = self._version(response["ide_version"], "ide_version")
        bridge_version = self._version(response["bridge_version"], "bridge_version")
        if (
            ide_id != discovery["ide_id"]
            or ide_version != discovery["ide_version"]
            or bridge_version != discovery["bridge_version"]
        ):
            raise ValueError("IDE bridge identity changed after capability discovery")
        try:
            completeness = EvidenceCompleteness(response["completeness"])
        except (TypeError, ValueError) as exc:
            raise ValueError("IDE bridge completeness value is invalid") from exc
        payload = response["payload"]
        if not isinstance(payload, Mapping):
            raise ValueError("IDE evidence payload must be a JSON object")
        content = json.dumps(
            {"ide_id": ide_id, "operation": operation, "payload": payload},
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
            allow_nan=False,
        ).encode("utf-8")
        if not content or len(content) > _MAX_EVIDENCE_BYTES:
            raise ValueError("IDE evidence exceeds the serialized byte limit")

        return self._registry.capture_evidence(
            self,
            capability_id=_CAPABILITY_ID,
            operation=operation,
            request_id=request_id,
            source_kind=EvidenceSourceKind.IDE_INTEGRATION,
            target_kind=_TARGET_KIND,
            target_id=workspace_id,
            locator=f"{ide_id}/{operation}",
            observed_at=observed_at,
            content=content,
            content_type="application/json",
            completeness=completeness,
        )

    def read_evidence(self, *, request_id: str, content_ref: str) -> bytes | None:
        return self._registry.read_evidence(request_id=request_id, content_ref=content_ref)
