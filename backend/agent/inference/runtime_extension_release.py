"""Release-owned Runtime Extension trust configuration.

Only the signed application bundle (or an explicitly isolated Debug file) may
supply this policy. No user API or mutable application state can change trust.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from agent.inference.runtime_extension_descriptor_trust import (
    RuntimeExtensionDescriptorTrustPolicy,
)
from agent.inference.runtime_extension_host import (
    RuntimeExtensionHost,
    RuntimeExtensionTrustPolicy,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestTrustStore

_MAX_CONFIG_BYTES = 64 * 1024
_ID = re.compile(r"^[a-z][a-z0-9][a-z0-9._:-]{0,127}$")
_KEY_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_DEBUG_DOMAIN_PREFIX = "runtime-extension-myagent-debug-"
_DOMAIN = re.compile(r"^runtime-extension-[a-z0-9][a-z0-9._-]{0,95}$")


class RuntimeExtensionReleaseConfigError(ValueError):
    """Release-owned Extension trust configuration is invalid or unavailable."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_duplicate_key")
        result[key] = value
    return result


@dataclass(frozen=True, slots=True)
class RuntimeExtensionReleaseConfig:
    trust_store: RuntimeManifestTrustStore
    publisher_by_key_id: Mapping[str, str]
    revoked_extension_ids: frozenset[str]
    descriptor_publisher_by_key_id: Mapping[str, str]
    revoked_descriptor_ids: frozenset[str]

    @classmethod
    def from_json(cls, raw: str | bytes, *, debug_mode: bool = False) -> RuntimeExtensionReleaseConfig:
        if isinstance(raw, str):
            try:
                payload = raw.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise RuntimeExtensionReleaseConfigError("extension_trust_config_encoding_invalid") from exc
        elif isinstance(raw, bytes):
            payload = raw
        else:
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_type_invalid")
        if not payload or len(payload) > _MAX_CONFIG_BYTES:
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_size_invalid")
        try:
            document = json.loads(
                payload.decode("utf-8", errors="strict"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=lambda _value: (_ for _ in ()).throw(
                    RuntimeExtensionReleaseConfigError("extension_trust_config_nonfinite_number")
                ),
            )
        except RuntimeExtensionReleaseConfigError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_json_invalid") from exc
        required_fields = {
            "schema_version", "trust_store", "publisher_by_key_id",
            "revoked_extension_ids",
        }
        optional_fields = {
            "descriptor_publisher_by_key_id", "revoked_descriptor_ids",
        }
        if (
            not isinstance(document, dict)
            or not required_fields.issubset(document)
            or set(document) - required_fields - optional_fields
        ):
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_schema_invalid")
        version = document["schema_version"]
        if isinstance(version, bool) or not isinstance(version, int) or version != 1:
            raise RuntimeExtensionReleaseConfigError("extension_trust_config_schema_unsupported")
        try:
            trust_store = RuntimeManifestTrustStore.from_mapping(document["trust_store"])
        except (TypeError, ValueError) as exc:
            raise RuntimeExtensionReleaseConfigError("extension_trust_store_invalid") from exc
        domain = trust_store.trust_domain
        if not _DOMAIN.fullmatch(domain):
            raise RuntimeExtensionReleaseConfigError("extension_trust_domain_invalid")
        if debug_mode:
            if not domain.startswith(_DEBUG_DOMAIN_PREFIX):
                raise RuntimeExtensionReleaseConfigError("extension_debug_trust_domain_not_isolated")
        elif domain.startswith(_DEBUG_DOMAIN_PREFIX):
            raise RuntimeExtensionReleaseConfigError("extension_debug_trust_domain_forbidden_in_release")

        raw_publishers = document["publisher_by_key_id"]
        if not isinstance(raw_publishers, dict) or not raw_publishers:
            raise RuntimeExtensionReleaseConfigError("extension_publisher_map_required")
        publishers: dict[str, str] = {}
        for key_id, publisher_id in raw_publishers.items():
            if (
                not isinstance(key_id, str) or not _KEY_ID.fullmatch(key_id)
                or key_id not in trust_store.trusted_public_keys
                or not isinstance(publisher_id, str) or not _ID.fullmatch(publisher_id)
            ):
                raise RuntimeExtensionReleaseConfigError("extension_publisher_map_invalid")
            publishers[key_id] = publisher_id
        if set(publishers) != set(trust_store.trusted_public_keys):
            raise RuntimeExtensionReleaseConfigError("extension_publisher_map_incomplete")

        raw_revoked = document["revoked_extension_ids"]
        if not isinstance(raw_revoked, list):
            raise RuntimeExtensionReleaseConfigError("extension_revocation_list_invalid")
        revoked: set[str] = set()
        for extension_id in raw_revoked:
            if not isinstance(extension_id, str) or not _ID.fullmatch(extension_id):
                raise RuntimeExtensionReleaseConfigError("extension_revocation_id_invalid")
            if extension_id in revoked:
                raise RuntimeExtensionReleaseConfigError("extension_revocation_id_duplicate")
            revoked.add(extension_id)
        raw_descriptor_publishers = document.get("descriptor_publisher_by_key_id", {})
        if not isinstance(raw_descriptor_publishers, dict):
            raise RuntimeExtensionReleaseConfigError(
                "extension_descriptor_publisher_map_invalid"
            )
        descriptor_publishers: dict[str, str] = {}
        for key_id, publisher_id in raw_descriptor_publishers.items():
            if (
                not isinstance(key_id, str)
                or not _KEY_ID.fullmatch(key_id)
                or key_id not in trust_store.trusted_public_keys
                or not isinstance(publisher_id, str)
                or not _ID.fullmatch(publisher_id)
            ):
                raise RuntimeExtensionReleaseConfigError(
                    "extension_descriptor_publisher_map_invalid"
                )
            descriptor_publishers[key_id] = publisher_id

        raw_revoked_descriptors = document.get("revoked_descriptor_ids", [])
        if not isinstance(raw_revoked_descriptors, list):
            raise RuntimeExtensionReleaseConfigError(
                "extension_descriptor_revocation_list_invalid"
            )
        revoked_descriptors: set[str] = set()
        for descriptor_id in raw_revoked_descriptors:
            if not isinstance(descriptor_id, str) or not _ID.fullmatch(descriptor_id):
                raise RuntimeExtensionReleaseConfigError(
                    "extension_descriptor_revocation_id_invalid"
                )
            if descriptor_id in revoked_descriptors:
                raise RuntimeExtensionReleaseConfigError(
                    "extension_descriptor_revocation_id_duplicate"
                )
            revoked_descriptors.add(descriptor_id)

        return cls(
            trust_store=trust_store,
            publisher_by_key_id=MappingProxyType(publishers),
            revoked_extension_ids=frozenset(revoked),
            descriptor_publisher_by_key_id=MappingProxyType(descriptor_publishers),
            revoked_descriptor_ids=frozenset(revoked_descriptors),
        )

    def create_descriptor_trust_policy(self) -> RuntimeExtensionDescriptorTrustPolicy:
        if not self.descriptor_publisher_by_key_id:
            raise RuntimeExtensionReleaseConfigError(
                "extension_descriptor_publisher_map_required"
            )
        return RuntimeExtensionDescriptorTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id=self.descriptor_publisher_by_key_id,
            revoked_descriptor_ids=self.revoked_descriptor_ids,
        )

    def create_host(self) -> RuntimeExtensionHost:
        # Keep application import and unrelated API tests independent from the
        # optional native Wasmtime wheel; instantiate it only when extensions are enabled.
        from agent.inference.runtime_wasmtime_sandbox import WasmtimeRuntimeExtensionSandbox

        policy = RuntimeExtensionTrustPolicy(
            trust_store=self.trust_store,
            publisher_by_key_id=self.publisher_by_key_id,
            revoked_extension_ids=self.revoked_extension_ids,
        )
        return RuntimeExtensionHost(
            trust_policy=policy,
            sandbox=WasmtimeRuntimeExtensionSandbox(),
        )
