"""Versioned declarative contract for dynamically discovered Runtime extensions.

Parsing this document establishes structural validity only. It does not establish
publisher trust, artifact authenticity, install authorization, or readiness.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

MAX_DESCRIPTOR_BYTES = 512 * 1024
MAX_TARGETS = 64
MAX_ARTIFACTS = 128
MAX_REQUIREMENTS = 256
MAX_DEPENDENCIES = 128
MAX_PROBES = 64
MAX_ARTIFACT_BYTES = 8 * 1024**3
MAX_PROBE_TIMEOUT_SECONDS = 120
_ID = re.compile(r"^[a-z][a-z0-9][a-z0-9._:-]{0,127}$")
_TOKEN = re.compile(r"^[a-z][a-z0-9._-]{0,63}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SOURCE_KINDS = frozenset({
    "github_release", "vendor_registry", "pypi", "conda", "oci",
    "homebrew", "system_package", "https_artifact",
})
_INSTALL_OPERATIONS = frozenset({
    "download_artifact", "verify_sha256", "extract_archive",
    "create_isolated_environment", "install_python_wheel",
    "install_package_manager_package", "register_runtime",
})
_INFERENCE_PROTOCOLS = frozenset({
    "openai_http", "http_json", "grpc", "cli_jsonl", "extension",
})
_PROBE_KINDS = frozenset({
    "process_version", "http_health", "protocol_handshake",
    "model_smoke_test", "device_enumeration",
})
_REQUIREMENT_KINDS = frozenset({
    "operating_system", "architecture", "cpu_feature", "gpu",
    "gpu_driver", "system_library", "python", "abi",
    "package_manager", "memory", "storage",
})


class RuntimeExtensionContractError(ValueError):
    """A Runtime Extension Descriptor is structurally or semantically invalid."""


@dataclass(frozen=True, slots=True)
class RuntimeExtensionTarget:
    target_id: str
    operating_system: str
    architecture: str
    abi: str | None
    accelerator: str | None


@dataclass(frozen=True, slots=True)
class RuntimeExtensionArtifact:
    artifact_id: str
    target_id: str
    source_ref: str
    media_type: str
    size_bytes: int
    sha256: str
    signature_ref: str | None


@dataclass(frozen=True, slots=True)
class RuntimeExtensionDependency:
    runtime_id: str
    version: str
    required: bool


@dataclass(frozen=True, slots=True)
class RuntimeExtensionRequirement:
    requirement_id: str
    kind: str
    name: str
    constraint: str
    required: bool


@dataclass(frozen=True, slots=True)
class RuntimeExtensionProbe:
    probe_id: str
    kind: str
    timeout_seconds: int
    capability: str | None


@dataclass(frozen=True, slots=True)
class RuntimeExtensionDescriptor:
    descriptor_id: str
    publisher_id: str
    publisher_name: str
    publisher_homepage: str
    runtime_id: str
    runtime_name: str
    version: str
    source_kind: str
    source_origin: str
    source_repository: str | None
    targets: tuple[RuntimeExtensionTarget, ...]
    artifacts: tuple[RuntimeExtensionArtifact, ...]
    requirements: tuple[RuntimeExtensionRequirement, ...]
    dependencies: tuple[RuntimeExtensionDependency, ...]
    installer_adapter_id: str
    install_operations: tuple[str, ...]
    inference_protocol: str
    supported_formats: tuple[str, ...]
    supported_tasks: tuple[str, ...]
    probes: tuple[RuntimeExtensionProbe, ...]


def _object(value: Any, field: str, allowed: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise RuntimeExtensionContractError(f"invalid_{field}")
    keys = set(value)
    if keys - allowed:
        raise RuntimeExtensionContractError(f"unknown_{field}_fields")
    if required - keys:
        raise RuntimeExtensionContractError(f"missing_{field}_fields")
    return value


def _text(value: Any, field: str, *, maximum: int = 256) -> str:
    if (
        not isinstance(value, str) or not value or value != value.strip()
        or len(value) > maximum or any(ord(char) < 32 for char in value)
    ):
        raise RuntimeExtensionContractError(f"invalid_{field}")
    return value


def _token(value: Any, field: str) -> str:
    result = _text(value, field, maximum=64)
    if not _TOKEN.fullmatch(result):
        raise RuntimeExtensionContractError(f"invalid_{field}")
    return result


def _identifier(value: Any, field: str) -> str:
    result = _text(value, field, maximum=128)
    if not _ID.fullmatch(result):
        raise RuntimeExtensionContractError(f"invalid_{field}")
    return result


def _bounded_int(value: Any, field: str, *, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise RuntimeExtensionContractError(f"invalid_{field}")
    return value


def _string_list(value: Any, field: str, *, maximum_items: int = 64) -> tuple[str, ...]:
    if not isinstance(value, list) or len(value) > maximum_items:
        raise RuntimeExtensionContractError(f"invalid_{field}")
    items = tuple(_token(item, field) for item in value)
    if len(set(items)) != len(items):
        raise RuntimeExtensionContractError(f"duplicate_{field}")
    return items


def _https_origin(value: Any, field: str) -> str:
    result = _text(value, field, maximum=512)
    try:
        parsed = urlsplit(result)
        port = parsed.port
    except ValueError as exc:
        raise RuntimeExtensionContractError(f"invalid_{field}") from exc
    if (
        parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
        or parsed.password is not None or parsed.path not in ("", "/")
        or parsed.query or parsed.fragment or port not in (None, 443)
    ):
        raise RuntimeExtensionContractError(f"invalid_{field}")
    return f"https://{parsed.hostname.lower()}"


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeExtensionContractError("duplicate_json_key")
        result[key] = value
    return result


def parse_runtime_extension_descriptor(
    payload: str | bytes,
) -> RuntimeExtensionDescriptor:
    """Parse bounded descriptor JSON without granting trust or execution authority."""
    if isinstance(payload, str):
        encoded = payload.encode("utf-8")
    elif isinstance(payload, bytes):
        encoded = payload
    else:
        raise RuntimeExtensionContractError("descriptor_payload_invalid")
    if not encoded or len(encoded) > MAX_DESCRIPTOR_BYTES:
        raise RuntimeExtensionContractError("descriptor_payload_size_invalid")
    try:
        raw = json.loads(
            encoded.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeExtensionContractError("non_finite_json_number")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise RuntimeExtensionContractError("descriptor_json_invalid") from exc

    root = _object(raw, "descriptor", {
        "schema_version", "descriptor_id", "publisher", "runtime", "source",
        "targets", "artifacts", "requirements", "dependencies", "installation", "inference", "probes",
    }, {
        "schema_version", "descriptor_id", "publisher", "runtime", "source",
        "targets", "artifacts", "requirements", "dependencies", "installation", "inference", "probes",
    })
    if root["schema_version"] != 1 or isinstance(root["schema_version"], bool):
        raise RuntimeExtensionContractError("unsupported_descriptor_schema_version")
    descriptor_id = _identifier(root["descriptor_id"], "descriptor_id")

    publisher = _object(root["publisher"], "publisher", {
        "publisher_id", "display_name", "homepage",
    }, {"publisher_id", "display_name", "homepage"})
    publisher_id = _identifier(publisher["publisher_id"], "publisher_id")
    publisher_name = _text(publisher["display_name"], "publisher_name")
    publisher_homepage = _https_origin(publisher["homepage"], "publisher_homepage")

    runtime = _object(root["runtime"], "runtime", {
        "runtime_id", "display_name", "version",
    }, {"runtime_id", "display_name", "version"})
    runtime_id = _identifier(runtime["runtime_id"], "runtime_id")
    runtime_name = _text(runtime["display_name"], "runtime_name")
    version = _text(runtime["version"], "runtime_version", maximum=128)

    source = _object(root["source"], "source", {
        "kind", "origin", "repository",
    }, {"kind", "origin"})
    source_kind = _token(source["kind"], "source_kind")
    if source_kind not in _SOURCE_KINDS:
        raise RuntimeExtensionContractError("unsupported_source_kind")
    source_origin = _https_origin(source["origin"], "source_origin")
    repository = source.get("repository")
    if repository is not None:
        repository = _text(repository, "source_repository", maximum=201)
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}", repository):
            raise RuntimeExtensionContractError("invalid_source_repository")

    raw_targets = root["targets"]
    if not isinstance(raw_targets, list) or not 1 <= len(raw_targets) <= MAX_TARGETS:
        raise RuntimeExtensionContractError("invalid_descriptor_targets")
    targets: list[RuntimeExtensionTarget] = []
    target_ids: set[str] = set()
    for item in raw_targets:
        item = _object(item, "target", {
            "target_id", "operating_system", "architecture", "abi", "accelerator",
        }, {"target_id", "operating_system", "architecture"})
        target_id = _token(item["target_id"], "target_id")
        if target_id in target_ids:
            raise RuntimeExtensionContractError("duplicate_target_id")
        target_ids.add(target_id)
        abi = item.get("abi")
        accelerator = item.get("accelerator")
        targets.append(RuntimeExtensionTarget(
            target_id=target_id,
            operating_system=_token(item["operating_system"], "target_os"),
            architecture=_token(item["architecture"], "target_architecture"),
            abi=_token(abi, "target_abi") if abi is not None else None,
            accelerator=_token(accelerator, "target_accelerator") if accelerator is not None else None,
        ))

    raw_artifacts = root["artifacts"]
    if not isinstance(raw_artifacts, list) or not 1 <= len(raw_artifacts) <= MAX_ARTIFACTS:
        raise RuntimeExtensionContractError("invalid_descriptor_artifacts")
    artifacts: list[RuntimeExtensionArtifact] = []
    artifact_ids: set[str] = set()
    for item in raw_artifacts:
        item = _object(item, "artifact", {
            "artifact_id", "target_id", "source_ref", "media_type",
            "size_bytes", "sha256", "signature_ref",
        }, {
            "artifact_id", "target_id", "source_ref", "media_type",
            "size_bytes", "sha256",
        })
        artifact_id = _token(item["artifact_id"], "artifact_id")
        if artifact_id in artifact_ids:
            raise RuntimeExtensionContractError("duplicate_artifact_id")
        artifact_ids.add(artifact_id)
        target_id = _token(item["target_id"], "artifact_target_id")
        if target_id not in target_ids:
            raise RuntimeExtensionContractError("artifact_target_not_declared")
        digest = _text(item["sha256"], "artifact_sha256", maximum=64)
        if not _SHA256.fullmatch(digest):
            raise RuntimeExtensionContractError("invalid_artifact_sha256")
        signature_ref = item.get("signature_ref")
        artifacts.append(RuntimeExtensionArtifact(
            artifact_id=artifact_id,
            target_id=target_id,
            source_ref=_text(item["source_ref"], "artifact_source_ref", maximum=512),
            media_type=_text(item["media_type"], "artifact_media_type", maximum=128),
            size_bytes=_bounded_int(
                item["size_bytes"], "artifact_size_bytes",
                minimum=1, maximum=MAX_ARTIFACT_BYTES,
            ),
            sha256=digest,
            signature_ref=_text(signature_ref, "artifact_signature_ref", maximum=512)
            if signature_ref is not None else None,
        ))

    raw_requirements = root["requirements"]
    if not isinstance(raw_requirements, list) or len(raw_requirements) > MAX_REQUIREMENTS:
        raise RuntimeExtensionContractError("invalid_descriptor_requirements")
    requirements: list[RuntimeExtensionRequirement] = []
    requirement_ids: set[str] = set()
    for item in raw_requirements:
        item = _object(item, "requirement", {
            "requirement_id", "kind", "name", "constraint", "required",
        }, {"requirement_id", "kind", "name", "constraint", "required"})
        requirement_id = _token(item["requirement_id"], "requirement_id")
        if requirement_id in requirement_ids:
            raise RuntimeExtensionContractError("duplicate_requirement_id")
        requirement_ids.add(requirement_id)
        kind = _token(item["kind"], "requirement_kind")
        if kind not in _REQUIREMENT_KINDS or not isinstance(item["required"], bool):
            raise RuntimeExtensionContractError("invalid_requirement")
        requirements.append(RuntimeExtensionRequirement(
            requirement_id=requirement_id,
            kind=kind,
            name=_text(item["name"], "requirement_name", maximum=128),
            constraint=_text(item["constraint"], "requirement_constraint", maximum=256),
            required=item["required"],
        ))

    raw_dependencies = root["dependencies"]
    if not isinstance(raw_dependencies, list) or len(raw_dependencies) > MAX_DEPENDENCIES:
        raise RuntimeExtensionContractError("invalid_descriptor_dependencies")
    dependencies: list[RuntimeExtensionDependency] = []
    dependency_ids: set[str] = set()
    for item in raw_dependencies:
        item = _object(item, "dependency", {
            "runtime_id", "version", "required",
        }, {"runtime_id", "version", "required"})
        dependency_runtime_id = _identifier(item["runtime_id"], "dependency_runtime_id")
        if dependency_runtime_id in dependency_ids or dependency_runtime_id == runtime_id:
            raise RuntimeExtensionContractError("duplicate_or_recursive_runtime_dependency")
        dependency_ids.add(dependency_runtime_id)
        if not isinstance(item["required"], bool):
            raise RuntimeExtensionContractError("invalid_dependency_required")
        dependencies.append(RuntimeExtensionDependency(
            runtime_id=dependency_runtime_id,
            version=_text(item["version"], "dependency_version", maximum=128),
            required=item["required"],
        ))

    installation = _object(root["installation"], "installation", {
        "adapter_id", "operations",
    }, {"adapter_id", "operations"})
    adapter_id = _token(installation["adapter_id"], "installer_adapter_id")
    operations = _string_list(installation["operations"], "install_operation", maximum_items=16)
    if not operations or any(operation not in _INSTALL_OPERATIONS for operation in operations):
        raise RuntimeExtensionContractError("unsupported_install_operation")
    if operations[-1] != "register_runtime":
        raise RuntimeExtensionContractError("runtime_registration_must_be_last")

    inference = _object(root["inference"], "inference", {
        "protocol", "formats", "tasks",
    }, {"protocol", "formats", "tasks"})
    protocol = _token(inference["protocol"], "inference_protocol")
    if protocol not in _INFERENCE_PROTOCOLS:
        raise RuntimeExtensionContractError("unsupported_inference_protocol")
    formats = _string_list(inference["formats"], "inference_format")
    tasks = _string_list(inference["tasks"], "inference_task")
    if not formats or not tasks:
        raise RuntimeExtensionContractError("inference_capabilities_required")

    raw_probes = root["probes"]
    if not isinstance(raw_probes, list) or not 1 <= len(raw_probes) <= MAX_PROBES:
        raise RuntimeExtensionContractError("invalid_descriptor_probes")
    probes: list[RuntimeExtensionProbe] = []
    probe_ids: set[str] = set()
    for item in raw_probes:
        item = _object(item, "probe", {
            "probe_id", "kind", "timeout_seconds", "capability",
        }, {"probe_id", "kind", "timeout_seconds"})
        probe_id = _token(item["probe_id"], "probe_id")
        if probe_id in probe_ids:
            raise RuntimeExtensionContractError("duplicate_probe_id")
        probe_ids.add(probe_id)
        kind = _token(item["kind"], "probe_kind")
        if kind not in _PROBE_KINDS:
            raise RuntimeExtensionContractError("unsupported_probe_kind")
        capability = item.get("capability")
        probes.append(RuntimeExtensionProbe(
            probe_id=probe_id,
            kind=kind,
            timeout_seconds=_bounded_int(
                item["timeout_seconds"], "probe_timeout",
                minimum=1, maximum=MAX_PROBE_TIMEOUT_SECONDS,
            ),
            capability=_token(capability, "probe_capability") if capability is not None else None,
        ))

    return RuntimeExtensionDescriptor(
        descriptor_id=descriptor_id,
        publisher_id=publisher_id,
        publisher_name=publisher_name,
        publisher_homepage=publisher_homepage,
        runtime_id=runtime_id,
        runtime_name=runtime_name,
        version=version,
        source_kind=source_kind,
        source_origin=source_origin,
        source_repository=repository,
        targets=tuple(targets),
        artifacts=tuple(artifacts),
        requirements=tuple(requirements),
        dependencies=tuple(dependencies),
        installer_adapter_id=adapter_id,
        install_operations=operations,
        inference_protocol=protocol,
        supported_formats=formats,
        supported_tasks=tasks,
        probes=tuple(probes),
    )
