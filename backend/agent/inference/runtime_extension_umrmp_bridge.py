"""Bind signed Runtime Extension plans to the existing trusted UMRMP v2 catalog.

A Descriptor is never converted into a self-signed or synthesized Manifest. This
bridge requires a separately trust-verified Manifest v2 candidate and proves
that its signed package closure matches the publisher-signed descriptor plan.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from agent.inference.runtime_catalog import (
    RuntimeCatalogCandidate,
    TrustedRuntimeCatalogResolver,
)
from agent.inference.runtime_extension_contract import RuntimeExtensionDescriptor
from agent.inference.runtime_extension_descriptor_trust import (
    VerifiedRuntimeExtensionDescriptor,
)
from agent.inference.runtime_extension_resolution import RuntimeInstallPlan
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2


class RuntimeExtensionUMRMPBridgeError(ValueError):
    """A signed Extension plan cannot be bound to a trusted UMRMP candidate."""


_ARCHIVE_MEDIA_TYPES = {
    "application/zip": "zip",
    "application/gzip": "tar.gz",
    "application/x-gzip": "tar.gz",
}
_SUPPORTED_INSTALL_OPERATIONS = (
    "download_artifact",
    "verify_sha256",
    "extract_archive",
    "register_runtime",
)


def _required_descriptor_closure(
    plan: RuntimeInstallPlan,
) -> dict[tuple[str, str], RuntimeExtensionDescriptor]:
    by_identity = {
        (item.descriptor.runtime_id, item.descriptor.version): item.descriptor
        for item in plan.runtimes
    }
    if len(by_identity) != len(plan.runtimes):
        raise RuntimeExtensionUMRMPBridgeError("extension_plan_identity_ambiguous")
    root_identity = (plan.root_runtime_id, plan.root_version)
    if root_identity not in by_identity:
        raise RuntimeExtensionUMRMPBridgeError("extension_plan_root_missing")

    required: set[tuple[str, str]] = set()

    def visit(identity: tuple[str, str]) -> None:
        if identity in required:
            return
        descriptor = by_identity.get(identity)
        if descriptor is None:
            raise RuntimeExtensionUMRMPBridgeError("extension_plan_dependency_missing")
        required.add(identity)
        for dependency in descriptor.dependencies:
            if dependency.required:
                visit((dependency.runtime_id, dependency.version))

    visit(root_identity)
    return {identity: by_identity[identity] for identity in required}


def validate_runtime_extension_candidate_binding(
    *,
    verified_descriptor: VerifiedRuntimeExtensionDescriptor,
    plan: RuntimeInstallPlan,
    candidate: RuntimeCatalogCandidate,
) -> RuntimeCatalogCandidate:
    """Prove every install-relevant descriptor claim matches the signed package closure."""
    if not isinstance(verified_descriptor, VerifiedRuntimeExtensionDescriptor):
        raise RuntimeExtensionUMRMPBridgeError("verified_extension_descriptor_required")
    if not isinstance(plan, RuntimeInstallPlan) or not plan.installable:
        raise RuntimeExtensionUMRMPBridgeError("installable_extension_plan_required")
    if not isinstance(candidate, RuntimeCatalogCandidate):
        raise RuntimeExtensionUMRMPBridgeError("trusted_runtime_candidate_required")
    root = verified_descriptor.descriptor
    if (plan.root_runtime_id, plan.root_version) != (root.runtime_id, root.version):
        raise RuntimeExtensionUMRMPBridgeError("extension_plan_root_identity_mismatch")
    if (
        not isinstance(verified_descriptor.payload_sha256, str)
        or len(verified_descriptor.payload_sha256) != 64
        or any(char not in "0123456789abcdef" for char in verified_descriptor.payload_sha256)
        or not verified_descriptor.signing_key_id
    ):
        raise RuntimeExtensionUMRMPBridgeError("verified_extension_identity_invalid")
    root_planned = next(
        (
            item for item in plan.runtimes
            if item.descriptor.runtime_id == root.runtime_id
            and item.descriptor.version == root.version
        ),
        None,
    )
    if root_planned is None or root_planned.descriptor != root or (
        candidate.runtime_id != root.runtime_id
        or candidate.version != root.version
        or candidate.target[0] != root_planned.target.operating_system
        or candidate.target[1] != root_planned.target.architecture
        or (
            root_planned.target.abi is not None
            and candidate.target[3] != root_planned.target.abi
        )
        or (
            root_planned.target.accelerator is not None
            and candidate.target[2] != root_planned.target.accelerator
        )
    ):
        raise RuntimeExtensionUMRMPBridgeError("signed_candidate_root_identity_mismatch")

    descriptors = _required_descriptor_closure(plan)
    packages = {
        (package.runtime_id, package.version): package
        for package in candidate.dependency_closure
    }
    if len(packages) != len(candidate.dependency_closure):
        raise RuntimeExtensionUMRMPBridgeError("signed_candidate_closure_ambiguous")
    if packages.get((candidate.runtime_id, candidate.version)) != candidate.package:
        raise RuntimeExtensionUMRMPBridgeError("signed_candidate_root_package_mismatch")
    if set(packages) != set(descriptors):
        raise RuntimeExtensionUMRMPBridgeError("signed_candidate_dependency_closure_mismatch")

    for identity, descriptor in descriptors.items():
        package = packages[identity]
        planned = next(
            item for item in plan.runtimes
            if (item.descriptor.runtime_id, item.descriptor.version) == identity
        )
        target = planned.target
        if (
            package.target[0] != target.operating_system
            or package.target[1] != target.architecture
            or (target.abi is not None and package.target[3] != target.abi)
            or (target.accelerator is not None and package.target[2] != target.accelerator)
            or package.target != candidate.target
        ):
            raise RuntimeExtensionUMRMPBridgeError("signed_candidate_target_mismatch")
        if (
            descriptor.installer_adapter_id != "archive-installer.v1"
            or descriptor.install_operations != _SUPPORTED_INSTALL_OPERATIONS
        ):
            raise RuntimeExtensionUMRMPBridgeError("extension_installer_contract_unsupported")

        if descriptor.source_repository is not None:
            try:
                source_url = urlsplit(package.source_url or "")
                source_origin = (
                    f"{source_url.scheme}://{source_url.hostname.lower()}"
                    if source_url.hostname else ""
                )
            except ValueError as exc:
                raise RuntimeExtensionUMRMPBridgeError(
                    "signed_candidate_source_binding_mismatch"
                ) from exc
            if (
                source_origin != descriptor.source_origin
                or source_url.path.rstrip("/") != f"/{descriptor.source_repository}"
                or source_url.username is not None
                or source_url.password is not None
                or source_url.query
                or source_url.fragment
            ):
                raise RuntimeExtensionUMRMPBridgeError(
                    "signed_candidate_source_binding_mismatch"
                )

        declared_dependencies = {
            (item.runtime_id, item.version, item.required)
            for item in descriptor.dependencies
        }
        signed_dependencies = {
            (item.runtime_id, item.version, item.required)
            for item in package.dependencies
        }
        if declared_dependencies != signed_dependencies:
            raise RuntimeExtensionUMRMPBridgeError("signed_candidate_dependencies_mismatch")

        matching_artifacts = []
        for artifact in descriptor.artifacts:
            if (
                artifact.target_id == planned.target.target_id
                and artifact.source_ref == package.artifact_url
                and artifact.size_bytes == package.archive.size_bytes
                and artifact.sha256 == package.archive.sha256
                and _ARCHIVE_MEDIA_TYPES.get(artifact.media_type) == package.archive.format
            ):
                matching_artifacts.append(artifact)
        if len(matching_artifacts) != 1:
            raise RuntimeExtensionUMRMPBridgeError("signed_candidate_artifact_binding_mismatch")

    if not candidate.review_metadata_complete or any(
        package.probe_policy is None for package in candidate.dependency_closure
    ):
        raise RuntimeExtensionUMRMPBridgeError("signed_candidate_install_policy_incomplete")
    return candidate


class RuntimeExtensionUMRMPBridge:
    """Resolve a publisher-verified plan only against a trust-verified signed catalog."""

    def resolve_candidate(
        self,
        *,
        verified_descriptor: VerifiedRuntimeExtensionDescriptor,
        plan: RuntimeInstallPlan,
        trusted_manifest: TrustedRuntimeManifestV2,
        target: tuple[str, str, str, str],
        app_version: str,
        capabilities: tuple[str, ...],
    ) -> RuntimeCatalogCandidate:
        if not isinstance(
            verified_descriptor, VerifiedRuntimeExtensionDescriptor
        ):
            raise RuntimeExtensionUMRMPBridgeError(
                "verified_extension_descriptor_required"
            )
        if not isinstance(trusted_manifest, TrustedRuntimeManifestV2):
            raise RuntimeExtensionUMRMPBridgeError("trusted_v2_manifest_required")
        resolution = TrustedRuntimeCatalogResolver().resolve(
            trusted_manifest,
            target=target,
            app_version=app_version,
            capabilities=capabilities,
        )
        matches = [
            candidate for candidate in resolution.candidates
            if candidate.runtime_id == verified_descriptor.descriptor.runtime_id
            and candidate.version == verified_descriptor.descriptor.version
        ]
        if len(matches) != 1:
            raise RuntimeExtensionUMRMPBridgeError("signed_manifest_candidate_unavailable")
        return validate_runtime_extension_candidate_binding(
            verified_descriptor=verified_descriptor,
            plan=plan,
            candidate=matches[0],
        )
