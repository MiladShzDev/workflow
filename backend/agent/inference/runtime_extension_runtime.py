"""Durable consent, revocation and active-Runtime dispatch for signed Extensions.

This module stores authorization metadata only. Extension bytes remain in the
managed package store and are re-verified by RuntimeExtensionHost on every dispatch.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock
from typing import Any

from agent.inference.runtime_extension_host import (
    MODEL_ADAPTER_ABI,
    RuntimeExtensionHost,
    VerifiedRuntimeExtension,
    parse_runtime_extension_manifest,
)
from agent.inference.runtime_file_lock import managed_runtime_file_lock
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord

_FILE_NAME = "runtime-extensions.json"
_MAX_STATE_BYTES = 2 * 1024 * 1024
_MAX_CONSENTS = 512
_MAX_BINDINGS = 256
_MAX_REVOCATIONS = 256
_MAX_CAPABILITY_REVOCATIONS = 512
_ID = re.compile(r"^[a-z][a-z0-9][a-z0-9._:-]{0,127}$")
_TOKEN = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class RuntimeExtensionStateError(RuntimeError):
    """Durable Extension authorization or dispatch state is invalid."""


def _timestamp() -> str:
    return datetime.now(UTC).isoformat()


def _target_dict(target: PlatformTarget) -> dict[str, str]:
    return {
        "os_name": target.os_name,
        "architecture": target.architecture,
        "backend": target.backend,
        "abi": target.abi,
    }


def _validate_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value or len(value) > 64:
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


@dataclass(frozen=True, slots=True)
class RuntimeExtensionBinding:
    """Immutable association between an installed Runtime and signed Extension."""

    runtime_id: str
    runtime_version: str
    target: PlatformTarget
    extension_id: str
    extension_version: str
    publisher_id: str
    module_sha256: str
    signing_key_id: str
    protocol_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.runtime_id, str) or not re.fullmatch(
            r"[a-z0-9][a-z0-9._-]{0,127}", self.runtime_id
        ):
            raise RuntimeExtensionStateError("extension_binding_runtime_id_invalid")
        if not isinstance(self.runtime_version, str) or not self.runtime_version or len(
            self.runtime_version
        ) > 128:
            raise RuntimeExtensionStateError("extension_binding_runtime_version_invalid")
        if not isinstance(self.target, PlatformTarget):
            raise RuntimeExtensionStateError("extension_binding_target_invalid")
        for field in ("extension_id", "publisher_id"):
            value = getattr(self, field)
            if not isinstance(value, str) or not _ID.fullmatch(value):
                raise RuntimeExtensionStateError(f"extension_binding_{field}_invalid")
        if not isinstance(self.extension_version, str) or not self.extension_version or len(
            self.extension_version
        ) > 64:
            raise RuntimeExtensionStateError("extension_binding_version_invalid")
        if not isinstance(self.module_sha256, str) or not _DIGEST.fullmatch(
            self.module_sha256
        ):
            raise RuntimeExtensionStateError("extension_binding_digest_invalid")
        if not isinstance(self.signing_key_id, str) or not re.fullmatch(
            r"[A-Za-z0-9._-]{1,128}", self.signing_key_id
        ):
            raise RuntimeExtensionStateError("extension_binding_signing_key_invalid")
        if not isinstance(self.protocol_id, str) or not _TOKEN.fullmatch(self.protocol_id):
            raise RuntimeExtensionStateError("extension_binding_protocol_invalid")

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_id": self.runtime_id,
            "runtime_version": self.runtime_version,
            "target": _target_dict(self.target),
            "extension_id": self.extension_id,
            "extension_version": self.extension_version,
            "publisher_id": self.publisher_id,
            "module_sha256": self.module_sha256,
            "signing_key_id": self.signing_key_id,
            "protocol_id": self.protocol_id,
        }

    @classmethod
    def from_dict(cls, value: Any) -> RuntimeExtensionBinding:
        fields = {
            "runtime_id", "runtime_version", "target", "extension_id",
            "extension_version", "publisher_id", "module_sha256",
            "signing_key_id", "protocol_id",
        }
        target = value.get("target") if isinstance(value, dict) else None
        if (
            not isinstance(value, dict) or set(value) != fields
            or not isinstance(target, dict)
            or set(target) != {"os_name", "architecture", "backend", "abi"}
            or any(not isinstance(item, str) for item in target.values())
        ):
            raise RuntimeExtensionStateError("extension_binding_record_invalid")
        try:
            platform_target = PlatformTarget(
                target["os_name"], target["architecture"], target["backend"], target["abi"]
            )
        except (TypeError, ValueError) as exc:
            raise RuntimeExtensionStateError("extension_binding_target_invalid") from exc
        return cls(
            runtime_id=value["runtime_id"], runtime_version=value["runtime_version"],
            target=platform_target, extension_id=value["extension_id"],
            extension_version=value["extension_version"], publisher_id=value["publisher_id"],
            module_sha256=value["module_sha256"], signing_key_id=value["signing_key_id"],
            protocol_id=value["protocol_id"],
        )


@dataclass(frozen=True, slots=True)
class RuntimeExtensionModelAdapterBinding:
    """Exact signed Extension binding for one active Runtime candidate/format/task."""

    runtime_id: str
    runtime_version: str
    target: PlatformTarget
    candidate_fingerprint: str
    extension_id: str
    extension_version: str
    publisher_id: str
    module_sha256: str
    package_sha256: str
    signing_key_id: str
    abi: str
    model_format: str
    task: str

    def __post_init__(self) -> None:
        if not isinstance(self.runtime_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", self.runtime_id):
            raise RuntimeExtensionStateError("model_adapter_binding_runtime_id_invalid")
        if not isinstance(self.runtime_version, str) or not self.runtime_version or len(self.runtime_version) > 128:
            raise RuntimeExtensionStateError("model_adapter_binding_runtime_version_invalid")
        if not isinstance(self.target, PlatformTarget):
            raise RuntimeExtensionStateError("model_adapter_binding_target_invalid")
        if not isinstance(self.candidate_fingerprint, str) or not _DIGEST.fullmatch(self.candidate_fingerprint):
            raise RuntimeExtensionStateError("model_adapter_binding_candidate_fingerprint_invalid")
        for field in ("extension_id", "publisher_id"):
            value = getattr(self, field)
            if not isinstance(value, str) or not _ID.fullmatch(value):
                raise RuntimeExtensionStateError(f"model_adapter_binding_{field}_invalid")
        if not isinstance(self.extension_version, str) or not self.extension_version or len(self.extension_version) > 64:
            raise RuntimeExtensionStateError("model_adapter_binding_extension_version_invalid")
        if not isinstance(self.module_sha256, str) or not _DIGEST.fullmatch(self.module_sha256):
            raise RuntimeExtensionStateError("model_adapter_binding_module_digest_invalid")
        if not isinstance(self.package_sha256, str) or not _DIGEST.fullmatch(self.package_sha256):
            raise RuntimeExtensionStateError("model_adapter_binding_package_digest_invalid")
        if not isinstance(self.signing_key_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", self.signing_key_id):
            raise RuntimeExtensionStateError("model_adapter_binding_signing_key_invalid")
        if self.abi != MODEL_ADAPTER_ABI:
            raise RuntimeExtensionStateError("model_adapter_binding_abi_invalid")
        for field in ("model_format", "task"):
            value = getattr(self, field)
            if not isinstance(value, str) or not _TOKEN.fullmatch(value):
                raise RuntimeExtensionStateError(f"model_adapter_binding_{field}_invalid")

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_id": self.runtime_id,
            "runtime_version": self.runtime_version,
            "target": _target_dict(self.target),
            "candidate_fingerprint": self.candidate_fingerprint,
            "extension_id": self.extension_id,
            "extension_version": self.extension_version,
            "publisher_id": self.publisher_id,
            "module_sha256": self.module_sha256,
            "package_sha256": self.package_sha256,
            "signing_key_id": self.signing_key_id,
            "abi": self.abi,
            "model_format": self.model_format,
            "task": self.task,
        }

    @classmethod
    def from_dict(cls, value: Any) -> RuntimeExtensionModelAdapterBinding:
        fields = {
            "runtime_id", "runtime_version", "target", "candidate_fingerprint",
            "extension_id", "extension_version", "publisher_id", "module_sha256",
            "package_sha256", "signing_key_id", "abi", "model_format", "task",
        }
        target = value.get("target") if isinstance(value, dict) else None
        if (
            not isinstance(value, dict) or set(value) != fields
            or not isinstance(target, dict)
            or set(target) != {"os_name", "architecture", "backend", "abi"}
            or any(not isinstance(item, str) for item in target.values())
        ):
            raise RuntimeExtensionStateError("model_adapter_binding_record_invalid")
        try:
            platform_target = PlatformTarget(
                target["os_name"], target["architecture"], target["backend"], target["abi"]
            )
        except (TypeError, ValueError) as exc:
            raise RuntimeExtensionStateError("model_adapter_binding_target_invalid") from exc
        return cls(
            runtime_id=value["runtime_id"], runtime_version=value["runtime_version"],
            target=platform_target, candidate_fingerprint=value["candidate_fingerprint"],
            extension_id=value["extension_id"], extension_version=value["extension_version"],
            publisher_id=value["publisher_id"], module_sha256=value["module_sha256"],
            package_sha256=value["package_sha256"], signing_key_id=value["signing_key_id"], abi=value["abi"],
            model_format=value["model_format"], task=value["task"],
        )


class RuntimeExtensionStateStore:
    """Atomic, cross-process durable store for consent, revocation and bindings.

    The application state root must already exist. Reads never provision files or
    directories. Schema v2 adds typed model-adapter bindings and migrates v1 on read.
    """

    def __init__(self, app_state_root: str | Path) -> None:
        root = Path(app_state_root).expanduser()
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise RuntimeExtensionStateError("unsafe_application_state_root")
        self._root = root.resolve(strict=True)
        self._path = self._root / _FILE_NAME
        self._lock = RLock()

    @staticmethod
    def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeExtensionStateError("extension_state_duplicate_key")
            result[key] = value
        return result

    @property
    def app_state_root(self) -> Path:
        """Return the already-provisioned root used by adjacent managed stores."""
        return self._root

    def _empty(self) -> dict[str, Any]:
        return {
            "schema_version": 2, "consents": [], "revocations": [],
            "capability_revocations": [], "bindings": [], "model_adapter_bindings": [],
        }

    def _load(self) -> dict[str, Any]:
        if self._path.is_symlink():
            raise RuntimeExtensionStateError("unsafe_extension_state")
        if not self._path.exists():
            return self._empty()
        if not self._path.is_file() or self._path.stat().st_size > _MAX_STATE_BYTES:
            raise RuntimeExtensionStateError("unsafe_extension_state")
        try:
            state = json.loads(
                self._path.read_text(encoding="utf-8"),
                object_pairs_hook=self._reject_duplicate_keys,
            )
        except (OSError, UnicodeError, ValueError, RecursionError) as exc:
            raise RuntimeExtensionStateError("invalid_extension_state") from exc
        legacy_fields = {"schema_version", "consents", "revocations", "capability_revocations", "bindings"}
        current_fields = legacy_fields | {"model_adapter_bindings"}
        if not isinstance(state, dict) or type(state.get("schema_version")) is not int:
            raise RuntimeExtensionStateError("invalid_extension_state")
        if state["schema_version"] == 1 and set(state) == legacy_fields:
            state = {**state, "schema_version": 2, "model_adapter_bindings": []}
        if (
            set(state) != current_fields
            or state["schema_version"] != 2
            or not isinstance(state["consents"], list)
            or len(state["consents"]) > _MAX_CONSENTS
            or not isinstance(state["revocations"], list)
            or len(state["revocations"]) > _MAX_REVOCATIONS
            or not isinstance(state["capability_revocations"], list)
            or len(state["capability_revocations"]) > _MAX_CAPABILITY_REVOCATIONS
            or not isinstance(state["bindings"], list)
            or len(state["bindings"]) > _MAX_BINDINGS
            or not isinstance(state["model_adapter_bindings"], list)
            or len(state["model_adapter_bindings"]) > _MAX_BINDINGS
        ):
            raise RuntimeExtensionStateError("invalid_extension_state")
        self._validate_state(state)
        return state

    @staticmethod
    def _validate_state(state: dict[str, Any]) -> None:
        consent_ids: set[str] = set()
        for item in state["consents"]:
            if (
                not isinstance(item, dict)
                or set(item) != {
                    "consent_id", "extension_id", "extension_version", "publisher_id", "signing_key_id",
                    "module_sha256", "approved", "capabilities", "recorded_at",
                }
                or not isinstance(item["consent_id"], str)
                or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", item["consent_id"])
                or item["consent_id"] in consent_ids
                or any(not isinstance(item[key], str) or not _ID.fullmatch(item[key])
                       for key in ("extension_id", "publisher_id"))
                or not isinstance(item["extension_version"], str)
                or not item["extension_version"] or len(item["extension_version"]) > 64
                or not isinstance(item["signing_key_id"], str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", item["signing_key_id"])
                or not isinstance(item["module_sha256"], str)
                or not _DIGEST.fullmatch(item["module_sha256"])
                or type(item["approved"]) is not bool
                or not isinstance(item["capabilities"], list)
                or len(item["capabilities"]) > 3
                or any(not isinstance(cap, str) or not _TOKEN.fullmatch(cap)
                       for cap in item["capabilities"])
                or len(set(item["capabilities"])) != len(item["capabilities"])
                or not _validate_timestamp(item["recorded_at"])
            ):
                raise RuntimeExtensionStateError("invalid_extension_consent_record")
            consent_ids.add(item["consent_id"])
        revoked_ids: set[str] = set()
        for item in state["revocations"]:
            if (
                not isinstance(item, dict)
                or set(item) != {"extension_id", "reason", "revoked_at"}
                or not isinstance(item["extension_id"], str)
                or not _ID.fullmatch(item["extension_id"])
                or item["extension_id"] in revoked_ids
                or not isinstance(item["reason"], str)
                or not item["reason"].strip() or len(item["reason"]) > 512
                or not _validate_timestamp(item["revoked_at"])
            ):
                raise RuntimeExtensionStateError("invalid_extension_revocation_record")
            revoked_ids.add(item["extension_id"])
        capability_keys: set[tuple[str, str, str, str, str, str]] = set()
        for item in state["capability_revocations"]:
            if (
                not isinstance(item, dict)
                or set(item) != {
                    "extension_id", "extension_version", "publisher_id", "signing_key_id",
                    "module_sha256", "capability", "reason", "revoked_at",
                }
                or any(not isinstance(item[key], str) or not _ID.fullmatch(item[key])
                       for key in ("extension_id", "publisher_id"))
                or not isinstance(item["extension_version"], str)
                or not item["extension_version"] or len(item["extension_version"]) > 64
                or not isinstance(item["signing_key_id"], str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", item["signing_key_id"])
                or not isinstance(item["module_sha256"], str)
                or not _DIGEST.fullmatch(item["module_sha256"])
                or not isinstance(item["capability"], str)
                or not _TOKEN.fullmatch(item["capability"])
                or not isinstance(item["reason"], str)
                or not item["reason"].strip() or len(item["reason"]) > 512
                or not _validate_timestamp(item["revoked_at"])
            ):
                raise RuntimeExtensionStateError("invalid_extension_capability_revocation")
            key = (
                item["extension_id"], item["extension_version"], item["publisher_id"], item["signing_key_id"],
                item["module_sha256"], item["capability"],
            )
            if key in capability_keys:
                raise RuntimeExtensionStateError("duplicate_extension_capability_revocation")
            capability_keys.add(key)
        bindings = [RuntimeExtensionBinding.from_dict(item) for item in state["bindings"]]
        keys = [(item.runtime_id, item.runtime_version, item.target, item.protocol_id) for item in bindings]
        if len(keys) != len(set(keys)):
            raise RuntimeExtensionStateError("duplicate_extension_binding")
        model_bindings = [
            RuntimeExtensionModelAdapterBinding.from_dict(item)
            for item in state["model_adapter_bindings"]
        ]
        model_keys = [
            (
                item.runtime_id, item.runtime_version, item.target,
                item.candidate_fingerprint, item.model_format, item.task,
            )
            for item in model_bindings
        ]
        if len(model_keys) != len(set(model_keys)):
            raise RuntimeExtensionStateError("duplicate_model_adapter_binding")

    def _save(self, state: dict[str, Any]) -> None:
        payload = json.dumps(
            state, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
        if len(payload) > _MAX_STATE_BYTES:
            raise RuntimeExtensionStateError("extension_state_capacity_exceeded")
        descriptor, temporary = tempfile.mkstemp(prefix=".runtime-extensions-", dir=self._root)
        try:
            if os.name != "nt":
                os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            if self._path.is_symlink():
                raise RuntimeExtensionStateError("unsafe_extension_state")
            os.replace(temporary, self._path)
            if os.name != "nt":
                directory = os.open(self._root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass

    def record_consent(
        self,
        extension: VerifiedRuntimeExtension,
        *,
        consent_id: str,
        approved: bool,
        capabilities: frozenset[str],
    ) -> None:
        if not isinstance(extension, VerifiedRuntimeExtension):
            raise RuntimeExtensionStateError("verified_extension_required")
        if (
            not isinstance(consent_id, str)
            or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", consent_id)
            or type(approved) is not bool
            or not isinstance(capabilities, frozenset)
            or not capabilities.issubset(set(extension.manifest.capabilities))
            or (not approved and capabilities)
            or (approved and not capabilities)
        ):
            raise RuntimeExtensionStateError("extension_consent_invalid")
        record = {
            "consent_id": consent_id,
            "extension_id": extension.manifest.extension_id,
            "extension_version": extension.manifest.version,
            "publisher_id": extension.manifest.publisher_id,
            "signing_key_id": extension.signing_key_id,
            "module_sha256": extension.manifest.module_sha256,
            "approved": approved,
            "capabilities": sorted(capabilities),
            "recorded_at": _timestamp(),
        }
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
            if any(item["consent_id"] == consent_id for item in state["consents"]):
                raise RuntimeExtensionStateError("extension_consent_id_conflict")
            if any(item["extension_id"] == record["extension_id"] for item in state["revocations"]):
                raise RuntimeExtensionStateError("extension_revoked")
            if any(
                item["extension_id"] == record["extension_id"]
                and item["extension_version"] == record["extension_version"]
                and item["publisher_id"] == record["publisher_id"]
                and item["signing_key_id"] == record["signing_key_id"]
                and item["module_sha256"] == record["module_sha256"]
                and item["capability"] in record["capabilities"]
                for item in state["capability_revocations"]
            ):
                raise RuntimeExtensionStateError("extension_capability_revoked")
            if len(state["consents"]) >= _MAX_CONSENTS:
                raise RuntimeExtensionStateError("extension_consent_capacity_exceeded")
            state["consents"].append(record)
            self._save(state)

    def granted_capabilities(
        self, extension_id: str, version: str, publisher_id: str, signing_key_id: str,
        module_sha256: str,
    ) -> frozenset[str]:
        with self._lock:
            state = self._load()
        if any(item["extension_id"] == extension_id for item in state["revocations"]):
            return frozenset()
        matching = [
            item for item in state["consents"]
            if item["extension_id"] == extension_id
            and item["extension_version"] == version
            and item["publisher_id"] == publisher_id
            and item["signing_key_id"] == signing_key_id
            and item["module_sha256"] == module_sha256
        ]
        if not matching or not matching[-1]["approved"]:
            return frozenset()
        revoked = {
            item["capability"] for item in state["capability_revocations"]
            if item["extension_id"] == extension_id
            and item["extension_version"] == version
            and item["publisher_id"] == publisher_id
            and item["signing_key_id"] == signing_key_id
            and item["module_sha256"] == module_sha256
        }
        return frozenset(matching[-1]["capabilities"]) - revoked

    def list_grants(self) -> tuple[dict[str, Any], ...]:
        """Return current effective package-scoped grants for the authenticated local UI."""
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
        revoked_extensions = {item["extension_id"] for item in state["revocations"]}
        revoked_capabilities = {
            (
                item["extension_id"], item["extension_version"], item["publisher_id"],
                item["signing_key_id"], item["module_sha256"], item["capability"],
            )
            for item in state["capability_revocations"]
        }
        latest: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
        for item in state["consents"]:
            identity = (
                item["extension_id"], item["extension_version"], item["publisher_id"],
                item["signing_key_id"], item["module_sha256"],
            )
            latest[identity] = item
        results: list[dict[str, Any]] = []
        for identity, item in latest.items():
            extension_id, version, publisher_id, signing_key_id, module_sha256 = identity
            if not item["approved"] or extension_id in revoked_extensions:
                continue
            capabilities = sorted(
                capability for capability in item["capabilities"]
                if (
                    extension_id, version, publisher_id, signing_key_id,
                    module_sha256, capability,
                ) not in revoked_capabilities
            )
            if not capabilities:
                continue
            results.append({
                "extension_id": extension_id,
                "version": version,
                "publisher_id": publisher_id,
                "signing_key_id": signing_key_id,
                "module_sha256": module_sha256,
                "capabilities": capabilities,
                "recorded_at": item["recorded_at"],
            })
        return tuple(sorted(results, key=lambda item: item["recorded_at"], reverse=True))

    def revoke_extension(self, extension_id: str, *, reason: str) -> None:
        if not isinstance(extension_id, str) or not _ID.fullmatch(extension_id):
            raise RuntimeExtensionStateError("extension_revocation_identity_invalid")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 512:
            raise RuntimeExtensionStateError("extension_revocation_reason_invalid")
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
            if any(item["extension_id"] == extension_id for item in state["revocations"]):
                return
            if len(state["revocations"]) >= _MAX_REVOCATIONS:
                raise RuntimeExtensionStateError("extension_revocation_capacity_exceeded")
            state["revocations"].append({
                "extension_id": extension_id, "reason": reason.strip(),
                "revoked_at": _timestamp(),
            })
            self._save(state)

    def revoke_capability(
        self,
        extension_id: str,
        version: str,
        publisher_id: str,
        signing_key_id: str,
        module_sha256: str,
        capability: str,
        *,
        reason: str,
    ) -> None:
        """Permanently revoke one capability for one exact signed package identity."""
        if (
            not isinstance(extension_id, str) or not _ID.fullmatch(extension_id)
            or not isinstance(publisher_id, str) or not _ID.fullmatch(publisher_id)
            or not isinstance(version, str) or not version or len(version) > 64
            or not isinstance(signing_key_id, str)
            or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", signing_key_id)
            or not isinstance(module_sha256, str) or not _DIGEST.fullmatch(module_sha256)
            or not isinstance(capability, str) or not _TOKEN.fullmatch(capability)
            or not isinstance(reason, str) or not reason.strip() or len(reason) > 512
        ):
            raise RuntimeExtensionStateError("extension_capability_revocation_invalid")
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
            identity = (extension_id, version, publisher_id, signing_key_id, module_sha256, capability)
            if any(
                (
                    item["extension_id"], item["extension_version"], item["publisher_id"],
                    item["signing_key_id"], item["module_sha256"], item["capability"],
                ) == identity
                for item in state["capability_revocations"]
            ):
                return
            if len(state["capability_revocations"]) >= _MAX_CAPABILITY_REVOCATIONS:
                raise RuntimeExtensionStateError("extension_capability_revocation_capacity_exceeded")
            state["capability_revocations"].append({
                "extension_id": extension_id,
                "extension_version": version,
                "publisher_id": publisher_id,
                "signing_key_id": signing_key_id,
                "module_sha256": module_sha256,
                "capability": capability,
                "reason": reason.strip(),
                "revoked_at": _timestamp(),
            })
            self._save(state)

    def is_revoked(self, extension_id: str) -> bool:
        with self._lock:
            state = self._load()
        return any(item["extension_id"] == extension_id for item in state["revocations"])

    def bind(self, binding: RuntimeExtensionBinding, runtime: RuntimeRecord) -> None:
        if not isinstance(binding, RuntimeExtensionBinding) or not isinstance(runtime, RuntimeRecord):
            raise RuntimeExtensionStateError("extension_binding_inputs_invalid")
        if (
            binding.runtime_id != runtime.runtime_id
            or binding.runtime_version != runtime.version
            or binding.target != runtime.target
        ):
            raise RuntimeExtensionStateError("extension_binding_runtime_mismatch")
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
            if any(item["extension_id"] == binding.extension_id for item in state["revocations"]):
                raise RuntimeExtensionStateError("extension_revoked")
            grants = self.granted_capabilities(
                binding.extension_id, binding.extension_version,
                binding.publisher_id, binding.signing_key_id, binding.module_sha256,
            )
            if "inference.custom_protocol" not in grants:
                raise RuntimeExtensionStateError("extension_protocol_consent_required")
            current = [RuntimeExtensionBinding.from_dict(item) for item in state["bindings"]]
            key = (binding.runtime_id, binding.runtime_version, binding.target, binding.protocol_id)
            existing = next((item for item in current if (
                item.runtime_id, item.runtime_version, item.target, item.protocol_id
            ) == key), None)
            if existing is not None:
                if existing != binding:
                    raise RuntimeExtensionStateError("extension_binding_conflict")
                return
            if len(current) >= _MAX_BINDINGS:
                raise RuntimeExtensionStateError("extension_binding_capacity_exceeded")
            state["bindings"].append(binding.to_dict())
            self._save(state)

    def binding(
        self, runtime_id: str, runtime_version: str, target: PlatformTarget, protocol_id: str
    ) -> RuntimeExtensionBinding | None:
        with self._lock:
            state = self._load()
        for item in state["bindings"]:
            binding = RuntimeExtensionBinding.from_dict(item)
            if (
                binding.runtime_id == runtime_id
                and binding.runtime_version == runtime_version
                and binding.target == target
                and binding.protocol_id == protocol_id
            ):
                return binding
        return None


    def bind_model_adapter(
        self,
        binding: RuntimeExtensionModelAdapterBinding,
        runtime: RuntimeRecord,
        extension: VerifiedRuntimeExtension,
        *,
        package_sha256: str,
    ) -> None:
        """Persist a model-adapter binding only for its exact active candidate and grant."""
        if (
            not isinstance(binding, RuntimeExtensionModelAdapterBinding)
            or not isinstance(runtime, RuntimeRecord)
            or not isinstance(extension, VerifiedRuntimeExtension)
            or not isinstance(package_sha256, str)
            or not _DIGEST.fullmatch(package_sha256)
            or binding.package_sha256 != package_sha256
        ):
            raise RuntimeExtensionStateError("model_adapter_binding_inputs_invalid")
        spec = extension.manifest.model_adapter
        if (
            not runtime.active
            or binding.runtime_id != runtime.runtime_id
            or binding.runtime_version != runtime.version
            or binding.target != runtime.target
            or binding.candidate_fingerprint != runtime.candidate_fingerprint
        ):
            raise RuntimeExtensionStateError("model_adapter_binding_runtime_mismatch")
        if (
            spec is None
            or binding.abi != spec.abi
            or binding.model_format not in spec.supported_formats
            or binding.task not in spec.supported_tasks
            or binding.extension_id != extension.manifest.extension_id
            or binding.extension_version != extension.manifest.version
            or binding.publisher_id != extension.manifest.publisher_id
            or binding.module_sha256 != extension.manifest.module_sha256
            or binding.signing_key_id != extension.signing_key_id
        ):
            raise RuntimeExtensionStateError("model_adapter_binding_extension_mismatch")
        with managed_runtime_file_lock(self._root), self._lock:
            state = self._load()
            if any(item["extension_id"] == binding.extension_id for item in state["revocations"]):
                raise RuntimeExtensionStateError("extension_revoked")
            grants = self.granted_capabilities(
                binding.extension_id, binding.extension_version,
                binding.publisher_id, binding.signing_key_id, binding.module_sha256,
            )
            if "inference.model_adapter" not in grants:
                raise RuntimeExtensionStateError("extension_model_adapter_consent_required")
            current = [
                RuntimeExtensionModelAdapterBinding.from_dict(item)
                for item in state["model_adapter_bindings"]
            ]
            key = (
                binding.runtime_id, binding.runtime_version, binding.target,
                binding.candidate_fingerprint, binding.model_format, binding.task,
            )
            existing = next((item for item in current if (
                item.runtime_id, item.runtime_version, item.target,
                item.candidate_fingerprint, item.model_format, item.task,
            ) == key), None)
            if existing is not None:
                if existing != binding:
                    raise RuntimeExtensionStateError("model_adapter_binding_conflict")
                return
            if len(current) >= _MAX_BINDINGS:
                raise RuntimeExtensionStateError("model_adapter_binding_capacity_exceeded")
            state["model_adapter_bindings"].append(binding.to_dict())
            self._save(state)

    def model_adapter_binding(
        self,
        runtime_id: str,
        runtime_version: str,
        target: PlatformTarget,
        candidate_fingerprint: str,
        model_format: str,
        task: str,
    ) -> RuntimeExtensionModelAdapterBinding | None:
        with self._lock:
            state = self._load()
        for item in state["model_adapter_bindings"]:
            binding = RuntimeExtensionModelAdapterBinding.from_dict(item)
            if (
                binding.runtime_id == runtime_id
                and binding.runtime_version == runtime_version
                and binding.target == target
                and binding.candidate_fingerprint == candidate_fingerprint
                and binding.model_format == model_format
                and binding.task == task
            ):
                return binding
        return None


class RuntimeExtensionProtocolDispatcher:
    """Dispatch a registered Extension protocol only for its exact active Runtime.

    The managed Runtime Registry is the source of installed/active identity. The
    Extension state store supplies consent and revocation. Manifest/signature and
    module digest are re-verified on each invocation; no caller-supplied grant is
    accepted by this dispatch surface.
    """

    def __init__(
        self,
        *,
        runtime_registry: ManagedRuntimeRegistry,
        state_store: RuntimeExtensionStateStore,
        extension_host: RuntimeExtensionHost,
    ) -> None:
        if not isinstance(runtime_registry, ManagedRuntimeRegistry):
            raise TypeError("managed_runtime_registry_required")
        if not isinstance(state_store, RuntimeExtensionStateStore):
            raise TypeError("runtime_extension_state_store_required")
        if not isinstance(extension_host, RuntimeExtensionHost):
            raise TypeError("runtime_extension_host_required")
        self._runtime_registry = runtime_registry
        self._state_store = state_store
        self._host = extension_host

    def bind_verified_extension(
        self,
        extension: VerifiedRuntimeExtension,
        *,
        runtime_id: str,
        runtime_version: str,
        target: PlatformTarget,
        protocol_id: str,
    ) -> RuntimeExtensionBinding:
        if not isinstance(extension, VerifiedRuntimeExtension):
            raise RuntimeExtensionStateError("verified_extension_required")
        runtime = self._runtime_registry.active(runtime_id, target)
        if runtime is None or runtime.version != runtime_version:
            raise RuntimeExtensionStateError("extension_runtime_not_active")
        binding = RuntimeExtensionBinding(
            runtime_id=runtime_id, runtime_version=runtime_version, target=target,
            extension_id=extension.manifest.extension_id,
            extension_version=extension.manifest.version,
            publisher_id=extension.manifest.publisher_id,
            module_sha256=extension.manifest.module_sha256,
            signing_key_id=extension.signing_key_id,
            protocol_id=protocol_id,
        )
        self._state_store.bind(binding, runtime)
        return binding

    async def dispatch(
        self,
        *,
        runtime_id: str,
        target: PlatformTarget,
        protocol_id: str,
        manifest_payload: bytes,
        signature_envelope: dict[str, Any],
        module: bytes,
        input_payload: bytes,
    ) -> bytes:
        runtime = self._runtime_registry.active(runtime_id, target)
        if runtime is None:
            raise RuntimeExtensionStateError("extension_runtime_not_active")
        binding = self._state_store.binding(
            runtime.runtime_id, runtime.version, runtime.target, protocol_id
        )
        if binding is None:
            raise RuntimeExtensionStateError("extension_protocol_not_registered")
        if self._state_store.is_revoked(binding.extension_id):
            raise RuntimeExtensionStateError("extension_revoked")
        manifest = parse_runtime_extension_manifest(manifest_payload)
        if (
            manifest.extension_id != binding.extension_id
            or manifest.version != binding.extension_version
            or manifest.publisher_id != binding.publisher_id
            or manifest.module_sha256 != binding.module_sha256
        ):
            raise RuntimeExtensionStateError("extension_identity_mismatch")
        grants = self._state_store.granted_capabilities(
            binding.extension_id, binding.extension_version,
            binding.publisher_id, binding.signing_key_id, binding.module_sha256,
        )
        if "inference.custom_protocol" not in grants:
            raise RuntimeExtensionStateError("extension_protocol_consent_required")
        extension = self._host.admit(
            manifest_payload=manifest_payload,
            signature_envelope=signature_envelope,
            module=module,
            granted_capabilities=grants,
        )
        if extension.signing_key_id != binding.signing_key_id:
            raise RuntimeExtensionStateError("extension_signing_key_changed")
        latest_runtime = self._runtime_registry.active(runtime_id, target)
        if latest_runtime is None or latest_runtime.identity != runtime.identity:
            raise RuntimeExtensionStateError("extension_runtime_not_active")
        if self._state_store.is_revoked(binding.extension_id):
            raise RuntimeExtensionStateError("extension_revoked")
        latest_grants = self._state_store.granted_capabilities(
            binding.extension_id, binding.extension_version,
            binding.publisher_id, binding.signing_key_id, binding.module_sha256,
        )
        if "inference.custom_protocol" not in latest_grants:
            raise RuntimeExtensionStateError("extension_protocol_consent_required")
        return await self._host.invoke(
            extension,
            input_payload=input_payload,
            required_capability="inference.custom_protocol",
        )
