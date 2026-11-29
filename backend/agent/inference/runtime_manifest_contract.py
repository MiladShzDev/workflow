"""Pure, side-effect-free parser for the versioned Runtime Manifest Contract v2.

Schema v1 remains a legacy review format. Parsing v2 establishes structural and
semantic validity only; it does not establish signature trust or installability.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import unquote, urlparse


class RuntimeManifestContractError(ValueError):
    """A Runtime Manifest Contract document is structurally or semantically invalid."""


MAX_MANIFEST_PAYLOAD_BYTES = 2 * 1024 * 1024
MAX_PACKAGES = 256
MAX_DEPENDENCIES_PER_PACKAGE = 128
MAX_CAPABILITIES = 64
MAX_ARTIFACT_BYTES = 8 * 1024**3
MAX_UNPACKED_BYTES = 16 * 1024**3
MAX_RAM_REQUIREMENT_BYTES = 16 * 1024**4
MAX_ROLLBACK_RESERVE_BYTES = 16 * 1024**3
MAX_ARCHIVE_ENTRIES = 100_000
MAX_PYTHON_WHEELS = 128
MAX_PYTHON_WHEEL_BYTES = 2 * 1024**3
MAX_PYTHON_WHEELHOUSE_BYTES = 6 * 1024**3
MAX_PYTHON_ENVIRONMENT_BYTES = 8 * 1024**3
MAX_PATH_LENGTH = 1024
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")
_ARCHIVE_FORMATS = frozenset({"zip", "tar.gz"})
_ENTRYPOINT_KINDS = frozenset({"native_executable", "platform_launcher"})
_TARGET_OS = frozenset({"darwin", "linux", "windows"})
_TARGET_ARCH = frozenset({"arm64", "x86_64"})
_TARGET_BACKENDS = frozenset({"cpu", "metal", "cuda", "vulkan"})


def _object(value: Any, field: str, allowed: set[str], required: set[str]) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise RuntimeManifestContractError(f"invalid_{field}")
    keys = set(value)
    if keys - allowed:
        raise RuntimeManifestContractError(f"unknown_{field}_fields")
    if required - keys:
        raise RuntimeManifestContractError(f"missing_{field}_fields")
    return value


def _string(value: Any, field: str, *, max_length: int = 256) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > max_length:
        raise RuntimeManifestContractError(f"invalid_{field}")
    return value


def _integer(value: Any, field: str, *, minimum: int = 0, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise RuntimeManifestContractError(f"invalid_{field}")
    return value


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeManifestContractError("duplicate_json_key")
        result[key] = value
    return result


def _reject_nonfinite_number(value: str) -> None:
    raise RuntimeManifestContractError("non_finite_json_number")


def _semver(value: Any, field: str) -> str:
    result = _string(value, field, max_length=128)
    match = _SEMVER_RE.fullmatch(result)
    if not match:
        raise RuntimeManifestContractError(f"invalid_{field}")
    prerelease = match.group(4)
    if prerelease is not None:
        for identifier in prerelease.split("."):
            if not identifier or (identifier.isdigit() and len(identifier) > 1 and identifier.startswith("0")):
                raise RuntimeManifestContractError(f"invalid_{field}")
    return result


def _compare_semver(left: str, right: str) -> int:
    """Compare SemVer precedence; build metadata is intentionally ignored."""
    lm = _SEMVER_RE.fullmatch(left)
    rm = _SEMVER_RE.fullmatch(right)
    assert lm is not None and rm is not None
    left_core = tuple(int(lm.group(index)) for index in (1, 2, 3))
    right_core = tuple(int(rm.group(index)) for index in (1, 2, 3))
    if left_core != right_core:
        return 1 if left_core > right_core else -1
    lp, rp = lm.group(4), rm.group(4)
    if lp == rp:
        return 0
    if lp is None:
        return 1
    if rp is None:
        return -1
    li, ri = lp.split("."), rp.split(".")
    for lpart, rpart in zip(li, ri):
        if lpart == rpart:
            continue
        lnum, rnum = lpart.isdigit(), rpart.isdigit()
        if lnum and rnum:
            return 1 if int(lpart) > int(rpart) else -1
        if lnum != rnum:
            return -1 if lnum else 1
        return 1 if lpart > rpart else -1
    if len(li) == len(ri):
        return 0
    return 1 if len(li) > len(ri) else -1


def _safe_relative_path(value: Any, field: str) -> str:
    raw = _string(value, field, max_length=MAX_PATH_LENGTH)
    if "\\" in raw or raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise RuntimeManifestContractError(f"unsafe_{field}")
    # Reject encoded separators/traversal as well as literal traversal.
    decoded = unquote(raw)
    if decoded != raw and ("/" in decoded or "\\" in decoded or decoded.startswith("/")):
        raise RuntimeManifestContractError(f"unsafe_{field}")
    path = PurePosixPath(raw)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in raw.split("/")):
        raise RuntimeManifestContractError(f"unsafe_{field}")
    if not path.parts:
        raise RuntimeManifestContractError(f"unsafe_{field}")
    return raw


def _https_url(value: Any, field: str) -> str:
    raw = _string(value, field, max_length=2048)
    try:
        parsed = urlparse(raw)
        port = parsed.port
    except ValueError as exc:
        raise RuntimeManifestContractError(f"invalid_{field}") from exc
    if (
        parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
        or parsed.password is not None or parsed.fragment or port not in (None, 443)
    ):
        raise RuntimeManifestContractError(f"invalid_{field}")
    return raw


@dataclass(frozen=True, slots=True)
class RuntimeDependency:
    runtime_id: str
    version: str
    required: bool


@dataclass(frozen=True, slots=True)
class RuntimeArchiveContract:
    format: str
    size_bytes: int
    unpacked_size_bytes: int
    sha256: str
    max_entries: int
    allow_symlinks: bool


@dataclass(frozen=True, slots=True)
class RuntimeEntrypoint:
    path: str
    kind: str


@dataclass(frozen=True, slots=True)
class RuntimeProbePolicyContract:
    """Probe invocation policy carried by the trust-verified signed manifest."""
    health_arguments: tuple[str, ...]
    capability_arguments: tuple[str, ...]
    timeout_seconds: float
    environment: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class RuntimeResourceRequirements:
    minimum_ram_bytes: int
    download_bytes: int
    unpacked_bytes: int
    rollback_reserve_bytes: int


@dataclass(frozen=True, slots=True)
class RuntimeModelCompatibility:
    """Signed model-format/architecture/task capabilities supplied by a Runtime owner."""

    formats: tuple[str, ...]
    architectures: tuple[str, ...]
    tasks: tuple[str, ...]
    capabilities: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RuntimePythonWheelContract:
    """One exact wheel artifact admitted by the signed Runtime manifest."""

    project: str
    version: str
    filename: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class RuntimePythonEnvironmentContract:
    """Pinned interpreter and complete offline wheel set for one Runtime package."""

    implementation: str
    version: str
    wheelhouse_path: str
    venv_path: str
    max_installed_bytes: int
    wheels: tuple[RuntimePythonWheelContract, ...]


@dataclass(frozen=True, slots=True)
class RuntimeContractPackage:
    runtime_id: str
    version: str
    release_id: str
    os_name: str
    architecture: str
    backend: str
    abi: str
    minimum_app_version: str
    artifact_url: str
    archive: RuntimeArchiveContract
    entrypoint: RuntimeEntrypoint
    resources: RuntimeResourceRequirements
    dependencies: tuple[RuntimeDependency, ...]
    required_capabilities: tuple[str, ...]
    license_id: str | None = None
    source_url: str | None = None
    source_revision: str | None = None
    provenance_url: str | None = None
    probe_policy: RuntimeProbePolicyContract | None = None
    model_compatibility: RuntimeModelCompatibility | None = None
    python_environment: RuntimePythonEnvironmentContract | None = None

    @property
    def review_metadata_complete(self) -> bool:
        return all((self.license_id, self.source_url, self.source_revision, self.provenance_url))

    @property
    def target(self) -> tuple[str, str, str, str]:
        return (self.os_name, self.architecture, self.backend, self.abi)


@dataclass(frozen=True, slots=True)
class RuntimeManifestContract:
    schema_version: int
    packages: tuple[RuntimeContractPackage, ...]

    @classmethod
    def from_json_bytes(
        cls,
        payload: bytes,
        *,
        allowed_hosts: Iterable[str],
        max_payload_bytes: int = 2 * 1024 * 1024,
        **kwargs: Any,
    ) -> RuntimeManifestContract:
        """Decode bounded UTF-8 JSON and validate it without I/O or other side effects."""
        if (
            isinstance(max_payload_bytes, bool)
            or not isinstance(max_payload_bytes, int)
            or not 1 <= max_payload_bytes <= MAX_MANIFEST_PAYLOAD_BYTES
        ):
            raise ValueError("invalid_max_payload_bytes")
        if not isinstance(payload, bytes) or not payload or len(payload) > max_payload_bytes:
            raise RuntimeManifestContractError("invalid_or_oversized_manifest_payload")
        try:
            document = json.loads(
                payload.decode("utf-8", errors="strict"),
                object_pairs_hook=_reject_duplicate_keys,
                parse_constant=_reject_nonfinite_number,
            )
        except RuntimeManifestContractError:
            raise
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
            raise RuntimeManifestContractError("invalid_manifest_json") from exc
        return cls.from_dict(document, allowed_hosts=allowed_hosts, **kwargs)

    @classmethod
    def from_dict(
        cls,
        document: Any,
        *,
        allowed_hosts: Iterable[str],
        max_manifest_packages: int = MAX_PACKAGES,
        max_artifact_bytes: int = MAX_ARTIFACT_BYTES,
        max_unpacked_bytes: int = MAX_UNPACKED_BYTES,
    ) -> RuntimeManifestContract:
        top = _object(document, "manifest", {"schema_version", "packages", "manifest_sequence", "issued_at", "expires_at"}, {"schema_version", "packages"})
        version = top["schema_version"]
        if isinstance(version, bool) or not isinstance(version, int) or version != 2:
            raise RuntimeManifestContractError("unsupported_manifest_schema")
        if isinstance(max_manifest_packages, bool) or not isinstance(max_manifest_packages, int) or not 1 <= max_manifest_packages <= MAX_PACKAGES:
            raise ValueError("invalid_max_manifest_packages")
        if isinstance(max_artifact_bytes, bool) or not isinstance(max_artifact_bytes, int) or not 1 <= max_artifact_bytes <= MAX_ARTIFACT_BYTES:
            raise ValueError("invalid_max_artifact_bytes")
        if isinstance(max_unpacked_bytes, bool) or not isinstance(max_unpacked_bytes, int) or not 1 <= max_unpacked_bytes <= MAX_UNPACKED_BYTES:
            raise ValueError("invalid_max_unpacked_bytes")

        hosts = set()
        for host in allowed_hosts:
            if not isinstance(host, str) or not host or host != host.strip():
                continue
            hosts.add(host.lower().rstrip("."))
        if not hosts:
            raise ValueError("allowed_hosts_must_not_be_empty")

        raw_packages = top["packages"]
        if not isinstance(raw_packages, list) or not raw_packages or len(raw_packages) > max_manifest_packages:
            raise RuntimeManifestContractError("invalid_manifest_packages")

        packages: list[RuntimeContractPackage] = []
        identity_to_package: dict[tuple[str, str, tuple[str, str, str, str]], RuntimeContractPackage] = {}
        for raw in raw_packages:
            item = _object(raw, "package", {
                "runtime_id", "version", "release_id", "os", "architecture", "backend", "abi",
                "minimum_app_version", "artifact_url", "archive", "entrypoint", "resources",
                "dependencies", "required_capabilities", "license_id", "source_url",
                "source_revision", "provenance_url", "probe_policy", "model_compatibility", "python_environment",
            }, {
                "runtime_id", "version", "release_id", "os", "architecture", "backend", "abi",
                "minimum_app_version", "artifact_url", "archive", "entrypoint", "resources",
                "dependencies", "required_capabilities",
            })
            runtime_id = _string(item["runtime_id"], "runtime_id", max_length=128)
            if not _ID_RE.fullmatch(runtime_id):
                raise RuntimeManifestContractError("invalid_runtime_id")
            version_text = _semver(item["version"], "runtime_version")
            release_id = _string(item["release_id"], "release_id", max_length=128)
            if not _ID_RE.fullmatch(release_id):
                raise RuntimeManifestContractError("invalid_release_id")
            os_name = _string(item["os"], "os", max_length=32).lower()
            architecture = _string(item["architecture"], "architecture", max_length=32).lower()
            backend = _string(item["backend"], "backend", max_length=32).lower()
            abi = _string(item["abi"], "abi", max_length=64).lower()
            if os_name not in _TARGET_OS or architecture not in _TARGET_ARCH or backend not in _TARGET_BACKENDS:
                raise RuntimeManifestContractError("unsupported_target")
            if not _ID_RE.fullmatch(abi):
                raise RuntimeManifestContractError("invalid_abi")
            if backend == "metal" and os_name != "darwin":
                raise RuntimeManifestContractError("target_backend_mismatch")
            if backend == "cuda" and os_name not in {"linux", "windows"}:
                raise RuntimeManifestContractError("target_backend_mismatch")
            minimum_app_version = _semver(item["minimum_app_version"], "minimum_app_version")
            artifact_url = _https_url(item["artifact_url"], "artifact_url")
            try:
                parsed_url = urlparse(artifact_url)
            except ValueError as exc:
                raise RuntimeManifestContractError("invalid_artifact_url") from exc
            host = (parsed_url.hostname or "").lower().rstrip(".")
            if host not in hosts:
                raise RuntimeManifestContractError("artifact_host_not_allowed")

            archive_raw = _object(item["archive"], "archive", {
                "format", "size_bytes", "unpacked_size_bytes", "sha256", "max_entries", "allow_symlinks",
            }, {"format", "size_bytes", "unpacked_size_bytes", "sha256", "max_entries", "allow_symlinks"})
            archive_format = _string(archive_raw["format"], "archive_format", max_length=32)
            if archive_format not in _ARCHIVE_FORMATS:
                raise RuntimeManifestContractError("unsupported_archive_format")
            size_bytes = _integer(archive_raw["size_bytes"], "archive_size_bytes", minimum=1, maximum=max_artifact_bytes)
            unpacked_size = _integer(archive_raw["unpacked_size_bytes"], "unpacked_size_bytes", minimum=1, maximum=max_unpacked_bytes)
            digest = _string(archive_raw["sha256"], "archive_sha256", max_length=64)
            if not _SHA256_RE.fullmatch(digest):
                raise RuntimeManifestContractError("invalid_archive_sha256")
            max_entries = _integer(archive_raw["max_entries"], "archive_max_entries", minimum=1, maximum=MAX_ARCHIVE_ENTRIES)
            allow_symlinks = archive_raw["allow_symlinks"]
            if not isinstance(allow_symlinks, bool) or allow_symlinks:
                raise RuntimeManifestContractError("archive_symlinks_forbidden")

            entry_raw = _object(item["entrypoint"], "entrypoint", {"path", "kind"}, {"path", "kind"})
            entry_path = _safe_relative_path(entry_raw["path"], "entrypoint_path")
            entry_kind = _string(entry_raw["kind"], "entrypoint_kind", max_length=64)
            if entry_kind not in _ENTRYPOINT_KINDS:
                raise RuntimeManifestContractError("unsupported_entrypoint_kind")

            resources_raw = _object(item["resources"], "resources", {
                "minimum_ram_bytes", "download_bytes", "unpacked_bytes", "rollback_reserve_bytes",
            }, {"minimum_ram_bytes", "download_bytes", "unpacked_bytes", "rollback_reserve_bytes"})
            resources = RuntimeResourceRequirements(
                minimum_ram_bytes=_integer(resources_raw["minimum_ram_bytes"], "minimum_ram_bytes", minimum=1, maximum=MAX_RAM_REQUIREMENT_BYTES),
                download_bytes=_integer(resources_raw["download_bytes"], "download_bytes", minimum=1, maximum=max_artifact_bytes),
                unpacked_bytes=_integer(resources_raw["unpacked_bytes"], "resource_unpacked_bytes", minimum=1, maximum=max_unpacked_bytes),
                rollback_reserve_bytes=_integer(resources_raw["rollback_reserve_bytes"], "rollback_reserve_bytes", minimum=0, maximum=MAX_ROLLBACK_RESERVE_BYTES),
            )
            if resources.download_bytes != size_bytes or resources.unpacked_bytes != unpacked_size:
                raise RuntimeManifestContractError("resource_archive_size_mismatch")

            raw_dependencies = item["dependencies"]
            if not isinstance(raw_dependencies, list) or len(raw_dependencies) > MAX_DEPENDENCIES_PER_PACKAGE:
                raise RuntimeManifestContractError("invalid_dependencies")
            dependencies: list[RuntimeDependency] = []
            seen_dependencies: set[tuple[str, str]] = set()
            for raw_dep in raw_dependencies:
                dep = _object(raw_dep, "dependency", {"runtime_id", "version", "required"}, {"runtime_id", "version", "required"})
                dep_id = _string(dep["runtime_id"], "dependency_runtime_id", max_length=128)
                if not _ID_RE.fullmatch(dep_id):
                    raise RuntimeManifestContractError("invalid_dependency_runtime_id")
                dep_version = _semver(dep["version"], "dependency_version")
                required = dep["required"]
                if not isinstance(required, bool):
                    raise RuntimeManifestContractError("invalid_dependency_required")
                dep_key = (dep_id, dep_version)
                if dep_key in seen_dependencies or (dep_id == runtime_id and dep_version == version_text):
                    raise RuntimeManifestContractError("duplicate_or_self_dependency")
                seen_dependencies.add(dep_key)
                dependencies.append(RuntimeDependency(dep_id, dep_version, required))

            raw_capabilities = item["required_capabilities"]
            if not isinstance(raw_capabilities, list) or len(raw_capabilities) > MAX_CAPABILITIES:
                raise RuntimeManifestContractError("invalid_required_capabilities")
            capabilities: list[str] = []
            for capability in raw_capabilities:
                cap = _string(capability, "capability", max_length=128)
                if not _ID_RE.fullmatch(cap) or cap in capabilities:
                    raise RuntimeManifestContractError("invalid_or_duplicate_capability")
                capabilities.append(cap)

            license_id = item.get("license_id")
            if license_id is not None:
                license_id = _string(license_id, "license_id", max_length=128)
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+-]{0,127}", license_id):
                    raise RuntimeManifestContractError("invalid_license_id")
            source_url = item.get("source_url")
            if source_url is not None:
                source_url = _https_url(source_url, "source_url")
            source_revision = item.get("source_revision")
            if source_revision is not None:
                source_revision = _string(source_revision, "source_revision", max_length=64)
                if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", source_revision):
                    raise RuntimeManifestContractError("source_revision_not_immutable")
            provenance_url = item.get("provenance_url")
            if provenance_url is not None:
                provenance_url = _https_url(provenance_url, "provenance_url")

            probe_policy = None
            if "probe_policy" in item:
                policy_raw = _object(
                    item["probe_policy"],
                    "probe_policy",
                    {"health_arguments", "capability_arguments", "timeout_seconds", "environment"},
                    {"health_arguments", "capability_arguments", "timeout_seconds", "environment"},
                )

                def parse_probe_arguments(value: Any, field: str) -> tuple[str, ...]:
                    if not isinstance(value, list) or not 1 <= len(value) <= 64:
                        raise RuntimeManifestContractError(f"invalid_{field}")
                    parsed: list[str] = []
                    total_bytes = 0
                    for argument in value:
                        argument = _string(argument, field, max_length=4096)
                        if "\x00" in argument:
                            raise RuntimeManifestContractError(f"invalid_{field}")
                        try:
                            size = len(argument.encode("utf-8", errors="strict"))
                        except UnicodeEncodeError as exc:
                            raise RuntimeManifestContractError(f"invalid_{field}") from exc
                        if size > 4096:
                            raise RuntimeManifestContractError(f"invalid_{field}")
                        total_bytes += size
                        if total_bytes > 65536:
                            raise RuntimeManifestContractError(f"invalid_{field}")
                        parsed.append(argument)
                    return tuple(parsed)

                timeout_seconds = policy_raw["timeout_seconds"]
                if (
                    isinstance(timeout_seconds, bool)
                    or not isinstance(timeout_seconds, (int, float))
                    or not 0.1 <= timeout_seconds <= 30.0
                ):
                    raise RuntimeManifestContractError("invalid_probe_timeout")
                environment_raw = policy_raw["environment"]
                allowed_environment = {"HOME", "LANG", "LC_ALL", "PATH", "TMPDIR"}
                if (
                    not isinstance(environment_raw, dict)
                    or len(environment_raw) > len(allowed_environment)
                    or set(environment_raw) - allowed_environment
                ):
                    raise RuntimeManifestContractError("invalid_probe_environment")
                environment: list[tuple[str, str]] = []
                environment_bytes = 0
                for key, value in environment_raw.items():
                    if not isinstance(value, str) or "\x00" in value:
                        raise RuntimeManifestContractError("invalid_probe_environment")
                    try:
                        value_bytes = len(value.encode("utf-8", errors="strict"))
                    except UnicodeEncodeError as exc:
                        raise RuntimeManifestContractError("invalid_probe_environment") from exc
                    if value_bytes > 4096:
                        raise RuntimeManifestContractError("invalid_probe_environment")
                    environment_bytes += len(key) + value_bytes
                    if environment_bytes > 16384:
                        raise RuntimeManifestContractError("invalid_probe_environment")
                    environment.append((key, value))
                probe_policy = RuntimeProbePolicyContract(
                    health_arguments=parse_probe_arguments(
                        policy_raw["health_arguments"], "health_probe_arguments"
                    ),
                    capability_arguments=parse_probe_arguments(
                        policy_raw["capability_arguments"], "capability_probe_arguments"
                    ),
                    timeout_seconds=float(timeout_seconds),
                    environment=tuple(sorted(environment)),
                )

            model_compatibility = None
            if "model_compatibility" in item:
                compatibility_raw = _object(
                    item["model_compatibility"],
                    "model_compatibility",
                    {"formats", "architectures", "tasks", "capabilities"},
                    {"formats", "architectures", "tasks", "capabilities"},
                )

                def parse_model_values(value: Any, field: str, allowed: set[str] | None = None) -> tuple[str, ...]:
                    if not isinstance(value, list) or not value or len(value) > MAX_CAPABILITIES:
                        raise RuntimeManifestContractError(f"invalid_{field}")
                    parsed: list[str] = []
                    for raw_value in value:
                        parsed_value = _string(raw_value, field, max_length=128)
                        if (
                            (allowed is not None and parsed_value not in allowed)
                            or not _ID_RE.fullmatch(parsed_value)
                            or parsed_value in parsed
                        ):
                            raise RuntimeManifestContractError(f"invalid_{field}")
                        parsed.append(parsed_value)
                    return tuple(parsed)

                formats = parse_model_values(
                    compatibility_raw["formats"],
                    "model_compatibility_formats",
                )
                architectures_raw = compatibility_raw["architectures"]
                if not isinstance(architectures_raw, list) or not architectures_raw or len(architectures_raw) > MAX_CAPABILITIES:
                    raise RuntimeManifestContractError("invalid_model_compatibility_architectures")
                architectures: list[str] = []
                for architecture in architectures_raw:
                    architecture = _string(architecture, "model_compatibility_architecture", max_length=128)
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", architecture) or architecture in architectures:
                        raise RuntimeManifestContractError("invalid_model_compatibility_architectures")
                    architectures.append(architecture)
                tasks = parse_model_values(
                    compatibility_raw["tasks"],
                    "model_compatibility_tasks",
                )
                model_capabilities = parse_model_values(
                    compatibility_raw["capabilities"],
                    "model_compatibility_capabilities",
                )
                if any(
                    not re.fullmatch(r"[a-z][a-z0-9._-]{0,127}", value)
                    for value in model_capabilities
                ):
                    raise RuntimeManifestContractError("invalid_model_compatibility_capabilities")
                required_model_capabilities = {
                    *(f"model.format.{value}" for value in formats),
                    *(f"model.task.{value}" for value in tasks),
                }
                if not required_model_capabilities.issubset(set(model_capabilities)):
                    raise RuntimeManifestContractError("model_compatibility_capabilities_incomplete")
                model_compatibility = RuntimeModelCompatibility(
                    formats=formats,
                    architectures=tuple(architectures),
                    tasks=tasks,
                    capabilities=model_capabilities,
                )

            python_environment = None
            if "python_environment" in item:
                environment_fields = {
                    "implementation",
                    "version",
                    "wheelhouse_path",
                    "venv_path",
                    "max_installed_bytes",
                    "wheels",
                }
                environment_raw = _object(
                    item["python_environment"],
                    "python_environment",
                    environment_fields,
                    environment_fields,
                )
                implementation = _string(
                    environment_raw["implementation"], "python_implementation", max_length=32
                )
                if implementation != "cpython":
                    raise RuntimeManifestContractError("unsupported_python_implementation")
                python_version = _string(
                    environment_raw["version"], "python_version", max_length=8
                )
                if not re.fullmatch(r"3\.(?:[0-9]|[1-9][0-9])", python_version):
                    raise RuntimeManifestContractError("invalid_python_version")
                wheelhouse_path = _safe_relative_path(
                    environment_raw["wheelhouse_path"], "python_wheelhouse_path"
                )
                venv_path = _safe_relative_path(
                    environment_raw["venv_path"], "python_venv_path"
                )
                max_installed_bytes = _integer(
                    environment_raw["max_installed_bytes"],
                    "python_environment_max_installed_bytes",
                    minimum=1,
                    maximum=MAX_PYTHON_ENVIRONMENT_BYTES,
                )
                expected_python = (
                    f"{venv_path}/Scripts/python.exe"
                    if os_name == "windows"
                    else f"{venv_path}/bin/python"
                )
                if (
                    entry_kind != "platform_launcher"
                    or entry_path != expected_python
                    or wheelhouse_path == venv_path
                    or wheelhouse_path.startswith(f"{venv_path}/")
                    or venv_path.startswith(f"{wheelhouse_path}/")
                ):
                    raise RuntimeManifestContractError("python_environment_entrypoint_mismatch")
                raw_wheels = environment_raw["wheels"]
                if (
                    not isinstance(raw_wheels, list)
                    or not 1 <= len(raw_wheels) <= MAX_PYTHON_WHEELS
                ):
                    raise RuntimeManifestContractError("invalid_python_wheels")
                wheels: list[RuntimePythonWheelContract] = []
                seen_projects: set[str] = set()
                seen_filenames: set[str] = set()
                total_wheel_bytes = 0
                for raw_wheel in raw_wheels:
                    wheel = _object(
                        raw_wheel,
                        "python_wheel",
                        {"project", "version", "filename", "sha256", "size_bytes"},
                        {"project", "version", "filename", "sha256", "size_bytes"},
                    )
                    project_value = _string(
                        wheel["project"], "python_wheel_project", max_length=128
                    ).lower()
                    project = re.sub(r"[-_.]+", "-", project_value)
                    if (
                        not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", project)
                        or project == "pip"
                        or project in seen_projects
                    ):
                        raise RuntimeManifestContractError(
                            "invalid_or_duplicate_python_wheel_project"
                        )
                    seen_projects.add(project)
                    wheel_version = _string(
                        wheel["version"], "python_wheel_version", max_length=128
                    )
                    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.!+_-]{0,127}", wheel_version):
                        raise RuntimeManifestContractError("invalid_python_wheel_version")
                    filename = _string(
                        wheel["filename"], "python_wheel_filename", max_length=255
                    )
                    if (
                        not filename.endswith(".whl")
                        or "/" in filename
                        or "\\" in filename
                        or filename in {".whl", "..whl"}
                        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,250}\.whl", filename)
                    ):
                        raise RuntimeManifestContractError("invalid_python_wheel_filename")
                    if filename in seen_filenames:
                        raise RuntimeManifestContractError("duplicate_python_wheel_filename")
                    seen_filenames.add(filename)
                    wheel_digest = _string(
                        wheel["sha256"], "python_wheel_sha256", max_length=64
                    )
                    if not _SHA256_RE.fullmatch(wheel_digest):
                        raise RuntimeManifestContractError("invalid_python_wheel_sha256")
                    wheel_size = _integer(
                        wheel["size_bytes"],
                        "python_wheel_size_bytes",
                        minimum=1,
                        maximum=MAX_PYTHON_WHEEL_BYTES,
                    )
                    total_wheel_bytes += wheel_size
                    if total_wheel_bytes > MAX_PYTHON_WHEELHOUSE_BYTES:
                        raise RuntimeManifestContractError("python_wheelhouse_size_limit")
                    wheels.append(
                        RuntimePythonWheelContract(
                            project=project,
                            version=wheel_version,
                            filename=filename,
                            sha256=wheel_digest,
                            size_bytes=wheel_size,
                        )
                    )
                if total_wheel_bytes > unpacked_size:
                    raise RuntimeManifestContractError(
                        "python_wheelhouse_exceeds_archive_unpacked_size"
                    )
                if unpacked_size + max_installed_bytes > MAX_UNPACKED_BYTES:
                    raise RuntimeManifestContractError(
                        "python_environment_total_unpacked_size_limit"
                    )
                python_environment = RuntimePythonEnvironmentContract(
                    implementation=implementation,
                    version=python_version,
                    wheelhouse_path=wheelhouse_path,
                    venv_path=venv_path,
                    max_installed_bytes=max_installed_bytes,
                    wheels=tuple(sorted(wheels, key=lambda value: value.project)),
                )

            package = RuntimeContractPackage(
                runtime_id=runtime_id, version=version_text, release_id=release_id,
                os_name=os_name, architecture=architecture, backend=backend, abi=abi,
                minimum_app_version=minimum_app_version, artifact_url=artifact_url,
                archive=RuntimeArchiveContract(archive_format, size_bytes, unpacked_size, digest, max_entries, allow_symlinks),
                entrypoint=RuntimeEntrypoint(entry_path, entry_kind), resources=resources,
                dependencies=tuple(dependencies), required_capabilities=tuple(capabilities),
                license_id=license_id, source_url=source_url,
                source_revision=source_revision, provenance_url=provenance_url,
                probe_policy=probe_policy,
                model_compatibility=model_compatibility,
                python_environment=python_environment,
            )
            key = (runtime_id, version_text, package.target)
            if key in identity_to_package:
                raise RuntimeManifestContractError("duplicate_package_identity")
            identity_to_package[key] = package
            packages.append(package)

        # Resolve every dependency against an exact release and compatible target.
        graph: dict[tuple[str, str, tuple[str, str, str, str]], list[tuple[str, str, tuple[str, str, str, str]]]] = {}
        for package in packages:
            key = (package.runtime_id, package.version, package.target)
            graph[key] = []
            for dep in package.dependencies:
                dep_key = (dep.runtime_id, dep.version, package.target)
                if dep_key not in identity_to_package:
                    if dep.required:
                        raise RuntimeManifestContractError("required_dependency_missing_or_incompatible")
                    continue
                graph[key].append(dep_key)

        visiting: set[tuple[str, str, tuple[str, str, str, str]]] = set()
        visited: set[tuple[str, str, tuple[str, str, str, str]]] = set()
        def visit(node: tuple[str, str, tuple[str, str, str, str]]) -> None:
            if node in visiting:
                raise RuntimeManifestContractError("dependency_cycle")
            if node in visited:
                return
            visiting.add(node)
            for child in graph[node]:
                visit(child)
            visiting.remove(node)
            visited.add(node)
        for node in graph:
            visit(node)

        return cls(schema_version=2, packages=tuple(packages))

    def compatible_packages(
        self,
        *,
        os_name: str,
        architecture: str,
        backend: str,
        abi: str,
        app_version: str,
        capabilities: Iterable[str],
    ) -> tuple[RuntimeContractPackage, ...]:
        app = _semver(app_version, "app_version")
        supported = set(capabilities)
        result = []
        for package in self.packages:
            if package.target != (os_name, architecture, backend, abi):
                continue
            if _compare_semver(app, package.minimum_app_version) < 0:
                continue
            if not set(package.required_capabilities).issubset(supported):
                continue
            result.append(package)
        return tuple(result)
