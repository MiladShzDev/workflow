"""Application-owned ComfyUI node-admission and workflow-template catalogs.

This module stores reviewed, immutable declarations. It does not discover trust,
install packages, attest a running process, submit workflows, or authorize execution.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any
from urllib.parse import urlsplit

from agent.inference.comfyui_api_client import ComfyUINodeInventory
from agent.inference.comfyui_artifact_resolver import ComfyUIManagedReference
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIAdmittedNode,
    ComfyUIOutputLink,
    ComfyUIWorkflowNode,
    ComfyUIWorkflowSpec,
)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
_NODE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")
_SAFE_CAPABILITIES = frozenset({
    "models.read",
    "inputs.read",
    "outputs.write",
})
_MAX_PACKAGE_FILES = 20_000
_MAX_PACKAGE_FILE_BYTES = 512 * 1024**2
_MAX_PACKAGE_TOTAL_BYTES = 4 * 1024**3
_MAX_CATALOG_RECORD_BYTES = 16 * 1024**2
_MAX_TEMPLATE_NODES = 256
_MAX_TEMPLATE_PARAMETERS = 256


class ComfyUICatalogError(ValueError):
    """Stable fail-closed error for invalid catalog records or lookups."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _token(value: object) -> bool:
    return isinstance(value, str) and _TOKEN.fullmatch(value) is not None


def _digest(value: object) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _safe_relative_path(value: object) -> bool:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 512
        or value != value.strip()
        or "\x00" in value
        or "\\" in value
        or value.startswith("/")
        or re.match(r"^[A-Za-z]:", value) is not None
    ):
        return False
    parts = value.split("/")
    return all(part not in {"", ".", ".."} for part in parts)


def _https_url(value: object) -> bool:
    if not isinstance(value, str) or len(value) > 2048:
        return False
    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and not parsed.fragment
        )
    except ValueError:
        return False


