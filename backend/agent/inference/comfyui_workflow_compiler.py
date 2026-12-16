"""Typed, fail-closed compiler for admitted ComfyUI workflow graphs.

Discovered ComfyUI schemas are compared with separately admitted immutable node
records. Discovery alone never authorizes a node or workflow.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath
from types import MappingProxyType
from typing import Any

from agent.inference.comfyui_api_client import (
    ComfyUIApiError,
    ComfyUINodeDescriptor,
    ComfyUINodeInventory,
    ComfyUIReadOnlyApiClient,
)
from agent.inference.comfyui_artifact_resolver import (
    ComfyUIManagedReference,
    ComfyUIResolvedManagedReferences,
)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
_NODE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_TASKS = frozenset({"image", "video"})
_MAX_NODES = 256
_MAX_EDGES = 1024
_MAX_INPUTS = 4096
_MAX_GRAPH_BYTES = 1024 * 1024
_MAX_LITERAL_STRING = 16 * 1024
_MAX_MANAGED_PATH = 512


class ComfyUIWorkflowError(ValueError):
    """Stable fail-closed error for invalid or unadmitted workflow graphs."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUIAdmittedNode:
    """Trusted application-owned admission record for one exact node class."""

    class_type: str
    package_id: str
    package_version: str
    package_fingerprint: str
    tasks: tuple[str, ...]
    required_input_types: tuple[tuple[str, str], ...]
    optional_input_types: tuple[tuple[str, str], ...]
    output_types: tuple[str, ...]
    output_node: bool
    path_input_names: tuple[str, ...] = ()
    required_input_schema_json: tuple[tuple[str, str], ...] = ()
    optional_input_schema_json: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("class_type", "package_id", "package_version"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not _TOKEN.fullmatch(value):
                raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
        if (
            not isinstance(self.package_fingerprint, str)
            or not _SHA256.fullmatch(self.package_fingerprint)
            or not isinstance(self.tasks, tuple)
            or not self.tasks
            or any(not isinstance(task, str) or task not in _TASKS for task in self.tasks)
            or len(set(self.tasks)) != len(self.tasks)
            or type(self.output_node) is not bool
        ):
            raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
        for entries in (self.required_input_types, self.optional_input_types):
            if (
                not isinstance(entries, tuple)
                or any(not isinstance(item, tuple) or len(item) != 2 for item in entries)
                or any(
                    not isinstance(name, str)
                    or not _TOKEN.fullmatch(name)
                    or not isinstance(value_type, str)
                    or not _TOKEN.fullmatch(value_type)
                    for name, value_type in entries
                )
                or len({item[0] for item in entries}) != len(entries)
            ):
                raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
        required_names = {name for name, _ in self.required_input_types}
        optional_names = {name for name, _ in self.optional_input_types}
        for field_name, type_entries in (
            ("required_input_schema_json", self.required_input_types),
            ("optional_input_schema_json", self.optional_input_types),
        ):
            schemas = getattr(self, field_name)
            if not isinstance(schemas, tuple):
                raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
            if not schemas:
                if any(value_type == "COMBO" for _, value_type in type_entries):
                    raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
                schemas = tuple(sorted(
                    (
                        name,
                        json.dumps(
                            {
                                "socket_type": value_type,
                                "combo_options": [],
                                "config": {},
                            },
                            separators=(",", ":"),
                            sort_keys=True,
                        ),
                    )
                    for name, value_type in type_entries
                ))
                object.__setattr__(self, field_name, schemas)
            if (
                any(
                    not isinstance(item, tuple)
                    or len(item) != 2
                    or not isinstance(item[0], str)
                    or not isinstance(item[1], str)
                    or len(item[1]) > 8192
                    for item in schemas
                )
                or tuple(sorted(schemas)) != schemas
                or len(schemas) != len(type_entries)
                or len({item[0] for item in schemas}) != len(schemas)
            ):
                raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
            expected_types = dict(type_entries)
            if {name for name, _ in schemas} != set(expected_types):
                raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
            for name, schema_json in schemas:
                try:
                    schema = json.loads(schema_json)
                    if (
                        not isinstance(schema, dict)
                        or set(schema) != {"socket_type", "combo_options", "config"}
                    ):
                        raise ValueError
                    definition = [
                        schema["combo_options"]
                        if schema["socket_type"] == "COMBO"
                        else schema["socket_type"],
                        schema["config"],
                    ]
                    parsed_type, parsed_json = (
                        ComfyUIReadOnlyApiClient._parse_input_definition(definition)
                    )
                except (TypeError, ValueError, KeyError, ComfyUIApiError):
                    raise ComfyUIWorkflowError(
                        "COMFYUI_NODE_ADMISSION_INVALID"
                    ) from None
                if (
                    name not in expected_types
                    or parsed_type != expected_types[name]
                    or parsed_json != schema_json
                ):
                    raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
        if (
            required_names & optional_names
            or not isinstance(self.output_types, tuple)
            or not isinstance(self.path_input_names, tuple)
            or any(
                not isinstance(name, str) or not _TOKEN.fullmatch(name)
                for name in self.path_input_names
            )
            or len(set(self.path_input_names)) != len(self.path_input_names)
            or not set(self.path_input_names).issubset(required_names | optional_names)
            or any(
                dict(self.required_input_types + self.optional_input_types)[name]
                not in {"STRING", "COMBO"}
                for name in self.path_input_names
            )
        ):
            raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")
        if any(
            not isinstance(value_type, str)
            or not _TOKEN.fullmatch(value_type)
            for value_type in self.output_types
        ):
            raise ComfyUIWorkflowError("COMFYUI_NODE_ADMISSION_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIOutputLink:
    """Reference to one output socket of another node in the same graph."""

    node_id: str
    output_index: int

    def __post_init__(self) -> None:
        if (
            not isinstance(self.node_id, str)
            or not _NODE_ID.fullmatch(self.node_id)
            or type(self.output_index) is not int
            or self.output_index < 0
        ):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LINK_INVALID")


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowNode:
    """One typed node instance; inputs contain literals or explicit output links."""

    node_id: str
    class_type: str
    inputs: Mapping[str, Any]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.node_id, str)
            or not _NODE_ID.fullmatch(self.node_id)
            or not isinstance(self.class_type, str)
            or not _TOKEN.fullmatch(self.class_type)
            or not isinstance(self.inputs, Mapping)
            or len(self.inputs) > 256
            or any(
                not isinstance(name, str) or not _TOKEN.fullmatch(name)
                for name in self.inputs
            )
        ):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_NODE_INVALID")
        object.__setattr__(self, "inputs", MappingProxyType(dict(self.inputs)))


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowSpec:
    """Engine-neutral workflow graph after application-owned template selection."""

    workflow_id: str
    task: str
    nodes: tuple[ComfyUIWorkflowNode, ...]
    output_node_ids: tuple[str, ...]
    template_fingerprint: str | None = None
    catalog_fingerprint: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.workflow_id, str)
            or not _TOKEN.fullmatch(self.workflow_id)
            or not isinstance(self.task, str)
            or self.task not in _TASKS
            or not isinstance(self.nodes, tuple)
            or not 1 <= len(self.nodes) <= _MAX_NODES
            or any(not isinstance(node, ComfyUIWorkflowNode) for node in self.nodes)
            or len({node.node_id for node in self.nodes}) != len(self.nodes)
            or not isinstance(self.output_node_ids, tuple)
            or not self.output_node_ids
            or any(
                not isinstance(node_id, str) or not _NODE_ID.fullmatch(node_id)
                for node_id in self.output_node_ids
            )
            or len(set(self.output_node_ids)) != len(self.output_node_ids)
            or (
                self.template_fingerprint is not None
                and (
                    not isinstance(self.template_fingerprint, str)
                    or not _SHA256.fullmatch(self.template_fingerprint)
                )
            )
            or (
                self.catalog_fingerprint is not None
                and (
                    not isinstance(self.catalog_fingerprint, str)
                    or not _SHA256.fullmatch(self.catalog_fingerprint)
                )
            )
        ):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_SPEC_INVALID")


