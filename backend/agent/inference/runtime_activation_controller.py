"""Release-composed activation controller and exact installed-closure resolver.

Trust verification/catalog retrieval and platform probes remain injected release
boundaries. This module only maps a trusted, exact catalog candidate to immutable
installed registry records and delegates the activation transaction.
"""
from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable, Mapping
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass
from pathlib import Path

from agent.inference.runtime_activation import (
    CapabilityProbe,
    HealthCheck,
    RuntimeActivationError,
    RuntimeActivationManager,
)
from agent.inference.runtime_catalog import RuntimeCatalogCandidate
from agent.inference.runtime_file_lock import managed_runtime_file_lock
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord


@dataclass(frozen=True, slots=True)
class ResolvedRuntimeActivation:
    """A trusted catalog candidate mapped to its exact installed records."""

    records: tuple[RuntimeRecord, ...]
    required_capabilities: Mapping[str, tuple[str, ...]]


class InstalledRuntimeClosureResolver:
    """Resolve dependency-first installed records against a trusted candidate."""

    def __init__(
        self,
        *,
        registry: ManagedRuntimeRegistry,
        target: PlatformTarget,
        candidate_lookup: Callable[[str, str], RuntimeCatalogCandidate | None],
    ) -> None:
        if not isinstance(registry, ManagedRuntimeRegistry):
            raise TypeError("managed_runtime_registry_required")
        if not isinstance(target, PlatformTarget):
            raise TypeError("runtime_target_required")
        if not callable(candidate_lookup):
            raise TypeError("trusted_candidate_lookup_required")
        self._registry = registry
        self._target = target
        self._candidate_lookup = candidate_lookup

    @property
    def registry(self) -> ManagedRuntimeRegistry:
        return self._registry

    @staticmethod
    def _is_sha256(value: object) -> bool:
        return (
            isinstance(value, str)
            and len(value) == 64
            and all(character in "0123456789abcdef" for character in value)
        )

    def resolve(self, runtime_id: str, version: str) -> ResolvedRuntimeActivation:
        if (
            not isinstance(runtime_id, str)
            or not runtime_id
            or not isinstance(version, str)
            or not version
        ):
            raise RuntimeActivationError("runtime_activation_identity_invalid")
        try:
            candidate = self._candidate_lookup(runtime_id, version)
        except Exception as exc:
            raise RuntimeActivationError("runtime_trusted_candidate_unavailable") from exc
        if (
            not isinstance(candidate, RuntimeCatalogCandidate)
            or candidate.runtime_id != runtime_id
            or candidate.version != version
            or candidate.target != (
                self._target.os_name,
                self._target.architecture,
                self._target.backend,
                self._target.abi,
            )
            or not isinstance(candidate.dependency_closure, tuple)
            or not 1 <= len(candidate.dependency_closure) <= 256
            or candidate.dependency_closure[-1] != candidate.package
            or isinstance(candidate.manifest_sequence, bool)
            or not isinstance(candidate.manifest_sequence, int)
            or candidate.manifest_sequence < 1
            or not self._is_sha256(candidate.manifest_sha256)
            or not self._is_sha256(candidate.candidate_fingerprint)
        ):
            raise RuntimeActivationError("runtime_trusted_candidate_mismatch")

        installed = self._registry.list()
        records: list[RuntimeRecord] = []
        required_capabilities: dict[str, tuple[str, ...]] = {}
        seen_runtime_ids: set[str] = set()
        for package in candidate.dependency_closure:
            package_target = getattr(package, "target", None)
            if package_target != candidate.target:
                raise RuntimeActivationError("runtime_dependency_target_mismatch")
            package_id = getattr(package, "runtime_id", None)
            package_version = getattr(package, "version", None)
            archive = getattr(package, "archive", None)
            entrypoint = getattr(package, "entrypoint", None)
            digest = getattr(archive, "sha256", None)
            entrypoint_path = getattr(entrypoint, "path", None)
            capabilities = getattr(package, "required_capabilities", None)
            if (
                not isinstance(package_id, str)
                or not package_id
                or package_id in seen_runtime_ids
                or not isinstance(package_version, str)
                or not package_version
                or not self._is_sha256(digest)
                or not isinstance(entrypoint_path, str)
                or not entrypoint_path
                or not isinstance(capabilities, tuple)
                or any(not isinstance(item, str) or not item for item in capabilities)
                or len(set(capabilities)) != len(capabilities)
            ):
                raise RuntimeActivationError("runtime_trusted_package_metadata_invalid")
            seen_runtime_ids.add(package_id)
            matches = [
                record
                for record in installed
                if record.runtime_id == package_id
                and record.version == package_version
                and record.target == self._target
                and record.package_sha256 == digest
                and record.manifest_sequence == candidate.manifest_sequence
                and record.manifest_sha256 == candidate.manifest_sha256
                and record.candidate_fingerprint == candidate.candidate_fingerprint
                and record.entrypoint == entrypoint_path
            ]
            if len(matches) != 1:
                raise RuntimeActivationError("runtime_installed_dependency_closure_mismatch")
            records.append(matches[0])
            required_capabilities[package_id] = capabilities

        if (
            records[-1].runtime_id != runtime_id
            or records[-1].version != version
            or len({record.package_directory for record in records}) != len(records)
        ):
            raise RuntimeActivationError("runtime_activation_root_mismatch")
        return ResolvedRuntimeActivation(
            records=tuple(records),
            required_capabilities=required_capabilities,
        )