def _canonical_sha256(value: object) -> str:
    try:
        encoded = json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ComfyUICatalogError("COMFYUI_CATALOG_VALUE_INVALID") from exc
    if len(encoded) > _MAX_CATALOG_RECORD_BYTES:
        raise ComfyUICatalogError("COMFYUI_CATALOG_SIZE_LIMIT_EXCEEDED")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ComfyUINodePackageFile:
    """One regular package file in the exact reviewed file inventory."""

    relative_path: str
    size_bytes: int
    sha256: str

    def __post_init__(self) -> None:
        if (
            not _safe_relative_path(self.relative_path)
            or type(self.size_bytes) is not int
            or not 0 <= self.size_bytes <= _MAX_PACKAGE_FILE_BYTES
            or not _digest(self.sha256)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_FILE_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUINodePackageDependency:
    """One exact, immutable dependency in a node package's offline closure."""

    package_id: str
    version: str
    package_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not _token(self.package_id)
            or not _token(self.version)
            or not _digest(self.package_fingerprint)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_DEPENDENCY_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIInstalledNodePackageIdentity:
    """Measured identity of one package in the future verified local inventory."""

    package_id: str
    version: str
    package_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not _token(self.package_id)
            or not _token(self.version)
            or not _digest(self.package_fingerprint)
        ):
            raise ComfyUICatalogError("COMFYUI_INSTALLED_NODE_PACKAGE_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUINodePackagePlanIdentity:
    """Reviewed source identity for one package before it is installed."""

    package_id: str
    version: str
    package_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not _token(self.package_id)
            or not isinstance(self.version, str)
            or _VERSION.fullmatch(self.version) is None
            or not _digest(self.package_fingerprint)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_PLAN_IDENTITY_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUINodePackageSetPlan:
    """Exact approved package closure for review, before local installation."""

    catalog_id: str
    catalog_version: str
    catalog_fingerprint: str
    root_package_ids: tuple[str, ...]
    packages: tuple[ComfyUINodePackagePlanIdentity, ...]
    plan_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.packages, tuple)
            or not 1 <= len(self.packages) <= 256
            or any(
                not isinstance(item, ComfyUINodePackagePlanIdentity)
                for item in self.packages
            )
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_PLAN_INVALID")
        package_ids = tuple(item.package_id for item in self.packages)
        if (
            not _token(self.catalog_id)
            or not isinstance(self.catalog_version, str)
            or _VERSION.fullmatch(self.catalog_version) is None
            or not _digest(self.catalog_fingerprint)
            or not isinstance(self.root_package_ids, tuple)
            or not 1 <= len(self.root_package_ids) <= 256
            or any(not _token(item) for item in self.root_package_ids)
            or tuple(sorted(set(self.root_package_ids))) != self.root_package_ids
            or tuple(sorted(package_ids)) != package_ids
            or len(set(package_ids)) != len(package_ids)
            or not set(self.root_package_ids).issubset(package_ids)
            or not _digest(self.plan_fingerprint)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_PLAN_INVALID")
        expected = _canonical_sha256({
            "schema": 1,
            "catalog_id": self.catalog_id,
            "catalog_version": self.catalog_version,
            "catalog_fingerprint": self.catalog_fingerprint,
            "root_package_ids": list(self.root_package_ids),
            "packages": [
                (item.package_id, item.version, item.package_fingerprint)
                for item in self.packages
            ],
        })
        if expected != self.plan_fingerprint:
            raise ComfyUICatalogError(
                "COMFYUI_NODE_PACKAGE_SET_PLAN_FINGERPRINT_MISMATCH"
            )

    def verify_installed(
        self,
        installed_packages: Mapping[str, ComfyUIInstalledNodePackageIdentity],
    ) -> None:
        """Require post-install measured identities to equal this reviewed plan."""
        if not isinstance(installed_packages, Mapping):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_MISMATCH")
        expected = {
            item.package_id: ComfyUIInstalledNodePackageIdentity(
                item.package_id, item.version, item.package_fingerprint
            )
            for item in self.packages
        }
        if set(installed_packages) != set(expected):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_MISMATCH")
        if any(
            not isinstance(
                installed_packages.get(package_id), ComfyUIInstalledNodePackageIdentity
            )
            or installed_packages[package_id] != identity
            for package_id, identity in expected.items()
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_FINGERPRINT_MISMATCH")


@dataclass(frozen=True, slots=True)
class ComfyUINodeClassAdmission:
    """Reviewed node-class socket contract, independent of live discovery."""

    class_type: str
    tasks: tuple[str, ...]
    required_input_schema_json: tuple[tuple[str, str], ...]
    optional_input_schema_json: tuple[tuple[str, str], ...]
    output_types: tuple[str, ...]
    output_node: bool
    path_input_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            not _token(self.class_type)
            or not isinstance(self.tasks, tuple)
            or not 1 <= len(self.tasks) <= 2
            or any(
                not isinstance(task, str) or task not in {"image", "video"}
                for task in self.tasks
            )
            or len(set(self.tasks)) != len(self.tasks)
            or not isinstance(self.output_node, bool)
            or not isinstance(self.output_types, tuple)
            or len(self.output_types) > 128
            or any(not _token(item) for item in self.output_types)
            or not isinstance(self.path_input_names, tuple)
            or len(self.path_input_names) > 512
            or any(not _token(item) for item in self.path_input_names)
            or len(set(self.path_input_names)) != len(self.path_input_names)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
        all_names: set[str] = set()
        for schemas in (
            self.required_input_schema_json,
            self.optional_input_schema_json,
        ):
            if not isinstance(schemas, tuple) or len(schemas) > 256:
                raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
            names: list[str] = []
            for item in schemas:
                if (
                    not isinstance(item, tuple)
                    or len(item) != 2
                    or not _token(item[0])
                    or not isinstance(item[1], str)
                    or len(item[1]) > 8192
                ):
                    raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
                try:
                    schema = json.loads(item[1])
                except (TypeError, ValueError):
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_CLASS_ADMISSION_INVALID"
                    ) from None
                if (
                    not isinstance(schema, dict)
                    or set(schema) != {"socket_type", "combo_options", "config"}
                    or not _token(schema["socket_type"])
                    or not isinstance(schema["combo_options"], list)
                    or not isinstance(schema["config"], dict)
                ):
                    raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
                try:
                    canonical_schema = json.dumps(
                        schema,
                        ensure_ascii=False,
                        allow_nan=False,
                        separators=(",", ":"),
                        sort_keys=True,
                    )
                except (TypeError, ValueError):
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_CLASS_ADMISSION_INVALID"
                    ) from None
                if (
                    canonical_schema != item[1]
                    or (
                        schema["socket_type"] == "COMBO"
                        and (
                            not schema["combo_options"]
                            or any(
                                not isinstance(option, str) or not option
                                for option in schema["combo_options"]
                            )
                            or len(set(schema["combo_options"]))
                            != len(schema["combo_options"])
                        )
                    )
                    or (
                        schema["socket_type"] != "COMBO"
                        and schema["combo_options"]
                    )
                ):
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_CLASS_ADMISSION_INVALID"
                    )
                names.append(item[0])
            if names != sorted(names) or len(set(names)) != len(names):
                raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
            if all_names.intersection(names):
                raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")
            all_names.update(names)
        if not set(self.path_input_names).issubset(all_names):
            raise ComfyUICatalogError("COMFYUI_NODE_CLASS_ADMISSION_INVALID")

    def canonical_record(self) -> dict[str, Any]:
        return {
            "class_type": self.class_type,
            "tasks": sorted(self.tasks),
            "required": self.required_input_schema_json,
            "optional": self.optional_input_schema_json,
            "outputs": self.output_types,
            "output_node": self.output_node,
            "path_inputs": sorted(self.path_input_names),
        }

    def to_compiler_admission(
        self,
        *,
        package_id: str,
        package_version: str,
        package_fingerprint: str,
    ) -> ComfyUIAdmittedNode:
        required_types = tuple(
            (name, json.loads(schema)["socket_type"])
            for name, schema in self.required_input_schema_json
        )
        optional_types = tuple(
            (name, json.loads(schema)["socket_type"])
            for name, schema in self.optional_input_schema_json
        )
        return ComfyUIAdmittedNode(
            class_type=self.class_type,
            package_id=package_id,
            package_version=package_version,
            package_fingerprint=package_fingerprint,
            tasks=self.tasks,
            required_input_types=required_types,
            optional_input_types=optional_types,
            output_types=self.output_types,
            output_node=self.output_node,
            path_input_names=self.path_input_names,
            required_input_schema_json=self.required_input_schema_json,
            optional_input_schema_json=self.optional_input_schema_json,
        )


