"""Deterministic dependency-closure planning for trusted Runtime Manifest v2 contracts.

This module is deliberately pure: it does not download, stage, install, or activate
packages. Callers must pass a contract returned by TrustedRuntimeManifestV2Loader.
"""
from __future__ import annotations

from agent.inference.runtime_manifest_contract import (
    RuntimeContractPackage,
    RuntimeDependency,
    RuntimeManifestContract,
)


class RuntimeDependencyResolutionError(ValueError):
    """A required dependency closure cannot be resolved unambiguously."""


def resolve_required_dependency_closure(
    contract: RuntimeManifestContract,
    *,
    runtime_id: str,
    target: tuple[str, str, str, str],
    version: str | None = None,
) -> tuple[RuntimeContractPackage, ...]:
    """Return the exact requested package closure in dependency-first order.

    Required edges are resolved by exact runtime ID, version, and target. Optional
    dependencies are intentionally excluded. Missing nodes, duplicate identities,
    target mismatches, and cycles fail closed rather than yielding a partial plan.
    The returned tuple ends with the requested root package.
    """
    if not isinstance(contract, RuntimeManifestContract):
        raise RuntimeDependencyResolutionError("runtime_manifest_contract_required")
    if not isinstance(runtime_id, str) or not runtime_id.strip():
        raise RuntimeDependencyResolutionError("invalid_runtime_id")
    if (
        not isinstance(target, tuple)
        or len(target) != 4
        or any(not isinstance(part, str) or not part for part in target)
    ):
        raise RuntimeDependencyResolutionError("invalid_runtime_target")

    by_identity: dict[tuple[str, str, tuple[str, str, str, str]], RuntimeContractPackage] = {}
    by_runtime_target: dict[tuple[str, tuple[str, str, str, str]], list[RuntimeContractPackage]] = {}
    for package in contract.packages:
        identity = (package.runtime_id, package.version, package.target)
        if identity in by_identity:
            raise RuntimeDependencyResolutionError("duplicate_runtime_package_identity")
        by_identity[identity] = package
        by_runtime_target.setdefault((package.runtime_id, package.target), []).append(package)

    roots = by_runtime_target.get((runtime_id, target), [])
    if version is not None:
        roots = [package for package in roots if package.version == version]
    if len(roots) != 1:
        raise RuntimeDependencyResolutionError(
            "runtime_candidate_not_found" if not roots else "runtime_candidate_ambiguous"
        )

    ordered: list[RuntimeContractPackage] = []
    visiting: set[tuple[str, str, tuple[str, str, str, str]]] = set()
    visited: set[tuple[str, str, tuple[str, str, str, str]]] = set()

    def visit(package: RuntimeContractPackage) -> None:
        identity = (package.runtime_id, package.version, package.target)
        if identity in visiting:
            raise RuntimeDependencyResolutionError("runtime_dependency_cycle")
        if identity in visited:
            return
        visiting.add(identity)
        for dependency in package.dependencies:
            if not isinstance(dependency, RuntimeDependency):
                raise RuntimeDependencyResolutionError("invalid_runtime_dependency")
            if dependency.required is not True:
                continue
            dep_identity = (dependency.runtime_id, dependency.version, package.target)
            resolved = by_identity.get(dep_identity)
            if resolved is None:
                same_id = by_runtime_target.get((dependency.runtime_id, package.target), [])
                if same_id:
                    raise RuntimeDependencyResolutionError("runtime_dependency_version_mismatch")
                raise RuntimeDependencyResolutionError("runtime_dependency_missing")
            visit(resolved)
        visiting.remove(identity)
        visited.add(identity)
        ordered.append(package)

    visit(roots[0])
    return tuple(ordered)
