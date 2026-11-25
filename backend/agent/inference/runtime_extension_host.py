"""Signed Runtime Extension admission and sandbox dispatch boundary.

Only bounded WebAssembly modules are admitted. Signature verification and capability
grants do not themselves authorize execution; execution requires an injected,
application-owned sandbox implementing the declared isolation profile.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore

MAX_EXTENSION_MANIFEST_BYTES = 64 * 1024
MAX_EXTENSION_MODULE_BYTES = 64 * 1024 * 1024
MAX_EXTENSION_OUTPUT_BYTES = 1024 * 1024
EXTENSION_ABI = "myagent-runtime-extension/1"
MODEL_ADAPTER_ABI = "myagent-model-adapter/1"
_WASM_HEADER = b"\x00asm\x01\x00\x00\x00"
_ID = re.compile(r"^[a-z][a-z0-9][a-z0-9._:-]{0,127}$")
_TOKEN = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_KEY_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SIGNATURE = re.compile(r"^[A-Za-z0-9_-]{86}$")
_ALLOWED_CAPABILITIES = frozenset({
    "inference.custom_protocol",
    "inference.model_adapter",
    "source.metadata_read",
    "installer.plan_contribute",
})
_REQUIRED_ISOLATION = frozenset({
    "no_filesystem",
    "no_network",
    "no_process",
    "no_environment",
    "bounded_memory",
    "bounded_fuel",
    "no_wasi",
    "no_host_imports",
})


class RuntimeExtensionError(ValueError):
    """A signed Runtime Extension failed admission or execution policy."""


@dataclass(frozen=True, slots=True)
class RuntimeExtensionModelAdapterSpec:
    """Signed, declarative model compatibility claims for a future app-owned adapter."""

    abi: str
    supported_formats: tuple[str, ...]
    supported_tasks: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RuntimeExtensionManifest:
    extension_id: str
    version: str
    publisher_id: str
    abi: str
    module_size_bytes: int
    module_sha256: str
    capabilities: tuple[str, ...]
    model_adapter: RuntimeExtensionModelAdapterSpec | None = None


@dataclass(frozen=True, slots=True)
class VerifiedRuntimeExtension:
    manifest: RuntimeExtensionManifest
    module: bytes
    signing_key_id: str
    granted_capabilities: frozenset[str]


@dataclass(frozen=True, slots=True)
class RuntimeExtensionSandboxPolicy:
    max_memory_bytes: int = 128 * 1024 * 1024
    max_fuel: int = 10_000_000
    max_execution_seconds: int = 5
    max_input_bytes: int = 256 * 1024
    max_output_bytes: int = MAX_EXTENSION_OUTPUT_BYTES

    def __post_init__(self) -> None:
        bounds = (
            (self.max_memory_bytes, 1, 512 * 1024 * 1024),
            (self.max_fuel, 1, 100_000_000),
            (self.max_execution_seconds, 1, 30),
            (self.max_input_bytes, 1, 1024 * 1024),
            (self.max_output_bytes, 1, MAX_EXTENSION_OUTPUT_BYTES),
        )
        if any(
            isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high
            for value, low, high in bounds
        ):
            raise RuntimeExtensionError("extension_sandbox_policy_invalid")


class RuntimeExtensionTrustPolicy:
    """Publisher-bound extension trust using release-owned, revocation-aware roots."""

    def __init__(
        self,
        *,
        trust_store: RuntimeManifestTrustStore,
        publisher_by_key_id: Mapping[str, str],
        revoked_extension_ids: frozenset[str] = frozenset(),
    ) -> None:
        if not isinstance(trust_store, RuntimeManifestTrustStore):
            raise TypeError("trust_store_must_be_runtime_manifest_trust_store")
        if not trust_store.trust_domain.startswith("runtime-extension-"):
            raise RuntimeExtensionError("extension_trust_domain_invalid")
        if not isinstance(publisher_by_key_id, Mapping) or not publisher_by_key_id:
            raise RuntimeExtensionError("extension_publisher_key_map_required")
        mapping: dict[str, str] = {}
        for key_id, publisher_id in publisher_by_key_id.items():
            if (
                not isinstance(key_id, str)
                or key_id not in trust_store.trusted_public_keys
                or not isinstance(publisher_id, str)
                or not _ID.fullmatch(publisher_id)
            ):
                raise RuntimeExtensionError("extension_publisher_key_map_invalid")
            mapping[key_id] = publisher_id
        if (
            not isinstance(revoked_extension_ids, frozenset)
            or any(not isinstance(item, str) or not _ID.fullmatch(item)
                   for item in revoked_extension_ids)
        ):
            raise RuntimeExtensionError("extension_revocation_policy_invalid")
        self._trust_store = trust_store
        self._publisher_by_key_id = mapping
        self._revoked_extension_ids = revoked_extension_ids

    def is_revoked(self, extension_id: str) -> bool:
        return extension_id in self._revoked_extension_ids

    def verify_signature(
        self,
        payload: bytes,
        envelope: Mapping[str, Any],
        *,
        publisher_id: str,
    ) -> str:
        if not isinstance(payload, bytes) or not payload or len(payload) > MAX_EXTENSION_MANIFEST_BYTES:
            raise RuntimeExtensionError("extension_manifest_size_invalid")
        if not isinstance(envelope, Mapping) or set(envelope) != {
            "algorithm", "key_id", "signature"
        }:
            raise RuntimeExtensionError("extension_signature_envelope_invalid")
        key_id = envelope.get("key_id")
        encoded = envelope.get("signature")
        if envelope.get("algorithm") != "Ed25519":
            raise RuntimeExtensionError("extension_signature_algorithm_unsupported")
        if not isinstance(key_id, str) or not _KEY_ID.fullmatch(key_id):
            raise RuntimeExtensionError("extension_signing_key_id_invalid")
        if self._publisher_by_key_id.get(key_id) != publisher_id:
            raise RuntimeExtensionError("extension_publisher_key_mismatch")
        if not isinstance(encoded, str) or not _SIGNATURE.fullmatch(encoded):
            raise RuntimeExtensionError("extension_signature_encoding_invalid")
        try:
            signature = base64.b64decode(encoded + "==", altchars=b"-_", validate=True)
            if (
                len(signature) != 64
                or base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=") != encoded
            ):
                raise ValueError("invalid_signature")
            Ed25519PublicKey.from_public_bytes(
                self._trust_store.trusted_public_keys[key_id]
            ).verify(signature, payload)
        except (binascii.Error, ValueError, InvalidSignature) as exc:
            raise RuntimeExtensionError("extension_signature_invalid") from exc
        return key_id


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeExtensionError("extension_manifest_duplicate_key")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise RuntimeExtensionError("extension_manifest_non_finite_number")


def parse_runtime_extension_manifest(payload: bytes) -> RuntimeExtensionManifest:
    if (
        not isinstance(payload, bytes)
        or not payload
        or len(payload) > MAX_EXTENSION_MANIFEST_BYTES
    ):
        raise RuntimeExtensionError("extension_manifest_size_invalid")
    try:
        document = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
    except RuntimeExtensionError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise RuntimeExtensionError("extension_manifest_json_invalid") from exc
    fields = {
        "schema_version", "extension_id", "version", "publisher_id", "abi",
        "module_size_bytes", "module_sha256", "capabilities",
    }
    if (
        not isinstance(document, dict)
        or not fields.issubset(document)
        or not set(document).issubset(fields | {"model_adapter"})
    ):
        raise RuntimeExtensionError("extension_manifest_schema_invalid")
    if (
        isinstance(document["schema_version"], bool)
        or document["schema_version"] != 1
        or not isinstance(document["schema_version"], int)
    ):
        raise RuntimeExtensionError("extension_manifest_schema_unsupported")
    for field in ("extension_id", "publisher_id"):
        if not isinstance(document[field], str) or not _ID.fullmatch(document[field]):
            raise RuntimeExtensionError(f"extension_{field}_invalid")
    version = document["version"]
    if (
        not isinstance(version, str)
        or not version
        or len(version) > 64
        or version != version.strip()
        or any(ord(char) < 32 for char in version)
    ):
        raise RuntimeExtensionError("extension_version_invalid")
    if document["abi"] != EXTENSION_ABI:
        raise RuntimeExtensionError("extension_abi_unsupported")
    size = document["module_size_bytes"]
    if (
        isinstance(size, bool)
        or not isinstance(size, int)
        or not 8 <= size <= MAX_EXTENSION_MODULE_BYTES
    ):
        raise RuntimeExtensionError("extension_module_size_invalid")
    digest = document["module_sha256"]
    if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
        raise RuntimeExtensionError("extension_module_digest_invalid")
    capabilities = document["capabilities"]
    if (
        not isinstance(capabilities, list)
        or not capabilities
        or len(capabilities) > len(_ALLOWED_CAPABILITIES)
        or any(not isinstance(item, str) or not _TOKEN.fullmatch(item) for item in capabilities)
        or len(set(capabilities)) != len(capabilities)
        or not set(capabilities).issubset(_ALLOWED_CAPABILITIES)
    ):
        raise RuntimeExtensionError("extension_capabilities_invalid")
    adapter_document = document.get("model_adapter")
    model_adapter = None
    if "inference.model_adapter" in capabilities:
        if (
            not isinstance(adapter_document, dict)
            or set(adapter_document) != {"abi", "supported_formats", "supported_tasks"}
            or adapter_document.get("abi") != MODEL_ADAPTER_ABI
        ):
            raise RuntimeExtensionError("extension_model_adapter_contract_invalid")
        parsed_lists: dict[str, tuple[str, ...]] = {}
        for field in ("supported_formats", "supported_tasks"):
            values = adapter_document.get(field)
            if (
                not isinstance(values, list)
                or not 1 <= len(values) <= 8
                or any(not isinstance(item, str) or not _TOKEN.fullmatch(item) for item in values)
                or len(set(values)) != len(values)
            ):
                raise RuntimeExtensionError(f"extension_model_adapter_{field}_invalid")
            parsed_lists[field] = tuple(sorted(values))
        model_adapter = RuntimeExtensionModelAdapterSpec(
            abi=MODEL_ADAPTER_ABI,
            supported_formats=parsed_lists["supported_formats"],
            supported_tasks=parsed_lists["supported_tasks"],
        )
    elif adapter_document is not None:
        raise RuntimeExtensionError("extension_model_adapter_capability_required")

    return RuntimeExtensionManifest(
        extension_id=document["extension_id"],
        version=version,
        publisher_id=document["publisher_id"],
        abi=document["abi"],
        module_size_bytes=size,
        module_sha256=digest,
        capabilities=tuple(sorted(capabilities)),
        model_adapter=model_adapter,
    )


class RuntimeExtensionSandbox(Protocol):
    """Trusted app-owned WASM sandbox; implementations must enforce this profile."""

    isolation_guarantees: frozenset[str]

    async def execute(
        self,
        *,
        module: bytes,
        input_payload: bytes,
        capabilities: frozenset[str],
        policy: RuntimeExtensionSandboxPolicy,
    ) -> bytes: ...


class RuntimeExtensionHost:
    """Verify and dispatch signed WASM extensions through an app-owned sandbox."""

    def __init__(
        self,
        *,
        trust_policy: RuntimeExtensionTrustPolicy,
        sandbox: RuntimeExtensionSandbox | None = None,
        sandbox_policy: RuntimeExtensionSandboxPolicy | None = None,
    ) -> None:
        self._trust_policy = trust_policy
        self._sandbox = sandbox
        self._sandbox_policy = sandbox_policy or RuntimeExtensionSandboxPolicy()

    def admit(
        self,
        *,
        manifest_payload: bytes,
        signature_envelope: Mapping[str, Any],
        module: bytes,
        granted_capabilities: frozenset[str],
    ) -> VerifiedRuntimeExtension:
        manifest = parse_runtime_extension_manifest(manifest_payload)
        if self._trust_policy.is_revoked(manifest.extension_id):
            raise RuntimeExtensionError("extension_revoked")
        key_id = self._trust_policy.verify_signature(
            manifest_payload, signature_envelope, publisher_id=manifest.publisher_id
        )
        if (
            not isinstance(module, bytes)
            or len(module) != manifest.module_size_bytes
            or len(module) > MAX_EXTENSION_MODULE_BYTES
            or hashlib.sha256(module).hexdigest() != manifest.module_sha256
        ):
            raise RuntimeExtensionError("extension_module_digest_mismatch")
        if not module.startswith(_WASM_HEADER):
            raise RuntimeExtensionError("extension_module_format_unsupported")
        if (
            not isinstance(granted_capabilities, frozenset)
            or not granted_capabilities.issubset(set(manifest.capabilities))
        ):
            raise RuntimeExtensionError("extension_capability_grant_invalid")
        return VerifiedRuntimeExtension(
            manifest=manifest,
            module=module,
            signing_key_id=key_id,
            granted_capabilities=granted_capabilities,
        )

    async def invoke(
        self,
        extension: VerifiedRuntimeExtension,
        *,
        input_payload: bytes,
        required_capability: str,
    ) -> bytes:
        if not isinstance(extension, VerifiedRuntimeExtension):
            raise RuntimeExtensionError("extension_not_verified")
        if (
            not isinstance(input_payload, bytes)
            or len(input_payload) > self._sandbox_policy.max_input_bytes
        ):
            raise RuntimeExtensionError("extension_input_size_invalid")
        if (
            not isinstance(required_capability, str)
            or not _TOKEN.fullmatch(required_capability)
            or required_capability not in extension.granted_capabilities
            or required_capability not in extension.manifest.capabilities
        ):
            raise RuntimeExtensionError("extension_capability_not_granted")
        sandbox = self._sandbox
        if sandbox is None:
            raise RuntimeExtensionError("extension_sandbox_unavailable")
        isolation = getattr(sandbox, "isolation_guarantees", None)
        if (
            not isinstance(isolation, frozenset)
            or not _REQUIRED_ISOLATION.issubset(isolation)
        ):
            raise RuntimeExtensionError("extension_sandbox_isolation_insufficient")
        result = await sandbox.execute(
            module=extension.module,
            input_payload=input_payload,
            capabilities=extension.granted_capabilities,
            policy=self._sandbox_policy,
        )
        if (
            not isinstance(result, bytes)
            or len(result) > self._sandbox_policy.max_output_bytes
        ):
            raise RuntimeExtensionError("extension_output_invalid")
        return result