@dataclass(frozen=True, slots=True)
class ComfyUINodePackageAdmission:
    """Application-reviewed immutable node package declaration.

    A record is metadata only. The file inventory must be independently measured
    by the future MYAGENT-owned package verifier before its fingerprint is supplied
    as an installed package fact.
    """

    package_id: str
    version: str
    source_repository: str
    source_revision: str
    license_id: str
    provenance_url: str
    files: tuple[ComfyUINodePackageFile, ...]
    dependencies: tuple[ComfyUINodePackageDependency, ...]
    declared_capabilities: tuple[str, ...]
    node_classes: tuple[ComfyUINodeClassAdmission, ...]
    review_status: str
    review_evidence_id: str
    prestartup_script_paths: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            not _token(self.package_id)
            or not _token(self.version)
            or not _https_url(self.source_repository)
            or not isinstance(self.source_revision, str)
            or _REVISION.fullmatch(self.source_revision) is None
            or not _token(self.license_id)
            or not _https_url(self.provenance_url)
            or not isinstance(self.review_status, str)
            or self.review_status not in {"approved", "blocked", "revoked"}
            or not _token(self.review_evidence_id)
            or not isinstance(self.files, tuple)
            or not 1 <= len(self.files) <= _MAX_PACKAGE_FILES
            or any(not isinstance(item, ComfyUINodePackageFile) for item in self.files)
            or len({item.relative_path for item in self.files}) != len(self.files)
            or sum(item.size_bytes for item in self.files) > _MAX_PACKAGE_TOTAL_BYTES
            or not isinstance(self.dependencies, tuple)
            or len(self.dependencies) > 256
            or any(
                not isinstance(item, ComfyUINodePackageDependency)
                for item in self.dependencies
            )
            or len({item.package_id for item in self.dependencies}) != len(self.dependencies)
            or not isinstance(self.declared_capabilities, tuple)
            or len(self.declared_capabilities) > 64
            or any(not _token(item) for item in self.declared_capabilities)
            or len(set(self.declared_capabilities)) != len(self.declared_capabilities)
            or not isinstance(self.node_classes, tuple)
            or not self.node_classes
            or len(self.node_classes) > 4096
            or any(not isinstance(item, ComfyUINodeClassAdmission) for item in self.node_classes)
            or len({item.class_type for item in self.node_classes}) != len(self.node_classes)
            or not isinstance(self.prestartup_script_paths, tuple)
            or len(self.prestartup_script_paths) > 256
            or any(not _safe_relative_path(item) for item in self.prestartup_script_paths)
            or len(set(self.prestartup_script_paths)) != len(self.prestartup_script_paths)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_ADMISSION_INVALID")
        if any(item.package_id == self.package_id for item in self.dependencies):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_DEPENDENCY_INVALID")
        file_paths = {item.relative_path for item in self.files}
        if (
            not set(self.prestartup_script_paths).issubset(file_paths)
            or any(
                item.relative_path.rsplit("/", 1)[-1] == "prestartup_script.py"
                and item.relative_path not in self.prestartup_script_paths
                for item in self.files
            )
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_FILE_INVENTORY_INVALID")
        if (
            self.review_status == "approved"
            and (
                self.prestartup_script_paths
                or not set(self.declared_capabilities).issubset(_SAFE_CAPABILITIES)
            )
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_POLICY_BLOCKED")
        if tuple(sorted(self.files, key=lambda item: item.relative_path)) != self.files:
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_FILE_INVENTORY_INVALID")
        if tuple(sorted(self.dependencies, key=lambda item: item.package_id)) != self.dependencies:
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_DEPENDENCY_INVALID")
        if tuple(sorted(self.node_classes, key=lambda item: item.class_type)) != self.node_classes:
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_ADMISSION_INVALID")

    @property
    def file_inventory_fingerprint(self) -> str:
        return _canonical_sha256([
            (item.relative_path, item.size_bytes, item.sha256) for item in self.files
        ])

    @property
    def dependency_closure_fingerprint(self) -> str:
        return _canonical_sha256([
            (item.package_id, item.version, item.package_fingerprint)
            for item in self.dependencies
        ])

    @property
    def fingerprint(self) -> str:
        return _canonical_sha256({
            "schema": 1,
            "package_id": self.package_id,
            "version": self.version,
            "source_repository": self.source_repository,
            "source_revision": self.source_revision,
            "license_id": self.license_id,
            "provenance_url": self.provenance_url,
            "file_inventory_fingerprint": self.file_inventory_fingerprint,
            "dependency_closure_fingerprint": self.dependency_closure_fingerprint,
            "declared_capabilities": sorted(self.declared_capabilities),
            "node_classes": [item.canonical_record() for item in self.node_classes],
            "prestartup_script_paths": sorted(self.prestartup_script_paths),
        })


@dataclass(frozen=True, slots=True)
class ComfyUITemplateParameterRef:
    """Reference to one required value supplied when a template is instantiated."""

    name: str

    def __post_init__(self) -> None:
        if not _token(self.name):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PARAMETER_INVALID")


def _template_value(value: Any) -> Any:
    if isinstance(value, ComfyUITemplateParameterRef):
        return {"parameter": value.name}
    if isinstance(value, ComfyUIOutputLink):
        return {"link": [value.node_id, value.output_index]}
    if isinstance(value, ComfyUIManagedReference):
        return {
            "managed_reference": {
                "kind": value.kind,
                "reference_id": value.reference_id,
            }
        }
    if isinstance(value, str):
        if len(value) > 16 * 1024 or "\x00" in value:
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_VALUE_INVALID")
        return value
    if type(value) in (int, bool):
        return value
    if type(value) is float and math.isfinite(value):
        return value
    raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_VALUE_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowTemplateNode:
    """One fixed graph node whose variable values are named parameter references."""

    node_id: str
    class_type: str
    inputs: Mapping[str, Any]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.node_id, str)
            or _NODE_ID.fullmatch(self.node_id) is None
            or not _token(self.class_type)
            or not isinstance(self.inputs, Mapping)
            or len(self.inputs) > 256
            or any(not _token(name) for name in self.inputs)
        ):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_NODE_INVALID")
        for value in self.inputs.values():
            _template_value(value)
        object.__setattr__(self, "inputs", MappingProxyType(dict(self.inputs)))


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowTemplate:
    """Versioned, application-owned graph template; never raw ComfyUI prompt JSON."""

    template_id: str
    version: str
    task: str
    required_node_package_ids: tuple[str, ...]
    parameters: tuple[str, ...]
    nodes: tuple[ComfyUIWorkflowTemplateNode, ...]
    output_node_ids: tuple[str, ...]
    # Exact model capability selectors; empty legacy declarations are never auto-selected.
    model_architectures: tuple[str, ...] = ()
    artifact_formats: tuple[str, ...] = ()
    modes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            not _token(self.template_id)
            or not isinstance(self.version, str)
            or _VERSION.fullmatch(self.version) is None
            or not isinstance(self.task, str)
            or self.task not in {"image", "video"}
            or not isinstance(self.required_node_package_ids, tuple)
            or not self.required_node_package_ids
            or len(self.required_node_package_ids) > 256
            or any(not _token(item) for item in self.required_node_package_ids)
            or len(set(self.required_node_package_ids)) != len(self.required_node_package_ids)
            or not isinstance(self.parameters, tuple)
            or len(self.parameters) > _MAX_TEMPLATE_PARAMETERS
            or any(not _token(item) for item in self.parameters)
            or len(set(self.parameters)) != len(self.parameters)
            or not isinstance(self.nodes, tuple)
            or not 1 <= len(self.nodes) <= _MAX_TEMPLATE_NODES
            or any(not isinstance(item, ComfyUIWorkflowTemplateNode) for item in self.nodes)
            or len({item.node_id for item in self.nodes}) != len(self.nodes)
            or not isinstance(self.output_node_ids, tuple)
            or not self.output_node_ids
            or any(
                not isinstance(item, str) or _NODE_ID.fullmatch(item) is None
                for item in self.output_node_ids
            )
            or len(self.output_node_ids) > _MAX_TEMPLATE_NODES
            or len(set(self.output_node_ids)) != len(self.output_node_ids)
            or set(self.output_node_ids) - {item.node_id for item in self.nodes}
            or any(
                not isinstance(getattr(self, field_name), tuple)
                or len(getattr(self, field_name)) > 256
                or any(not _token(value) for value in getattr(self, field_name))
                or len(set(getattr(self, field_name))) != len(getattr(self, field_name))
                for field_name in ("model_architectures", "artifact_formats", "modes")
            )
            or (
                any((self.model_architectures, self.artifact_formats, self.modes))
                and not all((self.model_architectures, self.artifact_formats, self.modes))
            )
        ):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_INVALID")
        used_parameters = {
            value.name
            for node in self.nodes
            for value in node.inputs.values()
            if isinstance(value, ComfyUITemplateParameterRef)
        }
        if used_parameters != set(self.parameters):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PARAMETER_INVALID")
        used_classes = {item.class_type for item in self.nodes}
        if len(used_classes) < len(self.required_node_package_ids):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PACKAGE_INVALID")

    @property
    def workflow_id(self) -> str:
        return f"{self.template_id}.v{self.version.replace('.', '_')}"

    @property
    def fingerprint(self) -> str:
        return _canonical_sha256({
            "schema": 1,
            "template_id": self.template_id,
            "version": self.version,
            "task": self.task,
            "model_architectures": sorted(self.model_architectures),
            "artifact_formats": sorted(self.artifact_formats),
            "modes": sorted(self.modes),
            "required_node_package_ids": sorted(self.required_node_package_ids),
            "parameters": sorted(self.parameters),
            "nodes": [
                {
                    "node_id": node.node_id,
                    "class_type": node.class_type,
                    "inputs": [
                        (name, _template_value(value))
                        for name, value in sorted(node.inputs.items())
                    ],
                }
                for node in sorted(self.nodes, key=lambda item: item.node_id)
            ],
            "output_node_ids": sorted(self.output_node_ids),
        })

    def instantiate(
        self,
        parameters: Mapping[str, Any],
        *,
        catalog_fingerprint: str,
    ) -> ComfyUIWorkflowSpec:
        if not _digest(catalog_fingerprint):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_CATALOG_FINGERPRINT_INVALID")
        if not isinstance(parameters, Mapping):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PARAMETERS_INVALID")
        if set(parameters) != set(self.parameters):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PARAMETERS_INVALID")
        nodes: list[ComfyUIWorkflowNode] = []
        for template_node in self.nodes:
            inputs: dict[str, Any] = {}
            for name, value in template_node.inputs.items():
                resolved = (
                    parameters[value.name]
                    if isinstance(value, ComfyUITemplateParameterRef)
                    else value
                )
                _template_value(resolved)
                inputs[name] = resolved
            nodes.append(ComfyUIWorkflowNode(
                node_id=template_node.node_id,
                class_type=template_node.class_type,
                inputs=inputs,
            ))
        return ComfyUIWorkflowSpec(
            workflow_id=self.workflow_id,
            task=self.task,
            nodes=tuple(nodes),
            output_node_ids=self.output_node_ids,
            template_fingerprint=self.fingerprint,
            catalog_fingerprint=catalog_fingerprint,
        )