@dataclass(frozen=True, slots=True)
class CompiledComfyUIWorkflow:
    """Canonical prompt graph plus the exact admission-bound fingerprint."""

    workflow_id: str
    task: str
    fingerprint: str
    package_fingerprints: tuple[str, ...]
    output_node_ids: tuple[str, ...]
    managed_reference_fingerprint: str | None
    _nodes: tuple[tuple[str, str, tuple[tuple[str, Any], ...]], ...]

    def to_prompt_graph(self) -> dict[str, dict[str, Any]]:
        """Return a fresh ComfyUI API graph; callers cannot mutate compiler state."""
        graph: dict[str, dict[str, Any]] = {}
        for node_id, class_type, inputs in self._nodes:
            graph[node_id] = {
                "class_type": class_type,
                "inputs": {
                    name: (
                        [value.node_id, value.output_index]
                        if isinstance(value, ComfyUIOutputLink)
                        else value
                    )
                    for name, value in inputs
                },
            }
        return graph


class ComfyUIWorkflowCompiler:
    """Compile only graphs whose discovered socket signatures match trusted admission records."""

    def compile(
        self,
        spec: ComfyUIWorkflowSpec,
        *,
        inventory: ComfyUINodeInventory,
        admissions: Mapping[str, ComfyUIAdmittedNode],
        managed_references: ComfyUIResolvedManagedReferences | None = None,
    ) -> CompiledComfyUIWorkflow:
        if (
            not isinstance(spec, ComfyUIWorkflowSpec)
            or not isinstance(inventory, ComfyUINodeInventory)
            or not isinstance(admissions, Mapping)
            or (
                managed_references is not None
                and not isinstance(managed_references, ComfyUIResolvedManagedReferences)
            )
        ):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_INPUT_INVALID")

        discovered = {node.class_type: node for node in inventory.nodes}
        graph_nodes = {node.node_id: node for node in spec.nodes}
        resolved: dict[str, ComfyUIAdmittedNode] = {}
        edge_count = 0
        input_count = 0
        literal_bytes = 0
        compiled_inputs: dict[str, dict[str, Any]] = {}
        canonical_inputs: dict[str, dict[str, Any]] = {}
        used_reference_keys: set[str] = set()
        reference_map = (
            managed_references.paths if managed_references is not None else {}
        )

        for node in spec.nodes:
            admission = admissions.get(node.class_type)
            descriptor = discovered.get(node.class_type)
            if (
                not isinstance(admission, ComfyUIAdmittedNode)
                or descriptor is None
                or admission.class_type != node.class_type
            ):
                raise ComfyUIWorkflowError("COMFYUI_NODE_NOT_ADMITTED")
            self._verify_schema(descriptor, admission)
            if spec.task not in admission.tasks:
                raise ComfyUIWorkflowError("COMFYUI_NODE_TASK_UNSUPPORTED")
            resolved[node.node_id] = admission

            required = dict(admission.required_input_types)
            optional = dict(admission.optional_input_types)
            input_schemas = dict(
                admission.required_input_schema_json
                + admission.optional_input_schema_json
            )
            supplied = set(node.inputs)
            input_count += len(supplied)
            if input_count > _MAX_INPUTS:
                raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_INPUT_LIMIT_EXCEEDED")
            if not set(required).issubset(supplied) or supplied - (set(required) | set(optional)):
                raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_INPUT_SCHEMA_MISMATCH")
            compiled_inputs[node.node_id] = {}
            canonical_inputs[node.node_id] = {}
            for input_name, value in node.inputs.items():
                expected_type = required.get(input_name, optional.get(input_name))
                if input_name in admission.path_input_names:
                    if not isinstance(value, ComfyUIManagedReference):
                        raise ComfyUIWorkflowError(
                            "COMFYUI_MANAGED_REFERENCE_REQUIRED"
                        )
                    reference_key = f"{value.kind}:{value.reference_id}"
                    used_reference_keys.add(reference_key)
                    safe_path = self._validate_managed_path(
                        reference_map.get(reference_key)
                    )
                    input_schema = json.loads(input_schemas[input_name])
                    if (
                        input_schema["socket_type"] == "COMBO"
                        and safe_path not in input_schema["combo_options"]
                    ):
                        raise ComfyUIWorkflowError(
                            "COMFYUI_MANAGED_REFERENCE_UNRESOLVED"
                        )
                    compiled_inputs[node.node_id][input_name] = safe_path
                    canonical_inputs[node.node_id][input_name] = {
                        "managed_reference": {
                            "kind": value.kind,
                            "reference_id": value.reference_id,
                            "relative_path": safe_path,
                        }
                    }
                    literal_bytes += len(safe_path.encode("utf-8"))
                    if literal_bytes > _MAX_GRAPH_BYTES:
                        raise ComfyUIWorkflowError(
                            "COMFYUI_WORKFLOW_SIZE_LIMIT_EXCEEDED"
                        )
                elif isinstance(value, ComfyUIManagedReference):
                    raise ComfyUIWorkflowError(
                        "COMFYUI_MANAGED_REFERENCE_NOT_ALLOWED"
                    )
                elif isinstance(value, ComfyUIOutputLink):
                    edge_count += 1
                    source = graph_nodes.get(value.node_id)
                    source_admission = resolved.get(value.node_id)
                    if source is None:
                        source_admission = None
                    if source_admission is None:
                        source_admission = admissions.get(source.class_type) if source else None
                    if not isinstance(source_admission, ComfyUIAdmittedNode):
                        raise ComfyUIWorkflowError("COMFYUI_NODE_NOT_ADMITTED")
                    if (
                        value.output_index >= len(source_admission.output_types)
                        or not self._types_compatible(
                            source_admission.output_types[value.output_index],
                            expected_type,
                        )
                    ):
                        raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LINK_TYPE_MISMATCH")
                    compiled_inputs[node.node_id][input_name] = value
                    canonical_inputs[node.node_id][input_name] = {
                        "link": [value.node_id, value.output_index]
                    }
                else:
                    self._validate_literal(
                        value, expected_type, schema_json=input_schemas[input_name]
                    )
                    compiled_inputs[node.node_id][input_name] = value
                    canonical_inputs[node.node_id][input_name] = value
                    try:
                        literal_bytes += len(json.dumps(
                            value, ensure_ascii=False, allow_nan=False,
                            separators=(",", ":"),
                        ).encode("utf-8"))
                    except (TypeError, ValueError) as exc:
                        raise ComfyUIWorkflowError(
                            "COMFYUI_WORKFLOW_LITERAL_INVALID"
                        ) from exc
                    if literal_bytes > _MAX_GRAPH_BYTES:
                        raise ComfyUIWorkflowError(
                            "COMFYUI_WORKFLOW_SIZE_LIMIT_EXCEEDED"
                        )

        if set(reference_map) != used_reference_keys:
            raise ComfyUIWorkflowError("COMFYUI_MANAGED_REFERENCE_SET_MISMATCH")
        if edge_count > _MAX_EDGES:
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_EDGE_LIMIT_EXCEEDED")
        self._validate_acyclic(spec.nodes)
        declared_outputs = set(spec.output_node_ids)
        if (
            declared_outputs - set(graph_nodes)
            or any(not resolved[node_id].output_node for node_id in declared_outputs)
        ):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_OUTPUT_INVALID")

        canonical_nodes = []
        for node in sorted(spec.nodes, key=lambda item: item.node_id):
            inputs = []
            for name in sorted(node.inputs):
                inputs.append((name, canonical_inputs[node.node_id][name]))
            canonical_nodes.append({
                "id": node.node_id,
                "class_type": node.class_type,
                "inputs": inputs,
            })
        package_fingerprints = tuple(sorted({
            admission.package_fingerprint for admission in resolved.values()
        }))
        node_schema_fingerprints = tuple(sorted({
            hashlib.sha256(json.dumps(
                {
                    "class_type": admission.class_type,
                    "package_id": admission.package_id,
                    "package_version": admission.package_version,
                    "tasks": admission.tasks,
                    "required": admission.required_input_schema_json,
                    "optional": admission.optional_input_schema_json,
                    "output_types": admission.output_types,
                    "output_node": admission.output_node,
                    "path_input_names": admission.path_input_names,
                },
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")).hexdigest()
            for admission in resolved.values()
        }))
        canonical = {
            "workflow_id": spec.workflow_id,
            "template_fingerprint": spec.template_fingerprint,
            "catalog_fingerprint": spec.catalog_fingerprint,
            "task": spec.task,
            "nodes": canonical_nodes,
            "output_node_ids": sorted(declared_outputs),
            "package_fingerprints": package_fingerprints,
            "node_schema_fingerprints": node_schema_fingerprints,
            "managed_reference_fingerprint": (
                managed_references.fingerprint
                if managed_references is not None else None
            ),
        }
        try:
            encoded = json.dumps(
                canonical, ensure_ascii=False, allow_nan=False,
                separators=(",", ":"), sort_keys=True,
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_VALUE_INVALID") from exc
        if len(encoded) > _MAX_GRAPH_BYTES:
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_SIZE_LIMIT_EXCEEDED")
        fingerprint = hashlib.sha256(encoded).hexdigest()
        compiled_nodes = tuple(
            (
                node.node_id,
                node.class_type,
                tuple(sorted(compiled_inputs[node.node_id].items())),
            )
            for node in sorted(spec.nodes, key=lambda item: item.node_id)
        )
        return CompiledComfyUIWorkflow(
            workflow_id=spec.workflow_id,
            task=spec.task,
            fingerprint=fingerprint,
            package_fingerprints=package_fingerprints,
            output_node_ids=tuple(sorted(declared_outputs)),
            managed_reference_fingerprint=(
                managed_references.fingerprint
                if managed_references is not None else None
            ),
            _nodes=compiled_nodes,
        )

    @staticmethod
    def _verify_schema(
        descriptor: ComfyUINodeDescriptor,
        admission: ComfyUIAdmittedNode,
    ) -> None:
        if (
            descriptor.required_input_types != admission.required_input_types
            or descriptor.optional_input_types != admission.optional_input_types
            or descriptor.required_input_schema_json != admission.required_input_schema_json
            or descriptor.optional_input_schema_json != admission.optional_input_schema_json
            or descriptor.output_types != admission.output_types
            or descriptor.output_node is not admission.output_node
        ):
            raise ComfyUIWorkflowError("COMFYUI_NODE_SCHEMA_DRIFT")

    @staticmethod
    def _types_compatible(source_type: str, target_type: str) -> bool:
        return source_type == target_type or source_type == "*" or target_type == "*"

    @staticmethod
    def _validate_managed_path(value: Any) -> str:
        if (
            not isinstance(value, str)
            or not value
            or len(value) > _MAX_MANAGED_PATH
            or "\\" in value
            or "\x00" in value
            or ":" in value
            or value.startswith("/")
        ):
            raise ComfyUIWorkflowError("COMFYUI_MANAGED_REFERENCE_UNRESOLVED")
        path = PurePosixPath(value)
        if (
            path.is_absolute()
            or not path.parts
            or any(part in {"", ".", ".."} for part in path.parts)
        ):
            raise ComfyUIWorkflowError("COMFYUI_MANAGED_REFERENCE_UNRESOLVED")
        return path.as_posix()

    @staticmethod
    def _validate_literal(
        value: Any, expected_type: str, *, schema_json: str
    ) -> None:
        if isinstance(value, str):
            if (
                len(value) > _MAX_LITERAL_STRING
                or "\x00" in value
                or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", value.lstrip())
            ):
                raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LITERAL_INVALID")
        elif (
            value is None
            or type(value) in (bool, int)
            or (type(value) is float and math.isfinite(value))
        ):
            pass
        else:
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LITERAL_INVALID")

        valid_type = (
            (expected_type == "STRING" and isinstance(value, str))
            or (expected_type == "INT" and type(value) is int)
            or (
                expected_type == "FLOAT"
                and type(value) in (int, float)
                and math.isfinite(float(value))
            )
            or (expected_type == "BOOLEAN" and type(value) is bool)
            or (
                expected_type == "COMBO"
                and type(value) in (str, int)
            )
            or expected_type == "*"
        )
        if not valid_type:
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LITERAL_TYPE_MISMATCH")
        try:
            schema = json.loads(schema_json)
            config = schema["config"]
            combo_options = schema["combo_options"]
            if expected_type == "COMBO":
                if value not in combo_options:
                    raise ComfyUIWorkflowError(
                        "COMFYUI_WORKFLOW_LITERAL_VALUE_OUT_OF_RANGE"
                    )
            elif expected_type in {"INT", "FLOAT"}:
                if (
                    "min" in config and value < config["min"]
                ) or (
                    "max" in config and value > config["max"]
                ):
                    raise ComfyUIWorkflowError(
                        "COMFYUI_WORKFLOW_LITERAL_VALUE_OUT_OF_RANGE"
                    )
                if "step" in config:
                    step = Decimal(str(config["step"]))
                    base = Decimal(str(config.get("min", 0)))
                    offset = Decimal(str(value)) - base
                    if step <= 0 or offset % step != 0:
                        raise ComfyUIWorkflowError(
                            "COMFYUI_WORKFLOW_LITERAL_VALUE_OUT_OF_RANGE"
                        )
        except ComfyUIWorkflowError:
            raise
        except (InvalidOperation, ArithmeticError, TypeError, ValueError, KeyError):
            raise ComfyUIWorkflowError(
                "COMFYUI_WORKFLOW_LITERAL_SCHEMA_INVALID"
            ) from None

    @staticmethod
    def _validate_acyclic(nodes: tuple[ComfyUIWorkflowNode, ...]) -> None:
        indegree = {node.node_id: 0 for node in nodes}
        outgoing = {node.node_id: [] for node in nodes}
        for node in nodes:
            for value in node.inputs.values():
                if isinstance(value, ComfyUIOutputLink):
                    if value.node_id not in indegree:
                        raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_LINK_INVALID")
                    outgoing[value.node_id].append(node.node_id)
                    indegree[node.node_id] += 1
        ready = deque(node_id for node_id, degree in indegree.items() if degree == 0)
        visited = 0
        while ready:
            node_id = ready.popleft()
            visited += 1
            for target in outgoing[node_id]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    ready.append(target)
        if visited != len(nodes):
            raise ComfyUIWorkflowError("COMFYUI_WORKFLOW_CYCLE_REJECTED")
