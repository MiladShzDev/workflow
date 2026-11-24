"""Dynamic Runtime source registry and host-specific planning primitives."""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Protocol
from urllib.parse import urlsplit

from agent.inference.runtime_extension_contract import (
    RuntimeExtensionDescriptor,
    RuntimeExtensionTarget,
    parse_runtime_extension_descriptor,
)


class RuntimeSourceRegistryError(ValueError):
    """Invalid connector registration or discovery request."""


class RuntimePlanError(ValueError):
    """A host-specific Runtime plan cannot be resolved safely."""


class RuntimeSourceConnector(Protocol):
    @property
    def source_kind(self) -> str: ...
    @property
    def allowed_origins(self) -> tuple[str, ...]: ...
    def discover(self, query: str, limit: int) -> Iterable[str | bytes]: ...


@dataclass(frozen=True, slots=True)
class DiscoveredRuntimeDescriptor:
    descriptor: RuntimeExtensionDescriptor
    trust_state: str = "unverified"
    compatibility_state: str = "not_assessed"


class RuntimeSourceConnectorRegistry:
    """Explicit registry of trusted-core connectors, independent of Runtime IDs."""

    def __init__(self, *, maximum_connectors: int = 32) -> None:
        if isinstance(maximum_connectors, bool) or not 1 <= maximum_connectors <= 128:
            raise ValueError("runtime_source_connector_limit_invalid")
        self._maximum = maximum_connectors
        self._connectors: dict[tuple[str, str], RuntimeSourceConnector] = {}

    @staticmethod
    def _origin(value: str) -> str:
        if not isinstance(value, str):
            raise RuntimeSourceRegistryError("runtime_source_origin_invalid")
        try:
            parsed = urlsplit(value)
            port = parsed.port
        except ValueError as exc:
            raise RuntimeSourceRegistryError("runtime_source_origin_invalid") from exc
        if (parsed.scheme != "https" or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or parsed.path not in ("", "/") or parsed.query or parsed.fragment
                or port not in (None, 443)):
            raise RuntimeSourceRegistryError("runtime_source_origin_invalid")
        return f"https://{parsed.hostname.lower()}"

    def register(self, connector: RuntimeSourceConnector) -> None:
        kind = getattr(connector, "source_kind", None)
        origins = getattr(connector, "allowed_origins", None)
        if (not isinstance(kind, str)
                or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", kind)
                or not isinstance(origins, tuple) or not 1 <= len(origins) <= 16):
            raise RuntimeSourceRegistryError("runtime_source_connector_invalid")
        normalized = tuple(sorted({self._origin(item) for item in origins}))
        if len(normalized) != len(origins):
            raise RuntimeSourceRegistryError("runtime_source_origins_duplicate")
        connector_id = getattr(connector, "connector_id", kind)
        if (
            not isinstance(connector_id, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", connector_id)
        ):
            raise RuntimeSourceRegistryError("runtime_source_connector_id_invalid")
        allowed_repositories = getattr(connector, "allowed_repositories", None)
        if allowed_repositories is not None and (
            not isinstance(allowed_repositories, tuple)
            or not 1 <= len(allowed_repositories) <= 64
            or any(
                not isinstance(repository, str)
                or not re.fullmatch(
                    r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}",
                    repository,
                )
                for repository in allowed_repositories
            )
            or len(set(allowed_repositories)) != len(allowed_repositories)
        ):
            raise RuntimeSourceRegistryError(
                "runtime_source_repositories_invalid"
            )
        key = (kind, connector_id)
        if key in self._connectors:
            raise RuntimeSourceRegistryError("runtime_source_connector_duplicate")
        if len(self._connectors) >= self._maximum:
            raise RuntimeSourceRegistryError("runtime_source_connector_capacity")
        self._connectors[key] = connector

    def allows_origin(self, source_kind: str, origin: str) -> bool:
        """Check whether an app-owned connector explicitly admits this HTTPS origin."""
        try:
            normalized = self._origin(origin)
        except RuntimeSourceRegistryError:
            return False
        return any(
            kind == source_kind
            and normalized in {self._origin(item) for item in connector.allowed_origins}
            for (kind, _connector_id), connector in self._connectors.items()
        )

    def allows_source(
        self, source_kind: str, origin: str, repository: str | None
    ) -> bool:
        """Check connector origin and, when pinned, exact upstream repository identity."""
        try:
            normalized = self._origin(origin)
        except RuntimeSourceRegistryError:
            return False
        for (kind, _connector_id), connector in self._connectors.items():
            if kind != source_kind or normalized not in {
                self._origin(item) for item in connector.allowed_origins
            }:
                continue
            allowed_repositories = getattr(connector, "allowed_repositories", None)
            if allowed_repositories is None:
                return True
            return (
                isinstance(repository, str)
                and repository in allowed_repositories
            )
        return False

    def discover(self, *, query: str = "", source_kinds: tuple[str, ...] | None = None,
                 limit_per_source: int = 20) -> tuple[DiscoveredRuntimeDescriptor, ...]:
        if (not isinstance(query, str) or len(query) > 128
                or any(ord(char) < 32 for char in query)
                or isinstance(limit_per_source, bool)
                or not isinstance(limit_per_source, int)
                or not 1 <= limit_per_source <= 50):
            raise RuntimeSourceRegistryError("runtime_source_query_invalid")
        available_kinds = {kind for kind, _connector_id in self._connectors}
        if source_kinds is None:
            selected = available_kinds
        else:
            if (
                not isinstance(source_kinds, tuple)
                or len(source_kinds) > self._maximum
                or any(
                    not isinstance(kind, str) or kind not in available_kinds
                    for kind in source_kinds
                )
                or len(set(source_kinds)) != len(source_kinds)
            ):
                raise RuntimeSourceRegistryError("runtime_source_selection_invalid")
            selected = set(source_kinds)

        discovered: list[DiscoveredRuntimeDescriptor] = []
        identities: set[tuple[str, str, str]] = set()
        counts: dict[str, int] = {}
        for (kind, _connector_id), connector in sorted(self._connectors.items()):
            if kind not in selected:
                continue
            remaining = limit_per_source - counts.get(kind, 0)
            if remaining <= 0:
                continue
            allowed = {self._origin(item) for item in connector.allowed_origins}
            count = 0
            for raw in connector.discover(query, remaining):
                count += 1
                if count > remaining:
                    raise RuntimeSourceRegistryError(
                        "runtime_source_result_limit_exceeded"
                    )
                descriptor = parse_runtime_extension_descriptor(raw)
                if descriptor.source_kind != kind:
                    raise RuntimeSourceRegistryError("runtime_source_kind_mismatch")
                if descriptor.source_origin not in allowed:
                    raise RuntimeSourceRegistryError(
                        "runtime_source_origin_not_allowed"
                    )
                identity = (
                    descriptor.runtime_id,
                    descriptor.version,
                    descriptor.source_origin,
                )
                if identity in identities:
                    continue
                identities.add(identity)
                discovered.append(DiscoveredRuntimeDescriptor(descriptor))
            counts[kind] = counts.get(kind, 0) + count
        return tuple(discovered)