@dataclass(frozen=True, slots=True)
class ComfyUINodeAdmissionCatalog:
    """Immutable app-owned package admission records for the compiler boundary."""

    catalog_id: str
    version: str
    packages: tuple[ComfyUINodePackageAdmission, ...]

    def __post_init__(self) -> None:
        if (
            not _token(self.catalog_id)
            or not isinstance(self.version, str)
            or _VERSION.fullmatch(self.version) is None
            or not isinstance(self.packages, tuple)
            or len(self.packages) > 256
            or any(not isinstance(item, ComfyUINodePackageAdmission) for item in self.packages)
            or len({item.package_id for item in self.packages}) != len(self.packages)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_ADMISSION_CATALOG_INVALID")

    @property
    def fingerprint(self) -> str:
        return _canonical_sha256({
            "catalog_id": self.catalog_id,
            "version": self.version,
            "packages": [
                (
                    item.package_id,
                    item.version,
                    item.fingerprint,
                    item.review_status,
                    item.review_evidence_id,
                )
                for item in sorted(self.packages, key=lambda item: item.package_id)
            ],
        })

    def resolve_package_set(
        self,
        root_package_ids: Iterable[str],
    ) -> ComfyUINodePackageSetPlan:
        """Resolve an approved recursive package closure for pre-install review."""
        if isinstance(root_package_ids, (str, bytes)) or not isinstance(
            root_package_ids, Iterable
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_PLAN_INPUT_INVALID")
        roots = tuple(root_package_ids)
        if (
            not roots
            or len(roots) > 256
            or any(not isinstance(item, str) or not _token(item) for item in roots)
            or len(set(roots)) != len(roots)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_SET_PLAN_INPUT_INVALID")

        package_map = {item.package_id: item for item in self.packages}
        resolved: dict[str, ComfyUINodePackageAdmission] = {}
        visiting: set[str] = set()

        def visit(package_id: str) -> None:
            if package_id in visiting:
                raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_DEPENDENCY_CYCLE")
            package = package_map.get(package_id)
            if package is None or package.review_status != "approved":
                raise ComfyUICatalogError("COMFYUI_NODE_PACKAGE_NOT_ADMITTED")
            existing = resolved.get(package_id)
            if existing is not None:
                if existing.fingerprint != package.fingerprint:
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_PACKAGE_DEPENDENCY_CONFLICT"
                    )
                return
            visiting.add(package_id)
            for dependency in package.dependencies:
                child = package_map.get(dependency.package_id)
                if child is None:
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID"
                    )
                visit(dependency.package_id)
                if (
                    child.version != dependency.version
                    or child.fingerprint != dependency.package_fingerprint
                ):
                    raise ComfyUICatalogError(
                        "COMFYUI_NODE_PACKAGE_DEPENDENCY_CLOSURE_INVALID"
                    )
            visiting.remove(package_id)
            resolved[package_id] = package
            if len(resolved) > 256:
                raise ComfyUICatalogError(
                    "COMFYUI_NODE_PACKAGE_SET_PLAN_LIMIT_EXCEEDED"
                )

        for package_id in sorted(roots):
            visit(package_id)

        identities = tuple(
            ComfyUINodePackagePlanIdentity(
                package_id=package.package_id,
                version=package.version,
                package_fingerprint=package.fingerprint,
            )
            for package in sorted(resolved.values(), key=lambda item: item.package_id)
        )
        canonical_roots = tuple(sorted(roots))
        values = {
            "schema": 1,
            "catalog_id": self.catalog_id,
            "catalog_version": self.version,
            "catalog_fingerprint": self.fingerprint,
            "root_package_ids": list(canonical_roots),
            "packages": [
                (item.package_id, item.version, item.package_fingerprint)
                for item in identities
            ],
        }
        return ComfyUINodePackageSetPlan(
            catalog_id=self.catalog_id,
            catalog_version=self.version,
            catalog_fingerprint=self.fingerprint,
            root_package_ids=canonical_roots,
            packages=identities,
            plan_fingerprint=_canonical_sha256(values),
        )

    def resolve_for_template(
        self,
        template: ComfyUIWorkflowTemplate,
        *,
        inventory: ComfyUINodeInventory,
        installed_packages: Mapping[str, ComfyUIInstalledNodePackageIdentity],
    ) -> Mapping[str, ComfyUIAdmittedNode]:
        """Resolve exact reviewed packages against measured local identities and schemas."""
        if (
            not isinstance(template, ComfyUIWorkflowTemplate)
            or not isinstance(inventory, ComfyUINodeInventory)
            or not isinstance(installed_packages, Mapping)
        ):
            raise ComfyUICatalogError("COMFYUI_NODE_ADMISSION_INPUT_INVALID")
        package_ids = set(template.required_node_package_ids)
        package_set_plan = self.resolve_package_set(
            template.required_node_package_ids
        )
        package_map = {item.package_id: item for item in self.packages}
        package_records = {
            item.package_id: package_map[item.package_id]
            for item in package_set_plan.packages
        }
        package_set_plan.verify_installed(installed_packages)

        class_owners: dict[str, tuple[ComfyUINodePackageAdmission, ComfyUINodeClassAdmission]] = {}
        for package in package_records.values():
            for node_class in package.node_classes:
                if node_class.class_type in class_owners:
                    raise ComfyUICatalogError("COMFYUI_NODE_CLASS_AMBIGUOUS")
                class_owners[node_class.class_type] = (package, node_class)

        discovered = {item.class_type: item for item in inventory.nodes}
        result: dict[str, ComfyUIAdmittedNode] = {}
        for class_type in {item.class_type for item in template.nodes}:
            owner = class_owners.get(class_type)
            descriptor = discovered.get(class_type)
            if owner is None or descriptor is None:
                raise ComfyUICatalogError("COMFYUI_NODE_NOT_ADMITTED")
            package, node_class = owner
            admission = node_class.to_compiler_admission(
                package_id=package.package_id,
                package_version=package.version,
                package_fingerprint=package.fingerprint,
            )
            if (
                descriptor.required_input_types != admission.required_input_types
                or descriptor.optional_input_types != admission.optional_input_types
                or descriptor.required_input_schema_json != admission.required_input_schema_json
                or descriptor.optional_input_schema_json != admission.optional_input_schema_json
                or descriptor.output_types != admission.output_types
                or descriptor.output_node is not admission.output_node
            ):
                raise ComfyUICatalogError("COMFYUI_NODE_SCHEMA_DRIFT")
            result[class_type] = admission
        if {
            owner[0].package_id for owner in (
                class_owners[class_type]
                for class_type in {item.class_type for item in template.nodes}
            )
        } != package_ids:
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_PACKAGE_INVALID")
        return MappingProxyType(result)


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowTemplateCatalog:
    """Immutable, exact-version application-owned workflow template catalog."""

    catalog_id: str
    version: str
    templates: tuple[ComfyUIWorkflowTemplate, ...]

    def __post_init__(self) -> None:
        if (
            not _token(self.catalog_id)
            or not isinstance(self.version, str)
            or _VERSION.fullmatch(self.version) is None
            or not isinstance(self.templates, tuple)
            or len(self.templates) > 512
            or any(not isinstance(item, ComfyUIWorkflowTemplate) for item in self.templates)
            or len({
                (item.template_id, item.version) for item in self.templates
            }) != len(self.templates)
        ):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_CATALOG_INVALID")

    @property
    def fingerprint(self) -> str:
        return _canonical_sha256({
            "catalog_id": self.catalog_id,
            "version": self.version,
            "templates": [
                (item.template_id, item.version, item.fingerprint)
                for item in sorted(
                    self.templates,
                    key=lambda item: (item.template_id, item.version),
                )
            ],
        })

    def get(self, template_id: str, version: str) -> ComfyUIWorkflowTemplate:
        matches = [
            item for item in self.templates
            if item.template_id == template_id and item.version == version
        ]
        if len(matches) != 1:
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_NOT_FOUND")
        return matches[0]

    def resolve_compatible(
        self,
        *,
        model_architecture: str,
        task: str,
        artifact_format: str,
        mode: str,
    ) -> ComfyUIWorkflowTemplate:
        """Resolve exactly one reviewed template from trusted model capabilities."""
        if (
            not _token(model_architecture)
            or not isinstance(task, str)
            or task not in {"image", "video"}
            or not _token(artifact_format)
            or not _token(mode)
        ):
            raise ComfyUICatalogError(
                "COMFYUI_WORKFLOW_TEMPLATE_COMPATIBILITY_INPUT_INVALID"
            )
        matches = [
            item for item in self.templates
            if item.model_architectures
            and model_architecture in item.model_architectures
            and item.task == task
            and artifact_format in item.artifact_formats
            and mode in item.modes
        ]
        if not matches:
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_NOT_FOUND")
        if len(matches) != 1:
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_TEMPLATE_AMBIGUOUS")
        return matches[0]

    def instantiate(
        self,
        template_id: str,
        version: str,
        parameters: Mapping[str, Any],
        *,
        catalog_fingerprint: str,
    ) -> ComfyUIWorkflowSpec:
        return self.get(template_id, version).instantiate(
            parameters, catalog_fingerprint=catalog_fingerprint
        )


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowCatalogResolution:
    """One exact template, node-admission set and compiler-ready specification."""

    spec: ComfyUIWorkflowSpec
    admissions: Mapping[str, ComfyUIAdmittedNode]
    catalog_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.spec, ComfyUIWorkflowSpec)
            or not isinstance(self.admissions, Mapping)
            or not _digest(self.catalog_fingerprint)
            or self.spec.catalog_fingerprint != self.catalog_fingerprint
            or self.spec.template_fingerprint is None
            or {
                node.class_type for node in self.spec.nodes
            } != set(self.admissions)
            or any(
                not _token(class_type)
                or not isinstance(admission, ComfyUIAdmittedNode)
                or admission.class_type != class_type
                for class_type, admission in self.admissions.items()
            )
        ):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_CATALOG_RESOLUTION_INVALID")
        object.__setattr__(
            self, "admissions", MappingProxyType(dict(self.admissions))
        )


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowCatalog:
    """Application-owned composition of exact node admissions and templates."""

    node_admission_catalog: ComfyUINodeAdmissionCatalog
    template_catalog: ComfyUIWorkflowTemplateCatalog

    def __post_init__(self) -> None:
        if (
            not isinstance(self.node_admission_catalog, ComfyUINodeAdmissionCatalog)
            or not isinstance(self.template_catalog, ComfyUIWorkflowTemplateCatalog)
        ):
            raise ComfyUICatalogError("COMFYUI_WORKFLOW_CATALOG_INVALID")

    @property
    def fingerprint(self) -> str:
        return _canonical_sha256({
            "node_admission_catalog": self.node_admission_catalog.fingerprint,
            "workflow_template_catalog": self.template_catalog.fingerprint,
        })

    def resolve(
        self,
        template_id: str,
        version: str,
        parameters: Mapping[str, Any],
        *,
        inventory: ComfyUINodeInventory,
        installed_packages: Mapping[str, ComfyUIInstalledNodePackageIdentity],
    ) -> ComfyUIWorkflowCatalogResolution:
        template = self.template_catalog.get(template_id, version)
        admissions = self.node_admission_catalog.resolve_for_template(
            template,
            inventory=inventory,
            installed_packages=installed_packages,
        )
        spec = template.instantiate(
            parameters, catalog_fingerprint=self.fingerprint
        )
        return ComfyUIWorkflowCatalogResolution(
            spec=spec,
            admissions=admissions,
            catalog_fingerprint=self.fingerprint,
        )
