"""Live host inventory, Extension descriptor discovery and requirement resolution."""

from __future__ import annotations

from dataclasses import asdict
from typing import Callable

from agent.inference.runtime_extension_resolution import (
    RuntimePlanError,
    RuntimeSourceConnectorRegistry,
    build_host_capability_inventory,
    compile_runtime_install_plan,
)
from agent.inference.runtime_packages import PlatformCapabilityDetector
from agent.inference.system_profiler import SystemProfiler


class RuntimeExtensionDiscoveryError(RuntimeError):
    """Host discovery or descriptor resolution could not complete safely."""


class RuntimeExtensionDiscoveryService:
    """Compose measured host facts with trusted-core source connectors and resolver.

    Connector results remain untrusted until a separate descriptor-signature
    admission step succeeds. A compatible plan is therefore never installable
    through this discovery surface.
    """

    def __init__(
        self,
        connectors: RuntimeSourceConnectorRegistry,
        *,
        profiler_factory: Callable[[], SystemProfiler] = SystemProfiler,
        metal_probe: Callable[[], bool | None] = SystemProfiler._metal_support,
    ) -> None:
        if not isinstance(connectors, RuntimeSourceConnectorRegistry):
            raise TypeError("runtime_source_connector_registry_required")
        self._connectors = connectors
        self._profiler_factory = profiler_factory
        self._metal_probe = metal_probe

    @staticmethod
    def _storage_probe_path():
        try:
            from agent.inference.managed_storage import ManagedInferenceStorage

            return ManagedInferenceStorage.from_environment().app_state_root.parent
        except (OSError, RuntimeError, TypeError, ValueError):
            return None

    def discover(
        self,
        *,
        query: str = "",
        source_kinds: tuple[str, ...] | None = None,
        limit_per_source: int = 20,
    ) -> dict[str, object]:
        try:
            profile = self._profiler_factory().profile_system(
                storage_path=self._storage_probe_path()
            )
            try:
                target = PlatformCapabilityDetector.detect_profile(
                    profile, metal_supported=self._metal_probe()
                )
                abi, accelerator = target.abi, target.backend
            except ValueError:
                # Keep measured OS/CPU facts, but do not invent an ABI/backend
                # for a platform that the managed package target contract lacks.
                abi, accelerator = None, None
            host = build_host_capability_inventory(
                profile, abi=abi, accelerator=accelerator
            )
            discovered = self._connectors.discover(
                query=query,
                source_kinds=source_kinds,
                limit_per_source=limit_per_source,
            )
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            raise RuntimeExtensionDiscoveryError(
                "runtime_extension_discovery_unavailable"
            ) from exc

        descriptors = [item.descriptor for item in discovered]
        candidates: list[dict[str, object]] = []
        for item in discovered:
            descriptor = item.descriptor
            try:
                plan = compile_runtime_install_plan(
                    descriptors,
                    runtime_id=descriptor.runtime_id,
                    version=descriptor.version,
                    host=host,
                )
                plan_payload = {
                    "compatible": plan.installable,
                    "blocking_reasons": list(plan.blocking_reasons),
                    "warnings": list(plan.warnings),
                    "dependency_order": [
                        {
                            "runtime_id": entry.descriptor.runtime_id,
                            "version": entry.descriptor.version,
                            "target_id": entry.target.target_id,
                        }
                        for entry in plan.runtimes
                    ],
                    "requirements": [
                        asdict(requirement)
                        for entry in plan.runtimes
                        for requirement in entry.requirements
                    ],
                }
            except RuntimePlanError as exc:
                plan_payload = {
                    "compatible": False,
                    "blocking_reasons": [str(exc)],
                    "warnings": [],
                    "dependency_order": [],
                    "requirements": [],
                }
            candidates.append(
                {
                    "descriptor_id": descriptor.descriptor_id,
                    "runtime_id": descriptor.runtime_id,
                    "runtime_name": descriptor.runtime_name,
                    "version": descriptor.version,
                    "publisher_id": descriptor.publisher_id,
                    "publisher_name": descriptor.publisher_name,
                    "source_kind": descriptor.source_kind,
                    "source_origin": descriptor.source_origin,
                    "trust_state": item.trust_state,
                    "compatibility_state": (
                        "compatible" if plan_payload["compatible"] else "incompatible"
                    ),
                    "plan": plan_payload,
                    "installable": False,
                    "installability_reason_code": (
                        "DESCRIPTOR_SIGNATURE_AND_UMRMP_CANDIDATE_REQUIRED"
                    ),
                }
            )

        return {
            "schema_version": 1,
            "host": {
                "operating_system": host.operating_system,
                "architecture": host.architecture,
                "abi": host.abi,
                "accelerator": host.accelerator,
                "capabilities": [asdict(item) for item in host.capabilities],
            },
            "candidates": candidates,
            "source_count": len(source_kinds) if source_kinds is not None else None,
            "discovery_is_read_only": True,
            "installation_authorized": False,
        }
