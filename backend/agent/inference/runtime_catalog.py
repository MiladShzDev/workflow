"""Deterministic package resolution over a verified Runtime Manifest v2.

This module is a read-only catalog boundary. It accepts only a trust-verified
manifest, resolves exact target-compatible package versions and their required
dependency closures, and fingerprints every security-relevant field. It never
fetches, downloads, installs, activates, or executes runtime packages.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from agent.inference.runtime_manifest_contract import (
    RuntimeContractPackage,
)
from agent.inference.runtime_manifest_v2_dependencies import (
    RuntimeDependencyResolutionError,
    resolve_required_dependency_closure,
)
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2


class RuntimeCatalogResolutionError(ValueError):
    """A trusted runtime catalog cannot be resolved under the supplied policy."""


@dataclass(frozen=True, slots=True)
class RuntimeCatalogCandidate:
    """One exact, version-pinned root package and its required package closure."""

    runtime_id: str
    version: str
    target: tuple[str, str, str, str]
    manifest_sequence: int
    manifest_sha256: str
    candidate_fingerprint: str
    package: RuntimeContractPackage
    dependency_closure: tuple[RuntimeContractPackage, ...]
    review_metadata_complete: bool
    version_pinned: bool = True


@dataclass(frozen=True, slots=True)
class RuntimeCatalogRejection:
    """A compatible root package rejected because its dependency closure is invalid."""

    runtime_id: str
    version: str
    reason_code: str


@dataclass(frozen=True, slots=True)
class RuntimeCatalogResolution:
    """Immutable result containing candidates and per-package closure rejections."""

    candidates: tuple[RuntimeCatalogCandidate, ...]
    rejections: tuple[RuntimeCatalogRejection, ...]
    manifest_sequence: int
    manifest_sha256: str


def _package_identity(package: RuntimeContractPackage) -> dict[str, object]:
    return {
        "runtime_id": package.runtime_id,
        "version": package.version,
        "release_id": package.release_id,
        "target": list(package.target),
        "minimum_app_version": package.minimum_app_version,
        "artifact_url": package.artifact_url,
        "archive": {
            "format": package.archive.format,
            "size_bytes": package.archive.size_bytes,
            "unpacked_size_bytes": package.archive.unpacked_size_bytes,
            "sha256": package.archive.sha256,
            "max_entries": package.archive.max_entries,
            "allow_symlinks": package.archive.allow_symlinks,
        },
        "entrypoint": {
            "path": package.entrypoint.path,
            "kind": package.entrypoint.kind,
        },
        "resources": {
            "minimum_ram_bytes": package.resources.minimum_ram_bytes,
            "download_bytes": package.resources.download_bytes,
            "unpacked_bytes": package.resources.unpacked_bytes,
            "rollback_reserve_bytes": package.resources.rollback_reserve_bytes,
        },
        "dependencies": [
            {
                "runtime_id": dependency.runtime_id,
                "version": dependency.version,
                "required": dependency.required,
            }
            for dependency in package.dependencies
        ],
        "required_capabilities": list(package.required_capabilities),
        **(
            {
                "probe_policy": {
                    "health_arguments": list(package.probe_policy.health_arguments),
                    "capability_arguments": list(package.probe_policy.capability_arguments),
                    "timeout_seconds": package.probe_policy.timeout_seconds,
                    "environment": dict(package.probe_policy.environment),
                }
            }
            if package.probe_policy is not None
            else {}
        ),
        "license_id": package.license_id,
        "source_url": package.source_url,
        "source_revision": package.source_revision,
        "provenance_url": package.provenance_url,
        "review_metadata_complete": package.review_metadata_complete,
        **(
            {
                "python_environment": {
                    "implementation": package.python_environment.implementation,
                    "version": package.python_environment.version,
                    "wheelhouse_path": package.python_environment.wheelhouse_path,
                    "venv_path": package.python_environment.venv_path,
                    "max_installed_bytes": package.python_environment.max_installed_bytes,
                    "wheels": [
                        {
                            "project": wheel.project,
                            "version": wheel.version,
                            "filename": wheel.filename,
                            "sha256": wheel.sha256,
                            "size_bytes": wheel.size_bytes,
                        }
                        for wheel in package.python_environment.wheels
                    ],
                }
            }
            if package.python_environment is not None
            else {}
        ),
        **(
            {
                "model_compatibility": {
                    "formats": list(package.model_compatibility.formats),
                    "architectures": list(package.model_compatibility.architectures),
                    "tasks": list(package.model_compatibility.tasks),
                    "capabilities": list(package.model_compatibility.capabilities),
                }
            }
            if package.model_compatibility is not None
            else {}
        ),
    }


def _candidate_fingerprint(
    manifest: TrustedRuntimeManifestV2,
    closure: tuple[RuntimeContractPackage, ...],
) -> str:
    identity = {
        "identity_schema": 1,
        "manifest_sequence": manifest.verified.manifest_sequence,
        "manifest_sha256": manifest.verified.payload_sha256,
        "packages": [_package_identity(package) for package in closure],
    }
    canonical = json.dumps(
        identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class TrustedRuntimeCatalogResolver:
    """Resolve signed catalog packages without side effects or implicit upgrades."""

    def resolve(
        self,
        manifest: TrustedRuntimeManifestV2,
        *,
        target: tuple[str, str, str, str],
        app_version: str,
        capabilities: tuple[str, ...],
    ) -> RuntimeCatalogResolution:
        if not isinstance(manifest, TrustedRuntimeManifestV2):
            raise RuntimeCatalogResolutionError("trusted_v2_manifest_required")
        if (
            not isinstance(target, tuple)
            or len(target) != 4
            or any(not isinstance(part, str) or not part for part in target)
        ):
            raise RuntimeCatalogResolutionError("invalid_runtime_target")
        if not isinstance(app_version, str) or not app_version:
            raise RuntimeCatalogResolutionError("invalid_app_version")
        if (
            not isinstance(capabilities, tuple)
            or any(not isinstance(item, str) or not item for item in capabilities)
            or len(set(capabilities)) != len(capabilities)
        ):
            raise RuntimeCatalogResolutionError("invalid_runtime_capabilities")

        try:
            packages = manifest.contract.compatible_packages(
                os_name=target[0],
                architecture=target[1],
                backend=target[2],
                abi=target[3],
                app_version=app_version,
                capabilities=capabilities,
            )
        except (TypeError, ValueError) as exc:
            raise RuntimeCatalogResolutionError("runtime_catalog_policy_invalid") from exc

        compatible_identities = {
            (item.runtime_id, item.version, item.target) for item in packages
        }
        candidates: list[RuntimeCatalogCandidate] = []
        rejections: list[RuntimeCatalogRejection] = []
        for package in packages:
            if package.python_environment is not None and package.os_name == "windows":
                rejections.append(
                    RuntimeCatalogRejection(
                        runtime_id=package.runtime_id,
                        version=package.version,
                        reason_code="runtime_python_environment_host_unsupported",
                    )
                )
                continue
            try:
                closure = resolve_required_dependency_closure(
                    manifest.contract,
                    runtime_id=package.runtime_id,
                    version=package.version,
                    target=target,
                )
                if any(
                    (item.runtime_id, item.version, item.target)
                    not in compatible_identities
                    for item in closure
                ):
                    raise RuntimeCatalogResolutionError(
                        "runtime_dependency_not_compatible"
                    )
            except (RuntimeDependencyResolutionError, RuntimeCatalogResolutionError) as exc:
                rejections.append(
                    RuntimeCatalogRejection(
                        runtime_id=package.runtime_id,
                        version=package.version,
                        reason_code=str(exc),
                    )
                )
                continue

            candidates.append(
                RuntimeCatalogCandidate(
                    runtime_id=package.runtime_id,
                    version=package.version,
                    target=target,
                    manifest_sequence=manifest.verified.manifest_sequence,
                    manifest_sha256=manifest.verified.payload_sha256,
                    candidate_fingerprint=_candidate_fingerprint(manifest, closure),
                    package=package,
                    dependency_closure=closure,
                    review_metadata_complete=all(
                        item.review_metadata_complete for item in closure
                    ),
                )
            )

        return RuntimeCatalogResolution(
            candidates=tuple(candidates),
            rejections=tuple(rejections),
            manifest_sequence=manifest.verified.manifest_sequence,
            manifest_sha256=manifest.verified.payload_sha256,
        )
