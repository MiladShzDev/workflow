"""Bind one trusted ComfyUI Runtime candidate to an exact admitted node-package set.

This is a deterministic UMRP identity bridge only. It does not create consent,
acquire/install packages, publish package roots, activate a Runtime, or execute
ComfyUI/Custom Node code. Callers must re-resolve it before each consent decision.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass

from agent.inference.comfyui_catalog import (
    ComfyUICatalogError,
    ComfyUIInstalledNodePackageIdentity,
    ComfyUINodeAdmissionCatalog,
    ComfyUINodePackageSetPlan,
)
from agent.inference.runtime_catalog import RuntimeCatalogCandidate

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_RUNTIME_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}\Z")
_MAX_NODE_PACKAGES = 256


class ComfyUIUMRPBindingError(ValueError):
    """A ComfyUI Runtime candidate cannot be bound to the exact node package set."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _fingerprint(value: object) -> str:
    try:
        payload = json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ComfyUIUMRPBindingError(
            "COMFYUI_UMRP_BINDING_VALUE_INVALID"
        ) from exc
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True, slots=True)
class ComfyUIRuntimeNodeSetPlanBinding:
    """Pre-install binding of a trusted Runtime candidate to an approved node-set plan.

    Unlike ComfyUIRuntimeNodeSetBinding, this identity is suitable for consent review:
    it binds reviewed package source manifests before package files exist locally.
    """

    runtime_id: str
    runtime_version: str
    runtime_target: tuple[str, str, str, str]
    runtime_candidate_fingerprint: str
    runtime_manifest_sequence: int
    runtime_manifest_sha256: str
    node_package_set_plan: ComfyUINodePackageSetPlan
    binding_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.runtime_id, str)
            or _RUNTIME_ID.fullmatch(self.runtime_id) is None
            or not isinstance(self.runtime_version, str)
            or not self.runtime_version
            or len(self.runtime_version) > 128
            or not isinstance(self.runtime_target, tuple)
            or len(self.runtime_target) != 4
            or any(
                not isinstance(item, str) or not item
                for item in self.runtime_target
            )
            or not isinstance(self.runtime_candidate_fingerprint, str)
            or _SHA256.fullmatch(self.runtime_candidate_fingerprint) is None
            or type(self.runtime_manifest_sequence) is not int
            or self.runtime_manifest_sequence < 1
            or not isinstance(self.runtime_manifest_sha256, str)
            or _SHA256.fullmatch(self.runtime_manifest_sha256) is None
            or not isinstance(self.node_package_set_plan, ComfyUINodePackageSetPlan)
            or not isinstance(self.binding_fingerprint, str)
            or _SHA256.fullmatch(self.binding_fingerprint) is None
        ):
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_PLAN_BINDING_IDENTITY_INVALID"
            )
        if self._expected_fingerprint() != self.binding_fingerprint:
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_PLAN_BINDING_FINGERPRINT_MISMATCH"
            )

    def _expected_fingerprint(self) -> str:
        return _fingerprint({
            "schema": 1,
            "runtime": {
                "runtime_id": self.runtime_id,
                "version": self.runtime_version,
                "target": list(self.runtime_target),
                "candidate_fingerprint": self.runtime_candidate_fingerprint,
                "manifest_sequence": self.runtime_manifest_sequence,
                "manifest_sha256": self.runtime_manifest_sha256,
            },
            "node_package_set_plan_fingerprint": (
                self.node_package_set_plan.plan_fingerprint
            ),
        })

    @classmethod
    def resolve(
        cls,
        *,
        candidate: RuntimeCatalogCandidate,
        expected_runtime_id: str,
        node_package_set_plan: ComfyUINodePackageSetPlan,
    ) -> ComfyUIRuntimeNodeSetPlanBinding:
        """Bind the signed Runtime identity to the exact approved pre-install plan."""
        if (
            not isinstance(candidate, RuntimeCatalogCandidate)
            or not isinstance(expected_runtime_id, str)
            or _RUNTIME_ID.fullmatch(expected_runtime_id) is None
            or candidate.runtime_id != expected_runtime_id
            or not isinstance(node_package_set_plan, ComfyUINodePackageSetPlan)
        ):
            raise ComfyUIUMRPBindingError("COMFYUI_UMRP_PLAN_BINDING_INPUT_INVALID")
        package = candidate.package
        runtime_closure = {
            (item.runtime_id, item.version): item
            for item in candidate.dependency_closure
        }
        if (
            len(runtime_closure) != len(candidate.dependency_closure)
            or runtime_closure.get((candidate.runtime_id, candidate.version)) != package
            or any(
                (item.os_name, item.architecture, item.backend, item.abi)
                != candidate.target
                for item in candidate.dependency_closure
            )
            or not candidate.version_pinned
            or not candidate.review_metadata_complete
            or isinstance(candidate.manifest_sequence, bool)
            or not isinstance(candidate.manifest_sequence, int)
            or candidate.manifest_sequence < 1
            or not isinstance(candidate.manifest_sha256, str)
            or _SHA256.fullmatch(candidate.manifest_sha256) is None
            or not isinstance(candidate.candidate_fingerprint, str)
            or _SHA256.fullmatch(candidate.candidate_fingerprint) is None
            or package.runtime_id != candidate.runtime_id
            or package.version != candidate.version
            or (
                package.os_name, package.architecture, package.backend, package.abi
            ) != candidate.target
            or package.probe_policy is None
            or not candidate.dependency_closure
            or any(item.probe_policy is None for item in candidate.dependency_closure)
        ):
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_RUNTIME_CANDIDATE_NOT_INSTALLABLE"
            )
        values = {
            "schema": 1,
            "runtime": {
                "runtime_id": candidate.runtime_id,
                "version": candidate.version,
                "target": list(candidate.target),
                "candidate_fingerprint": candidate.candidate_fingerprint,
                "manifest_sequence": candidate.manifest_sequence,
                "manifest_sha256": candidate.manifest_sha256,
            },
            "node_package_set_plan_fingerprint": (
                node_package_set_plan.plan_fingerprint
            ),
        }
        return cls(
            runtime_id=candidate.runtime_id,
            runtime_version=candidate.version,
            runtime_target=candidate.target,
            runtime_candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_manifest_sequence=candidate.manifest_sequence,
            runtime_manifest_sha256=candidate.manifest_sha256,
            node_package_set_plan=node_package_set_plan,
            binding_fingerprint=_fingerprint(values),
        )

    def verify_installed_packages(
        self,
        installed_packages: Mapping[str, ComfyUIInstalledNodePackageIdentity],
    ) -> None:
        """Verify the eventual measured closure against this pre-consented plan."""
        try:
            self.node_package_set_plan.verify_installed(installed_packages)
        except ComfyUICatalogError as exc:
            raise ComfyUIUMRPBindingError(exc.code) from exc