@dataclass(frozen=True, slots=True)
class HostCapability:
    kind: str
    name: str
    value: str | int | float | bool


@dataclass(frozen=True, slots=True)
class HostCapabilityInventory:
    operating_system: str
    architecture: str
    abi: str | None
    accelerator: str | None
    capabilities: tuple[HostCapability, ...] = ()


@dataclass(frozen=True, slots=True)
class RequirementResult:
    requirement_id: str
    satisfied: bool
    required: bool
    reason_code: str


def build_host_capability_inventory(
    profile: object,
    *,
    abi: str | None,
    accelerator: str | None,
) -> HostCapabilityInventory:
    """Translate measured SystemProfile facts into the Extension resolver contract.

    The caller must supply ABI and accelerator/backend only from an explicit
    platform detector. This function never infers Metal/CUDA or ABI from OS name.
    Unknown measurements are omitted so required descriptor constraints fail closed.
    """
    operating_system = getattr(profile, "os_name", None)
    architecture = getattr(profile, "architecture", None)
    if not isinstance(operating_system, str) or not isinstance(architecture, str):
        raise RuntimePlanError("host_system_profile_invalid")
    os_aliases = {"macos": "darwin", "win32": "windows"}
    architecture_aliases = {"amd64": "x86_64", "aarch64": "arm64"}
    operating_system = os_aliases.get(operating_system.strip().lower(), operating_system.strip().lower())
    architecture = architecture_aliases.get(architecture.strip().lower(), architecture.strip().lower())
    if not re.fullmatch(r"[a-z][a-z0-9._-]{0,31}", operating_system):
        raise RuntimePlanError("host_operating_system_invalid")
    if architecture not in {"x86_64", "arm64"}:
        raise RuntimePlanError("host_architecture_unsupported")
    if abi is not None and (
        not isinstance(abi, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,63}", abi)
    ):
        raise RuntimePlanError("host_abi_invalid")
    if accelerator is not None and (
        not isinstance(accelerator, str)
        or not re.fullmatch(r"[a-z][a-z0-9._-]{0,31}", accelerator)
    ):
        raise RuntimePlanError("host_accelerator_invalid")

    capabilities: list[HostCapability] = []
    measurements = (
        ("memory", "total_bytes", getattr(profile, "total_ram_bytes", None)),
        ("memory", "available_bytes", getattr(profile, "available_ram_bytes", None)),
        ("storage", "available_bytes", getattr(profile, "available_storage_bytes", None)),
        ("gpu", "memory_bytes", getattr(profile, "accelerator_memory_bytes", None)),
        ("gpu", "available_memory_bytes", getattr(profile, "available_device_memory_bytes", None)),
    )
    for kind, name, value in measurements:
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            capabilities.append(HostCapability(kind, name, value))
            if kind in {"memory", "storage", "gpu"}:
                gib_name = {
                    ("memory", "total_bytes"): "ram_gib",
                    ("memory", "available_bytes"): "available_ram_gib",
                    ("storage", "available_bytes"): "available_storage_gib",
                    ("gpu", "memory_bytes"): "memory_gib",
                    ("gpu", "available_memory_bytes"): "available_memory_gib",
                }[(kind, name)]
                capabilities.append(HostCapability(
                    kind, gib_name, round(value / (1024 ** 3), 3)
                ))
    accelerator_name = getattr(profile, "accelerator", None)
    if isinstance(accelerator_name, str) and accelerator_name.strip():
        capabilities.append(HostCapability("gpu", "device_name", " ".join(accelerator_name.split())[:160]))
    return HostCapabilityInventory(
        operating_system=operating_system,
        architecture=architecture,
        abi=abi,
        accelerator=accelerator,
        capabilities=tuple(capabilities),
    )