class RuntimeActivationController:
    """Compose exact installed-closure resolution with transactional activation."""

    def __init__(
        self,
        *,
        manager: RuntimeActivationManager,
        target: PlatformTarget,
        primary_runtime_id: str,
        closure_resolver: InstalledRuntimeClosureResolver,
        health_check: HealthCheck,
        capability_probe: CapabilityProbe,
    ) -> None:
        if not isinstance(manager, RuntimeActivationManager):
            raise TypeError("runtime_activation_manager_required")
        if not isinstance(target, PlatformTarget):
            raise TypeError("runtime_target_required")
        if not isinstance(closure_resolver, InstalledRuntimeClosureResolver):
            raise TypeError("installed_runtime_closure_resolver_required")
        if closure_resolver.registry is not manager.registry:
            raise ValueError("runtime_activation_registry_mismatch")
        if not isinstance(primary_runtime_id, str) or not primary_runtime_id.strip():
            raise ValueError("primary_runtime_id_required")
        if not callable(health_check) or not callable(capability_probe):
            raise TypeError("release_owned_runtime_probes_required")
        self._manager = manager
        self._registry = manager.registry
        self._target = target
        self._primary_runtime_id = primary_runtime_id
        self._closure_resolver = closure_resolver
        self._health_check = health_check
        self._capability_probe = capability_probe
        self._recovery_status = "not_run"
        self._lock = threading.RLock()
        self._execution_condition = threading.Condition(threading.Lock())
        self._active_execution_leases = 0
        self._lifecycle_mutating = False
        self._lifecycle_waiters = 0

    @contextmanager
    def _lifecycle_mutation(self):
        """Exclude activation/rollback/recovery while managed inference holds a lease."""
        with self._execution_condition:
            self._lifecycle_waiters += 1
            try:
                while self._lifecycle_mutating or self._active_execution_leases:
                    self._execution_condition.wait()
                self._lifecycle_mutating = True
            finally:
                self._lifecycle_waiters -= 1
        try:
            yield
        finally:
            with self._execution_condition:
                self._lifecycle_mutating = False
                self._execution_condition.notify_all()

    def _begin_execution_lease(self):
        with self._execution_condition:
            while self._lifecycle_mutating or self._lifecycle_waiters:
                self._execution_condition.wait()
            active = self.active_runtime()
            if active is None:
                raise RuntimeActivationError("runtime_execution_lease_requires_active_runtime")
            self._active_execution_leases += 1
            return active

    def _end_execution_lease(self) -> None:
        with self._execution_condition:
            if self._active_execution_leases <= 0:
                raise RuntimeActivationError("runtime_execution_lease_underflow")
            self._active_execution_leases -= 1
            if self._active_execution_leases == 0:
                self._execution_condition.notify_all()

    @asynccontextmanager
    async def execution_lease(self):
        """Hold the exact active Runtime stable for the complete async inference lifecycle."""
        acquisition = asyncio.create_task(asyncio.to_thread(self._begin_execution_lease))
        try:
            active = await asyncio.shield(acquisition)
        except asyncio.CancelledError:
            def release_if_acquired(task: asyncio.Task[RuntimeRecord | None]) -> None:
                if not task.cancelled() and task.exception() is None:
                    self._end_execution_lease()

            acquisition.add_done_callback(release_if_acquired)
            raise
        try:
            yield active
        finally:
            self._end_execution_lease()

    def status(self) -> dict[str, object]:
        # Read the pointer-derived registry state and recovery marker as one
        # lifecycle snapshot; do not expose an intermediate activation commit.
        with self._lock, self._manager._LOCK, managed_runtime_file_lock(self._manager.app_state_root):
            records = [
                item
                for item in self._registry.list()
                if item.runtime_id == self._primary_runtime_id and item.target == self._target
            ]
            records.sort(key=lambda item: item.version)
            active = self._registry.active(self._primary_runtime_id, self._target)
            return {
                "active_runtime": (
                    {"runtime_id": active.runtime_id, "version": active.version}
                    if active is not None
                    else None
                ),
                "installed_runtimes": [
                    {"runtime_id": item.runtime_id, "version": item.version}
                    for item in records
                ],
                "rollback_available": self._rollback_available(),
                "recovery_status": self._recovery_status,
            }

    def activate(self, *, runtime_id: str, version: str) -> dict[str, str]:
        with self._lifecycle_mutation(), self._lock:
            if runtime_id != self._primary_runtime_id:
                raise RuntimeActivationError("runtime_activation_id_not_supported")
            resolved = self._closure_resolver.resolve(runtime_id, version)
            self._manager.activate(
                records=resolved.records,
                required_capabilities=resolved.required_capabilities,
                health_check=self._health_check,
                capability_probe=self._capability_probe,
            )
            return {"status": "active", "runtime_id": runtime_id, "version": version}

    def active_runtime(self) -> tuple[RuntimeRecord, Path] | None:
        """Resolve the active executable from the exact trusted installed closure."""
        with self._lock, self._manager._LOCK, managed_runtime_file_lock(self._manager.app_state_root):
            active = self._registry.active(self._primary_runtime_id, self._target)
            if active is None:
                return None
            resolved = self._closure_resolver.resolve(
                active.runtime_id,
                active.version,
            )
            root = resolved.records[-1]
            if root.identity != active.identity or not active.active:
                raise RuntimeActivationError("runtime_active_record_mismatch")
            return root, self._manager._entrypoint_path(root)

    def rollback(self) -> dict[str, object]:
        with self._lifecycle_mutation(), self._lock:
            self._manager.rollback(
                health_check=self._health_check,
                capability_probe=self._capability_probe,
            )
            active = self._registry.active(self._primary_runtime_id, self._target)
            return {
                "status": "rolled_back" if active is not None else "deactivated",
                "active_runtime": (
                    {"runtime_id": active.runtime_id, "version": active.version}
                    if active is not None
                    else None
                ),
            }

    def recover(self) -> str:
        with self._lifecycle_mutation(), self._lock:
            self._recovery_status = self._manager.recover(
                health_check=self._health_check,
                capability_probe=self._capability_probe,
            )
            return self._recovery_status

    def _rollback_available(self) -> bool:
        path: Path = self._manager.backup_path
        if path.is_symlink() or not path.is_file():
            return False
        try:
            backup = self._manager._read_json(path, missing_ok=False)
            if (
                not isinstance(backup, dict)
                or set(backup) != {"schema_version", "previous"}
                or type(backup["schema_version"]) is not int
                or backup["schema_version"] != 1
                or backup["previous"] is None
            ):
                return False
            self._manager._records_for_pointer(backup["previous"])
            return True
        except (OSError, RuntimeActivationError, ValueError, TypeError):
            return False