@dataclass(frozen=True, slots=True)
class ComfyUIRuntimeNodeSetBinding:
    """Immutable join key for a signed Runtime candidate and reviewed node closure.

    Runtime identity remains the UMRP candidate identity. Node packages remain
    separate package identities; none are represented as Runtime Registry records.
    """

    runtime_id: str
    runtime_version: str
    runtime_target: tuple[str, str, str, str]
    runtime_candidate_fingerprint: str
    runtime_manifest_sequence: int
    runtime_manifest_sha256: str
    node_catalog_id: str
    node_catalog_version: str
    node_catalog_fingerprint: str
    node_packages: tuple[ComfyUIInstalledNodePackageIdentity, ...]
    node_package_set_fingerprint: str
    binding_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.runtime_id, str)
            or _RUNTIME_ID.fullmatch(self.runtime_id) is None
            or not isinstance(self.runtime_version, str)
            or not self.runtime_version
            or len(self.runtime_version) > 128
            or not isinstance(self.runtime_target, tuple)
            or len(self.runtime_target) != 4
            or any(
                not isinstance(item, str) or not item for item in self.runtime_target
            )
            or not isinstance(self.runtime_candidate_fingerprint, str)
            or _SHA256.fullmatch(self.runtime_candidate_fingerprint) is None
            or type(self.runtime_manifest_sequence) is not int
            or self.runtime_manifest_sequence < 1
            or not isinstance(self.runtime_manifest_sha256, str)
            or _SHA256.fullmatch(self.runtime_manifest_sha256) is None
            or not isinstance(self.node_catalog_id, str)
            or not self.node_catalog_id
            or not isinstance(self.node_catalog_version, str)
            or not self.node_catalog_version
            or not isinstance(self.node_catalog_fingerprint, str)
            or _SHA256.fullmatch(self.node_catalog_fingerprint) is None
            or not isinstance(self.node_packages, tuple)
            or not 1 <= len(self.node_packages) <= _MAX_NODE_PACKAGES
            or any(
                not isinstance(item, ComfyUIInstalledNodePackageIdentity)
                for item in self.node_packages
            )
            or tuple(sorted(self.node_packages, key=lambda item: item.package_id))
            != self.node_packages
            or len({item.package_id for item in self.node_packages})
            != len(self.node_packages)
            or not isinstance(self.node_package_set_fingerprint, str)
            or _SHA256.fullmatch(self.node_package_set_fingerprint) is None
            or not isinstance(self.binding_fingerprint, str)
            or _SHA256.fullmatch(self.binding_fingerprint) is None
        ):
            raise ComfyUIUMRPBindingError("COMFYUI_UMRP_BINDING_IDENTITY_INVALID")
        expected_set = _fingerprint([
            (item.package_id, item.version, item.package_fingerprint)
            for item in self.node_packages
        ])
        if expected_set != self.node_package_set_fingerprint:
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_NODE_PACKAGE_SET_FINGERPRINT_MISMATCH"
            )
        expected_binding = _fingerprint({
            "schema": 1,
            "runtime": {
                "runtime_id": self.runtime_id,
                "version": self.runtime_version,
                "target": list(self.runtime_target),
                "candidate_fingerprint": self.runtime_candidate_fingerprint,
                "manifest_sequence": self.runtime_manifest_sequence,
                "manifest_sha256": self.runtime_manifest_sha256,
            },
            "node_catalog": {
                "catalog_id": self.node_catalog_id,
                "version": self.node_catalog_version,
                "fingerprint": self.node_catalog_fingerprint,
            },
            "node_package_set_fingerprint": self.node_package_set_fingerprint,
        })
        if expected_binding != self.binding_fingerprint:
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_BINDING_FINGERPRINT_MISMATCH"
            )

    @classmethod
    def resolve(
        cls,
        *,
        candidate: RuntimeCatalogCandidate,
        expected_runtime_id: str,
        node_catalog: ComfyUINodeAdmissionCatalog,
        root_package_ids: tuple[str, ...],
        installed_packages: Mapping[str, ComfyUIInstalledNodePackageIdentity],
    ) -> ComfyUIRuntimeNodeSetBinding:
        """Resolve trusted Runtime and exact approved/measured node identities."""
        if (
            not isinstance(candidate, RuntimeCatalogCandidate)
            or not isinstance(expected_runtime_id, str)
            or _RUNTIME_ID.fullmatch(expected_runtime_id) is None
            or candidate.runtime_id != expected_runtime_id
            or not isinstance(node_catalog, ComfyUINodeAdmissionCatalog)
            or not isinstance(root_package_ids, tuple)
            or not 1 <= len(root_package_ids) <= _MAX_NODE_PACKAGES
            or any(not isinstance(item, str) or not item for item in root_package_ids)
            or len(set(root_package_ids)) != len(root_package_ids)
            or not isinstance(installed_packages, Mapping)
        ):
            raise ComfyUIUMRPBindingError("COMFYUI_UMRP_BINDING_INPUT_INVALID")
        package = candidate.package
        runtime_closure = {
            (item.runtime_id, item.version): item
            for item in candidate.dependency_closure
        }
        if (
            len(runtime_closure) != len(candidate.dependency_closure)
            or runtime_closure.get((candidate.runtime_id, candidate.version)) != package
            or any(
                (
                    item.os_name,
                    item.architecture,
                    item.backend,
                    item.abi,
                ) != candidate.target
                for item in candidate.dependency_closure
            )
            or not candidate.version_pinned
            or not candidate.review_metadata_complete
            or not isinstance(candidate.manifest_sequence, int)
            or isinstance(candidate.manifest_sequence, bool)
            or candidate.manifest_sequence < 1
            or not isinstance(candidate.manifest_sha256, str)
            or _SHA256.fullmatch(candidate.manifest_sha256) is None
            or not isinstance(candidate.candidate_fingerprint, str)
            or _SHA256.fullmatch(candidate.candidate_fingerprint) is None
            or package.runtime_id != candidate.runtime_id
            or package.version != candidate.version
            or (
                package.os_name,
                package.architecture,
                package.backend,
                package.abi,
            ) != candidate.target
            or package.probe_policy is None
            or not candidate.dependency_closure
            or any(item.probe_policy is None for item in candidate.dependency_closure)
        ):
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_RUNTIME_CANDIDATE_NOT_INSTALLABLE"
            )

        package_records = {item.package_id: item for item in node_catalog.packages}
        if len(package_records) != len(node_catalog.packages):
            raise ComfyUIUMRPBindingError("COMFYUI_UMRP_NODE_CATALOG_AMBIGUOUS")
        required: dict[str, object] = {}
        visiting: set[str] = set()

        def visit(package_id: str) -> None:
            if package_id in required:
                return
            if package_id in visiting:
                raise ComfyUIUMRPBindingError(
                    "COMFYUI_UMRP_NODE_DEPENDENCY_CYCLE"
                )
            record = package_records.get(package_id)
            if record is None or record.review_status != "approved":
                raise ComfyUIUMRPBindingError(
                    "COMFYUI_UMRP_NODE_PACKAGE_NOT_ADMITTED"
                )
            visiting.add(package_id)
            for dependency in record.dependencies:
                if dependency.package_id not in package_records:
                    raise ComfyUIUMRPBindingError(
                        "COMFYUI_UMRP_NODE_DEPENDENCY_DRIFT"
                    )
                visit(dependency.package_id)
            visiting.remove(package_id)
            required[package_id] = record
            if len(required) > _MAX_NODE_PACKAGES:
                raise ComfyUIUMRPBindingError(
                    "COMFYUI_UMRP_NODE_PACKAGE_LIMIT_EXCEEDED"
                )

        try:
            for package_id in sorted(root_package_ids):
                visit(package_id)
        except ComfyUICatalogError as exc:
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_NODE_CATALOG_INVALID"
            ) from exc

        for record in required.values():
            for dependency in record.dependencies:
                child = required.get(dependency.package_id)
                if (
                    child is None
                    or child.version != dependency.version
                    or child.fingerprint != dependency.package_fingerprint
                ):
                    raise ComfyUIUMRPBindingError(
                        "COMFYUI_UMRP_NODE_DEPENDENCY_DRIFT"
                    )

        expected = {
            package_id: ComfyUIInstalledNodePackageIdentity(
                package_id=record.package_id,
                version=record.version,
                package_fingerprint=record.fingerprint,
            )
            for package_id, record in required.items()
        }
        if set(installed_packages) != set(expected):
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_NODE_PACKAGE_SET_MISMATCH"
            )
        if any(
            not isinstance(
                installed_packages.get(package_id),
                ComfyUIInstalledNodePackageIdentity,
            )
            or installed_packages[package_id] != identity
            for package_id, identity in expected.items()
        ):
            raise ComfyUIUMRPBindingError(
                "COMFYUI_UMRP_NODE_PACKAGE_FINGERPRINT_MISMATCH"
            )

        identities = tuple(sorted(expected.values(), key=lambda item: item.package_id))
        set_fingerprint = _fingerprint([
            (item.package_id, item.version, item.package_fingerprint)
            for item in identities
        ])
        binding_values = {
            "schema": 1,
            "runtime": {
                "runtime_id": candidate.runtime_id,
                "version": candidate.version,
                "target": list(candidate.target),
                "candidate_fingerprint": candidate.candidate_fingerprint,
                "manifest_sequence": candidate.manifest_sequence,
                "manifest_sha256": candidate.manifest_sha256,
            },
            "node_catalog": {
                "catalog_id": node_catalog.catalog_id,
                "version": node_catalog.version,
                "fingerprint": node_catalog.fingerprint,
            },
            "node_package_set_fingerprint": set_fingerprint,
        }
        return cls(
            runtime_id=candidate.runtime_id,
            runtime_version=candidate.version,
            runtime_target=candidate.target,
            runtime_candidate_fingerprint=candidate.candidate_fingerprint,
            runtime_manifest_sequence=candidate.manifest_sequence,
            runtime_manifest_sha256=candidate.manifest_sha256,
            node_catalog_id=node_catalog.catalog_id,
            node_catalog_version=node_catalog.version,
            node_catalog_fingerprint=node_catalog.fingerprint,
            node_packages=identities,
            node_package_set_fingerprint=set_fingerprint,
            binding_fingerprint=_fingerprint(binding_values),
        )