@dataclass(frozen=True, slots=True)
class PlannedRuntime:
    descriptor: RuntimeExtensionDescriptor
    target: RuntimeExtensionTarget
    requirements: tuple[RequirementResult, ...]


@dataclass(frozen=True, slots=True)
class RuntimeInstallPlan:
    runtimes: tuple[PlannedRuntime, ...]
    root_runtime_id: str
    root_version: str
    installable: bool
    blocking_reasons: tuple[str, ...]
    warnings: tuple[str, ...]


_COMPARISON = re.compile(r"^(==|=|>=|<=|>|<|!=)?\s*(.+)$")


def _constraint_matches(actual: str | float | bool, constraint: str) -> bool:
    parts = [part.strip() for part in constraint.split(",")]
    if not parts or any(not part for part in parts):
        return False
    for part in parts:
        match = _COMPARISON.fullmatch(part)
        if match is None:
            return False
        operator, expected_text = match.group(1) or "==", match.group(2)
        if isinstance(actual, bool):
            if operator not in ("=", "==", "!=") or expected_text not in ("true", "false"):
                return False
            left, right = actual, expected_text == "true"
        elif isinstance(actual, (int, float)):
            try:
                left, right = Decimal(str(actual)), Decimal(expected_text)
                if not left.is_finite() or not right.is_finite():
                    return False
                matched = {
                    "==": left == right, "=": left == right, "!=": left != right,
                    ">=": left >= right, "<=": left <= right, ">": left > right, "<": left < right,
                }[operator]
            except (InvalidOperation, TypeError):
                return False
            if not matched:
                return False
            continue
        else:
            if operator not in ("=", "==", "!="):
                return False
            left, right = str(actual), expected_text
        matched = left != right if operator == "!=" else left == right
        if not matched:
            return False
    return True


