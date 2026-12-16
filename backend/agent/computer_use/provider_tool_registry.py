"""Trusted, closed Provider Tool schema registry for ADR-080 CU-B.

The registry is populated only by trusted Backend composition. It validates
Tool names and arguments; it does not authorize Operations or dispatch Tools.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from agent.computer_use.provider_tool_contract import (
    PROVIDER_TOOL_SCHEMA_VERSION,
    ProviderToolCall,
    ProviderToolContractError,
)


MAX_TOOL_DEFINITIONS = 64
MAX_SCHEMA_BYTES = 16 * 1024
MAX_SCHEMA_DEPTH = 8
MAX_OBJECT_PROPERTIES = 64
MAX_ARRAY_ITEMS = 256
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
_SUPPORTED_TYPES = frozenset({"object", "array", "string", "integer", "number", "boolean"})
_SCHEMA_KEYS = frozenset({
    "type", "properties", "required", "additionalProperties", "enum",
    "minLength", "maxLength", "minimum", "maximum", "items",
    "minItems", "maxItems", "description",
})


class ProviderToolRegistryError(ValueError):
    """A trusted Tool definition or registry invariant is invalid."""


class ProviderToolNotRegistered(ProviderToolRegistryError):
    """The requested Provider Tool is not in the trusted closed registry."""


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError, UnicodeError, RecursionError) as exc:
        raise ProviderToolRegistryError("Tool schema must be bounded canonical JSON") from exc


def _validate_schema_node(schema: Any, *, depth: int = 0) -> None:
    if depth > MAX_SCHEMA_DEPTH or not isinstance(schema, Mapping):
        raise ProviderToolRegistryError("Tool schema nesting or node type is invalid")
    if set(schema) - _SCHEMA_KEYS:
        raise ProviderToolRegistryError("Tool schema contains unsupported keywords")
    schema_type = schema.get("type")
    if not isinstance(schema_type, str) or schema_type not in _SUPPORTED_TYPES:
        raise ProviderToolRegistryError("Tool schema type is unsupported")
    if "description" in schema and (
        not isinstance(schema["description"], str)
        or len(schema["description"]) > 256
    ):
        raise ProviderToolRegistryError("Tool schema description is invalid")
    if "enum" in schema:
        enum = schema["enum"]
        if not isinstance(enum, list) or not 1 <= len(enum) <= 64:
            raise ProviderToolRegistryError("Tool schema enum is invalid")
        try:
            encoded = [_canonical_json(item) for item in enum]
        except ProviderToolRegistryError as exc:
            raise ProviderToolRegistryError("Tool schema enum is invalid") from exc
        if len(set(encoded)) != len(encoded):
            raise ProviderToolRegistryError("Tool schema enum values must be unique")

    allowed_for_type = {
        "object": {"properties", "required", "additionalProperties"},
        "array": {"items", "minItems", "maxItems"},
        "string": {"minLength", "maxLength"},
        "integer": {"minimum", "maximum"},
        "number": {"minimum", "maximum"},
        "boolean": set(),
    }[schema_type]
    if set(schema) - {"type", "enum", "description"} - allowed_for_type:
        raise ProviderToolRegistryError("Tool schema keyword is not valid for its declared type")

    if schema_type == "object":
        properties = schema.get("properties")
        required = schema.get("required")
        if (
            not isinstance(properties, Mapping)
            or len(properties) > MAX_OBJECT_PROPERTIES
            or type(schema.get("additionalProperties")) is not bool
            or schema["additionalProperties"] is not False
            or not isinstance(required, list)
            or any(not isinstance(key, str) for key in required)
            or len(required) != len(set(required))
            or any(key not in properties for key in required)
        ):
            raise ProviderToolRegistryError(
                "Object schemas require bounded properties, explicit required fields and additionalProperties=false"
            )
        for key, child in properties.items():
            if not isinstance(key, str) or not key or len(key) > 128:
                raise ProviderToolRegistryError("Tool schema property name is invalid")
            _validate_schema_node(child, depth=depth + 1)
    elif schema_type == "array":
        if "items" not in schema:
            raise ProviderToolRegistryError("Array schema must define items")
        _validate_schema_node(schema["items"], depth=depth + 1)

    for key in ("minLength", "maxLength", "minItems", "maxItems"):
        if key in schema and (type(schema[key]) is not int or schema[key] < 0):
            raise ProviderToolRegistryError(f"Tool schema {key} must be a non-negative integer")
    if schema.get("minLength", 0) > schema.get("maxLength", 16_384):
        raise ProviderToolRegistryError("Tool schema string bounds are inverted")
    if schema.get("minItems", 0) > schema.get("maxItems", MAX_ARRAY_ITEMS):
        raise ProviderToolRegistryError("Tool schema array bounds are inverted")
    for key in ("minimum", "maximum"):
        if key in schema and (
            type(schema[key]) not in {int, float}
            or not math.isfinite(schema[key])
        ):
            raise ProviderToolRegistryError(f"Tool schema {key} must be finite")
    if schema.get("minimum", float("-inf")) > schema.get("maximum", float("inf")):
        raise ProviderToolRegistryError("Tool schema numeric bounds are inverted")


def _matches_type(value: Any, schema_type: str) -> bool:
    if schema_type == "object":
        return isinstance(value, Mapping)
    if schema_type == "array":
        return isinstance(value, list)
    if schema_type == "string":
        return isinstance(value, str)
    if schema_type == "integer":
        return type(value) is int
    if schema_type == "number":
        return type(value) in {int, float} and math.isfinite(value)
    if schema_type == "boolean":
        return type(value) is bool
    return False


def _validate_value(value: Any, schema: Mapping[str, Any], path: str = "arguments") -> None:
    schema_type = schema["type"]
    if not _matches_type(value, schema_type):
        raise ProviderToolContractError(f"{path} must be {schema_type}")
    if "enum" in schema and not any(value == candidate and type(value) is type(candidate) for candidate in schema["enum"]):
        raise ProviderToolContractError(f"{path} is not an allowed enum value")
    if schema_type == "object":
        properties = schema["properties"]
        if len(value) > MAX_OBJECT_PROPERTIES:
            raise ProviderToolContractError(f"{path} has too many properties")
        unknown = set(value) - set(properties)
        if unknown and schema["additionalProperties"] is False:
            raise ProviderToolContractError(f"{path} contains unknown properties")
        missing = set(schema["required"]) - set(value)
        if missing:
            raise ProviderToolContractError(f"{path} is missing required properties")
        for key, item in value.items():
            if key in properties:
                _validate_value(item, properties[key], f"{path}.{key}")
    elif schema_type == "array":
        if len(value) > schema.get("maxItems", MAX_ARRAY_ITEMS):
            raise ProviderToolContractError(f"{path} has too many items")
        if len(value) < schema.get("minItems", 0):
            raise ProviderToolContractError(f"{path} has too few items")
        for index, item in enumerate(value):
            _validate_value(item, schema["items"], f"{path}[{index}]")
    elif schema_type == "string":
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 16_384):
            raise ProviderToolContractError(f"{path} string length is outside its bounds")
    elif schema_type in {"integer", "number"}:
        if value < schema.get("minimum", float("-inf")) or value > schema.get("maximum", float("inf")):
            raise ProviderToolContractError(f"{path} number is outside its bounds")


@dataclass(frozen=True, slots=True)
class ProviderToolDefinition:
    """Immutable Tool schema created by trusted Backend code."""

    name: str
    description: str
    schema_version: str
    _input_schema_json: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not _TOOL_NAME.fullmatch(self.name):
            raise ProviderToolRegistryError("Tool name is invalid")
        if (
            not isinstance(self.description, str) or not self.description
            or self.description != self.description.strip() or len(self.description) > 256
        ):
            raise ProviderToolRegistryError("Tool description must be normalized bounded text")
        if self.schema_version != PROVIDER_TOOL_SCHEMA_VERSION:
            raise ProviderToolRegistryError("Unsupported Tool schema version")
        if not isinstance(self._input_schema_json, str):
            raise ProviderToolRegistryError("Tool schema must be canonical JSON text")
        try:
            schema = json.loads(self._input_schema_json)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ProviderToolRegistryError("Tool schema JSON is invalid") from exc
        _validate_schema_node(schema)
        if schema.get("type") != "object":
            raise ProviderToolRegistryError("Tool argument schema root must be an object")
        canonical = _canonical_json(schema)
        if (
            canonical != self._input_schema_json
            or len(canonical.encode("utf-8")) > MAX_SCHEMA_BYTES
        ):
            raise ProviderToolRegistryError("Tool schema must be canonical and bounded")

    @classmethod
    def from_trusted(
        cls,
        *,
        name: str,
        description: str,
        input_schema: Mapping[str, Any],
        schema_version: str = PROVIDER_TOOL_SCHEMA_VERSION,
    ) -> "ProviderToolDefinition":
        if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
            raise ProviderToolRegistryError("Tool name is invalid")
        if (
            not isinstance(description, str) or not description
            or description != description.strip() or len(description) > 256
        ):
            raise ProviderToolRegistryError("Tool description must be normalized bounded text")
        if schema_version != PROVIDER_TOOL_SCHEMA_VERSION:
            raise ProviderToolRegistryError("Unsupported Tool schema version")
        _validate_schema_node(input_schema)
        if input_schema.get("type") != "object":
            raise ProviderToolRegistryError("Tool argument schema root must be an object")
        encoded = _canonical_json(dict(input_schema))
        if len(encoded.encode("utf-8")) > MAX_SCHEMA_BYTES:
            raise ProviderToolRegistryError("Tool schema exceeds its byte limit")
        return cls(name, description, schema_version, encoded)

    @property
    def input_schema(self) -> dict[str, Any]:
        return json.loads(self._input_schema_json)


@dataclass(frozen=True, slots=True, init=False)
class ProviderToolSchemaRegistry:
    """Closed immutable registry; only trusted composition supplies definitions."""

    _definitions: Mapping[str, ProviderToolDefinition]

    def __init__(self, definitions: tuple[ProviderToolDefinition, ...] = ()) -> None:
        if not isinstance(definitions, tuple) or len(definitions) > MAX_TOOL_DEFINITIONS:
            raise ProviderToolRegistryError("Tool definitions must be a bounded immutable tuple")
        if any(not isinstance(item, ProviderToolDefinition) for item in definitions):
            raise ProviderToolRegistryError("Only trusted ProviderToolDefinition values may be registered")
        names = [item.name for item in definitions]
        if len(names) != len(set(names)):
            raise ProviderToolRegistryError("Tool names must be unique")
        object.__setattr__(
            self, "_definitions",
            MappingProxyType({item.name: item for item in definitions}),
        )

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._definitions))

    def resolve(self, name: str) -> ProviderToolDefinition:
        if not isinstance(name, str) or not _TOOL_NAME.fullmatch(name):
            raise ProviderToolNotRegistered("Provider Tool name is invalid or not registered")
        definition = self._definitions.get(name)
        if definition is None:
            raise ProviderToolNotRegistered(f"Provider Tool is not registered: {name}")
        return definition

    def advertised_tools(self) -> tuple[dict[str, Any], ...]:
        """Return defensive provider-facing descriptions, never executable authority."""
        return tuple({
            "name": item.name,
            "description": item.description,
            "schema_version": item.schema_version,
            "input_schema": item.input_schema,
        } for item in (self._definitions[name] for name in sorted(self._definitions)))

    def validate_call(self, call: ProviderToolCall) -> ProviderToolCall:
        if not isinstance(call, ProviderToolCall):
            raise TypeError("call must be a validated ProviderToolCall")
        definition = self.resolve(call.tool_name)
        if call.to_dict()["schema_version"] != definition.schema_version:
            raise ProviderToolContractError("Tool Call and Tool definition schema versions differ")
        _validate_value(call.to_dict()["arguments"], definition.input_schema)
        return call
