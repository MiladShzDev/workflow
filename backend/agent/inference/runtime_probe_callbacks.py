"""Exact-record-bound health and capability callbacks for managed runtimes.

The release bootstrap supplies per-artifact probe policies. This module does not
invent runtime CLI arguments or capability semantics.
"""
from __future__ import annotations

import json
import math
import re
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from agent.inference.runtime_manifest_contract import RuntimeProbePolicyContract
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_probe_runner import (
    RuntimeProbeExecutionError,
    RuntimeProbeRunner,
)
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord


class RuntimeProbePolicyError(RuntimeError):
    """A release-owned runtime probe policy is missing or invalid."""


_CAPABILITY_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$")
_ALLOWED_PROBE_ENVIRONMENT = frozenset({"HOME", "LANG", "LC_ALL", "PATH", "TMPDIR"})
MAX_CAPABILITIES = 64


def runtime_probe_record_identity(
    record: RuntimeRecord,
) -> tuple[str, str, PlatformTarget, str, int, str, str]:
    """Return the complete immutable artifact identity used to bind a policy."""
    return (
        record.runtime_id,
        record.version,
        record.target,
        record.package_sha256,
        record.manifest_sequence,
        record.manifest_sha256,
        record.candidate_fingerprint,
    )


@dataclass(frozen=True, slots=True)
class RuntimeProbePolicy:
    """Explicit release-owned command policy for one exact installed artifact."""

    record_identity: tuple[str, str, PlatformTarget, str, int, str, str]
    health_arguments: tuple[str, ...]
    capability_arguments: tuple[str, ...]
    timeout_seconds: float
    environment: Mapping[str, str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.record_identity, tuple)
            or len(self.record_identity) != 7
            or not isinstance(self.health_arguments, tuple)
            or not isinstance(self.capability_arguments, tuple)
            or not self.health_arguments
            or not self.capability_arguments
            or not isinstance(self.timeout_seconds, (int, float))
            or isinstance(self.timeout_seconds, bool)
            or not isinstance(self.environment, Mapping)
        ):
            raise RuntimeProbePolicyError("runtime_probe_policy_invalid")
        try:
            timeout_seconds = float(self.timeout_seconds)
        except (OverflowError, ValueError) as exc:
            raise RuntimeProbePolicyError("runtime_probe_policy_invalid") from exc
        if (
            not math.isfinite(timeout_seconds)
            or not RuntimeProbeRunner.MIN_TIMEOUT_SECONDS
            <= timeout_seconds
            <= RuntimeProbeRunner.MAX_TIMEOUT_SECONDS
        ):
            raise RuntimeProbePolicyError("runtime_probe_policy_invalid")
        for arguments in (self.health_arguments, self.capability_arguments):
            if (
                len(arguments) > RuntimeProbeRunner.MAX_ARGUMENTS
                or any(
                    not isinstance(item, str) or not item or "\x00" in item
                    for item in arguments
                )
            ):
                raise RuntimeProbePolicyError("runtime_probe_policy_arguments_invalid")
            try:
                argument_sizes = tuple(
                    len(item.encode("utf-8", errors="strict")) for item in arguments
                )
            except UnicodeEncodeError as exc:
                raise RuntimeProbePolicyError(
                    "runtime_probe_policy_arguments_invalid"
                ) from exc
            if (
                any(
                    size > RuntimeProbeRunner.MAX_ARGUMENT_BYTES
                    for size in argument_sizes
                )
                or sum(argument_sizes) > RuntimeProbeRunner.MAX_TOTAL_ARGUMENT_BYTES
            ):
                raise RuntimeProbePolicyError("runtime_probe_policy_arguments_invalid")
        try:
            environment = dict(self.environment)
        except (TypeError, ValueError) as exc:
            raise RuntimeProbePolicyError("runtime_probe_policy_environment_invalid") from exc
        if (
            len(environment) > len(_ALLOWED_PROBE_ENVIRONMENT)
            or set(environment) - _ALLOWED_PROBE_ENVIRONMENT
        ):
            raise RuntimeProbePolicyError("runtime_probe_policy_environment_invalid")
        environment_bytes = 0
        for key, value in environment.items():
            if not isinstance(value, str) or "\x00" in value:
                raise RuntimeProbePolicyError("runtime_probe_policy_environment_invalid")
            try:
                value_bytes = len(value.encode("utf-8", errors="strict"))
            except UnicodeEncodeError as exc:
                raise RuntimeProbePolicyError(
                    "runtime_probe_policy_environment_invalid"
                ) from exc
            if value_bytes > RuntimeProbeRunner.MAX_ENVIRONMENT_VALUE_BYTES:
                raise RuntimeProbePolicyError("runtime_probe_policy_environment_invalid")
            environment_bytes += len(key) + value_bytes
            if environment_bytes > RuntimeProbeRunner.MAX_TOTAL_ENVIRONMENT_BYTES:
                raise RuntimeProbePolicyError("runtime_probe_policy_environment_invalid")
        object.__setattr__(self, "environment", MappingProxyType(environment))