def _target_matches(target: RuntimeExtensionTarget, host: HostCapabilityInventory) -> bool:
    return (target.operating_system == host.operating_system
            and target.architecture == host.architecture
            and (target.abi is None or target.abi == host.abi)
            and (target.accelerator is None or target.accelerator == host.accelerator))


def _evaluate_requirements(descriptor: RuntimeExtensionDescriptor,
                           host: HostCapabilityInventory) -> tuple[RequirementResult, ...]:
    values = {(item.kind, item.name): item.value for item in host.capabilities}
    results = []
    for requirement in descriptor.requirements:
        if requirement.kind == "operating_system":
            actual = host.operating_system
        elif requirement.kind == "architecture":
            actual = host.architecture
        elif requirement.kind == "abi":
            actual = host.abi
        elif requirement.kind == "gpu":
            actual = host.accelerator
        else:
            actual = values.get((requirement.kind, requirement.name))
        if actual is None:
            results.append(RequirementResult(requirement.requirement_id, False,
                                             requirement.required, "HOST_CAPABILITY_MISSING"))
        elif not _constraint_matches(actual, requirement.constraint):
            results.append(RequirementResult(requirement.requirement_id, False,
                                             requirement.required, "HOST_CAPABILITY_CONSTRAINT_UNSATISFIED"))
        else:
            results.append(RequirementResult(requirement.requirement_id, True,
                                             requirement.required, "HOST_CAPABILITY_SATISFIED"))
    return tuple(results)


def compile_runtime_install_plan(descriptors: Iterable[RuntimeExtensionDescriptor], *,
                                 runtime_id: str, version: str,
                                 host: HostCapabilityInventory) -> RuntimeInstallPlan:
    """Resolve exact dependencies and host requirements into a deterministic plan."""
    if not isinstance(host, HostCapabilityInventory):
        raise RuntimePlanError("host_capability_inventory_required")
    if not isinstance(runtime_id, str) or not runtime_id or not isinstance(version, str) or not version:
        raise RuntimePlanError("runtime_plan_identity_invalid")
    by_identity = {}
    for descriptor in descriptors:
        if not isinstance(descriptor, RuntimeExtensionDescriptor):
            raise RuntimePlanError("runtime_descriptor_required")
        identity = (descriptor.runtime_id, descriptor.version)
        if identity in by_identity:
            raise RuntimePlanError("runtime_descriptor_identity_ambiguous")
        by_identity[identity] = descriptor
    root = by_identity.get((runtime_id, version))
    if root is None:
        raise RuntimePlanError("runtime_descriptor_not_found")

    ordered, visiting, visited = [], set(), set()
    blocking, warnings = [], []

    def visit(descriptor: RuntimeExtensionDescriptor) -> None:
        identity = (descriptor.runtime_id, descriptor.version)
        if identity in visiting:
            raise RuntimePlanError("runtime_dependency_cycle")
        if identity in visited:
            return
        targets = [target for target in descriptor.targets if _target_matches(target, host)]
        if len(targets) != 1:
            raise RuntimePlanError("runtime_target_not_supported" if not targets
                                   else "runtime_target_ambiguous")
        visiting.add(identity)
        for dependency in sorted(descriptor.dependencies,
                                 key=lambda item: (item.runtime_id, item.version)):
            child = by_identity.get((dependency.runtime_id, dependency.version))
            if child is None:
                if dependency.required:
                    raise RuntimePlanError("runtime_dependency_missing")
                warnings.append(f"OPTIONAL_RUNTIME_DEPENDENCY_MISSING:{dependency.runtime_id}")
                continue
            visit(child)
        visiting.remove(identity)
        visited.add(identity)
        results = _evaluate_requirements(descriptor, host)
        for result in results:
            if not result.satisfied:
                reason = f"{result.reason_code}:{descriptor.runtime_id}:{result.requirement_id}"
                (blocking if result.required else warnings).append(reason)
        ordered.append(PlannedRuntime(descriptor, targets[0], results))

    visit(root)
    return RuntimeInstallPlan(tuple(ordered), runtime_id, version, not blocking,
                              tuple(sorted(set(blocking))), tuple(sorted(set(warnings))))