def build_comfyui_node_set_consent_review(
    binding: ComfyUIRuntimeNodeSetPlanBinding,
    catalog: ComfyUINodeAdmissionCatalog,
):
    """Create the existing UMRP review shape for one exact Runtime/node-set binding.

    The consent identity's candidate_fingerprint is the composite binding
    fingerprint, not the Runtime candidate fingerprint alone. This makes the
    one-use decision cover both the signed Runtime and the complete node package
    closure without creating a second consent authority.
    """
    from agent.inference.runtime_consent_workflow import (
        RuntimeConsentIdentity,
        RuntimeConsentReview,
        RuntimeConsentWorkflowError,
    )

    if (
        not isinstance(binding, ComfyUIRuntimeNodeSetPlanBinding)
        or not isinstance(catalog, ComfyUINodeAdmissionCatalog)
    ):
        raise ComfyUIUMRPBindingError("COMFYUI_UMRP_CONSENT_REVIEW_INPUT_INVALID")
    try:
        current_plan = catalog.resolve_package_set(
            binding.node_package_set_plan.root_package_ids
        )
    except ComfyUICatalogError as exc:
        raise ComfyUIUMRPBindingError(exc.code) from exc
    if current_plan != binding.node_package_set_plan:
        raise ComfyUIUMRPBindingError("COMFYUI_UMRP_PACKAGE_PLAN_DRIFT")

    records = {item.package_id: item for item in catalog.packages}
    selected = tuple(records[item.package_id] for item in current_plan.packages)
    total_bytes = sum(file.size_bytes for package in selected for file in package.files)
    licenses = sorted({package.license_id for package in selected})
    sources = sorted({package.source_repository for package in selected})
    provenance = sorted({package.provenance_url for package in selected})
    identity = RuntimeConsentIdentity(
        manifest_sequence=binding.runtime_manifest_sequence,
        manifest_sha256=binding.runtime_manifest_sha256,
        candidate_fingerprint=binding.binding_fingerprint,
        runtime_id=binding.runtime_id,
        version=binding.runtime_version,
        target=binding.runtime_target,
    )
    details = tuple(
        (
            f"{package.package_id}@{package.version};"
            f"fingerprint={package.fingerprint};"
            f"source={package.source_repository}@{package.source_revision};"
            f"license={package.license_id};"
            f"provenance={package.provenance_url};"
            f"files={len(package.files)};bytes="
            f"{sum(item.size_bytes for item in package.files)}"
        )
        for package in selected
    )
    try:
        return RuntimeConsentReview(
            identity=identity,
            package_size_bytes=total_bytes,
            package_sha256=None,
            artifact_url=None,
            license_id=",".join(licenses),
            source_url=sources[0] if len(sources) == 1 else "",
            source_revision=binding.binding_fingerprint,
            provenance_url=provenance[0] if len(provenance) == 1 else "",
            dependency_ids=tuple(
                f"{item.package_id}@{item.version}#{item.package_fingerprint}"
                for item in current_plan.packages
            ),
            review_metadata_complete=True,
            is_update=False,
            installed_version=None,
            review_details=details,
        )
    except RuntimeConsentWorkflowError as exc:
        raise ComfyUIUMRPBindingError(
            "COMFYUI_UMRP_CONSENT_REVIEW_INVALID"
        ) from exc