class TrustedRuntimeProbePolicyResolver:
    """Resolve each policy through the provider's freshness-checked trust path.

    The provider owns the bounded cache of verified manifests and enforces its
    expiry/replay rules. Caching resolved policies here would outlive that
    freshness boundary and could reuse a policy after its manifest expires.
    """

    def __init__(
        self,
        *,
        policy_lookup: Callable[[RuntimeRecord], RuntimeProbePolicyContract | None],
    ) -> None:
        if not callable(policy_lookup):
            raise TypeError("trusted_runtime_probe_policy_lookup_required")
        self._policy_lookup = policy_lookup
        self._lock = threading.RLock()

    def __call__(self, record: RuntimeRecord) -> RuntimeProbePolicy | None:
        identity = runtime_probe_record_identity(record)
        with self._lock:
            try:
                signed_policy = self._policy_lookup(record)
            except Exception as exc:
                raise RuntimeProbePolicyError("runtime_probe_policy_unavailable") from exc
            if signed_policy is None:
                return None
            if not isinstance(signed_policy, RuntimeProbePolicyContract):
                raise RuntimeProbePolicyError("runtime_probe_signed_policy_invalid")
            return RuntimeProbePolicy(
                record_identity=identity,
                health_arguments=signed_policy.health_arguments,
                capability_arguments=signed_policy.capability_arguments,
                timeout_seconds=signed_policy.timeout_seconds,
                environment=dict(signed_policy.environment),
            )


class RuntimeProbeCallbacks:
    """Resolve a probe executable to one installed record and its exact policy."""

    def __init__(
        self,
        *,
        registry: ManagedRuntimeRegistry,
        runtime_root: str | Path,
        policy_lookup: Callable[[RuntimeRecord], RuntimeProbePolicy | None],
        runner: RuntimeProbeRunner | None = None,
    ) -> None:
        if not isinstance(registry, ManagedRuntimeRegistry):
            raise TypeError("managed_runtime_registry_required")
        if not callable(policy_lookup):
            raise TypeError("release_owned_probe_policy_lookup_required")
        root = Path(runtime_root)
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise RuntimeProbePolicyError("runtime_probe_root_invalid")
        self._registry = registry
        self._runtime_root = root.resolve(strict=True)
        self._policy_lookup = policy_lookup
        self._runner = runner or RuntimeProbeRunner()

    @property
    def registry(self) -> ManagedRuntimeRegistry:
        """Expose the exact registry whose records authorize these probes."""
        return self._registry

    def health_check(self, executable: Path) -> bool:
        _record, package_root, entrypoint, policy = self._resolve(executable)
        result = self._runner.run(
            executable=entrypoint,
            arguments=policy.health_arguments,
            package_root=package_root,
            timeout_seconds=policy.timeout_seconds,
            environment=policy.environment,
        )
        return result.return_code == 0

    def capability_probe(self, executable: Path) -> frozenset[str]:
        _record, package_root, entrypoint, policy = self._resolve(executable)
        result = self._runner.run(
            executable=entrypoint,
            arguments=policy.capability_arguments,
            package_root=package_root,
            timeout_seconds=policy.timeout_seconds,
            environment=policy.environment,
        )
        if result.return_code != 0:
            raise RuntimeProbeExecutionError("runtime_capability_probe_exit_nonzero")
        try:
            document = json.loads(
                result.stdout.decode("utf-8", errors="strict"),
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError()),
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise RuntimeProbeExecutionError("runtime_capability_probe_output_invalid") from exc
        if (
            not isinstance(document, list)
            or len(document) > MAX_CAPABILITIES
            or any(
                not isinstance(item, str) or not _CAPABILITY_ID.fullmatch(item)
                for item in document
            )
            or len(set(document)) != len(document)
        ):
            raise RuntimeProbeExecutionError("runtime_capability_probe_output_invalid")
        return frozenset(document)

    def _resolve(
        self,
        executable: str | Path,
    ) -> tuple[RuntimeRecord, Path, Path, RuntimeProbePolicy]:
        raw = Path(executable)
        if not raw.is_absolute() or raw.is_symlink():
            raise RuntimeProbePolicyError("runtime_probe_executable_untrusted")
        try:
            resolved = raw.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise RuntimeProbePolicyError("runtime_probe_executable_untrusted") from exc

        matches: list[tuple[RuntimeRecord, Path]] = []
        for record in self._registry.list():
            package_root = self._runtime_root / record.package_directory
            candidate = package_root / record.entrypoint
            component = self._runtime_root
            path_parts = (
                *Path(record.package_directory).parts,
                *Path(record.entrypoint).parts,
            )
            if any(
                (component := component / part).is_symlink()
                for part in path_parts
            ):
                continue
            try:
                if candidate.resolve(strict=True) == resolved:
                    matches.append((record, package_root))
            except (OSError, RuntimeError, ValueError):
                continue
        if len(matches) != 1:
            raise RuntimeProbePolicyError("runtime_probe_executable_record_ambiguous")
        record, package_root = matches[0]
        if not package_root.is_dir() or not resolved.is_relative_to(package_root.resolve(strict=True)):
            raise RuntimeProbePolicyError("runtime_probe_executable_outside_package")
        try:
            policy = self._policy_lookup(record)
        except Exception as exc:
            raise RuntimeProbePolicyError("runtime_probe_policy_unavailable") from exc
        if (
            not isinstance(policy, RuntimeProbePolicy)
            or policy.record_identity != runtime_probe_record_identity(record)
        ):
            raise RuntimeProbePolicyError("runtime_probe_policy_identity_mismatch")
        return record, package_root, resolved, policy
