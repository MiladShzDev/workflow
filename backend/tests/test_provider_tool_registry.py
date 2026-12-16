from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_contract import ProviderToolCall, ProviderToolContractError
from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolNotRegistered,
    ProviderToolRegistryError,
    ProviderToolSchemaRegistry,
)


def object_schema(properties, required=()):
    return {
        "type": "object",
        "properties": properties,
        "required": list(required),
        "additionalProperties": False,
    }


class ProviderToolSchemaRegistryTests(unittest.TestCase):
    def setUp(self):
        self.definition = ProviderToolDefinition.from_trusted(
            name="inspect_workspace",
            description="Inspect bounded workspace metadata",
            input_schema=object_schema({
                "path": {"type": "string", "minLength": 1, "maxLength": 128},
                "include_hidden": {"type": "boolean"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
            }, required=("path",)),
        )
        self.registry = ProviderToolSchemaRegistry((self.definition,))

    def call(self, *, name="inspect_workspace", arguments=None):
        return ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": name,
            "arguments": {"path": "src"} if arguments is None else arguments,
            "idempotency_key": "call-1",
        })

    def test_registry_is_closed_and_names_are_deterministic(self):
        self.assertEqual(self.registry.names, ("inspect_workspace",))
        with self.assertRaises(ProviderToolNotRegistered):
            self.registry.resolve("execute_shell")

    def test_unregistered_call_is_rejected(self):
        with self.assertRaises(ProviderToolNotRegistered):
            self.registry.validate_call(self.call(name="run_workspace_tests"))

    def test_valid_call_passes_exact_schema(self):
        call = self.call(arguments={"path": "src", "include_hidden": False, "limit": 25})
        self.assertIs(self.registry.validate_call(call), call)

    def test_unknown_properties_and_missing_required_fields_are_rejected(self):
        for arguments in ({"path": "src", "extra": True}, {}, {"path": "src", "limit": True}):
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(self.call(arguments=arguments))

    def test_type_and_bounds_are_enforced_without_bool_integer_coercion(self):
        invalid = (
            {"path": "src", "limit": True},
            {"path": "src", "limit": 0},
            {"path": "src", "limit": 101},
            {"path": "src", "include_hidden": 1},
            {"path": ""},
        )
        for arguments in invalid:
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(self.call(arguments=arguments))

    def test_nested_array_and_enum_schema_are_validated(self):
        definition = ProviderToolDefinition.from_trusted(
            name="select_mode",
            description="Select a bounded mode",
            input_schema=object_schema({
                "mode": {"type": "string", "enum": ["safe", "read_only"]},
                "ids": {
                    "type": "array", "minItems": 1, "maxItems": 2,
                    "items": {"type": "string", "minLength": 1},
                },
            }, required=("mode", "ids")),
        )
        registry = ProviderToolSchemaRegistry((definition,))
        valid = self.call(name="select_mode", arguments={"mode": "safe", "ids": ["one"]})
        self.assertIs(registry.validate_call(valid), valid)
        invalid = self.call(name="select_mode", arguments={"mode": "unsafe", "ids": ["one"]})
        with self.assertRaises(ProviderToolContractError):
            registry.validate_call(invalid)

    def test_definition_rejects_unsafe_or_unsupported_schemas(self):
        invalid_schemas = (
            {"type": "object", "properties": {}, "required": []},
            object_schema({"path": {"type": "string", "pattern": ".*"}}),
            object_schema({"path": {"type": "string"}}, required=("missing",)),
            object_schema({"path": {"type": "string"}}, required=("path",)) | {"additionalProperties": True},
        )
        for schema in invalid_schemas:
            with self.subTest(schema=schema), self.assertRaises(ProviderToolRegistryError):
                ProviderToolDefinition.from_trusted(
                    name="inspect_workspace", description="Inspect", input_schema=schema,
                )

    def test_malformed_schema_types_and_keyword_misuse_fail_closed(self):
        invalid_schemas = (
            {"type": [], "properties": {}, "required": [], "additionalProperties": False},
            {"type": "object", "properties": {}, "required": [[]], "additionalProperties": False},
            object_schema({"path": {"type": "string", "minimum": 1}}),
        )
        for schema in invalid_schemas:
            with self.subTest(schema=schema), self.assertRaises(ProviderToolRegistryError):
                ProviderToolDefinition.from_trusted(
                    name="inspect_workspace", description="Inspect", input_schema=schema,
                )

    def test_definition_direct_construction_cannot_bypass_schema_validation(self):
        with self.assertRaises(ProviderToolRegistryError):
            ProviderToolDefinition(
                name="inspect_workspace",
                description="Inspect",
                schema_version="1.0",
                _input_schema_json='{"type":"object","properties":{},"required":[]}',
            )

    def test_registry_rejects_mutable_or_duplicate_registration_sets(self):
        with self.assertRaises(ProviderToolRegistryError):
            ProviderToolSchemaRegistry([self.definition])
        with self.assertRaises(ProviderToolRegistryError):
            ProviderToolSchemaRegistry((self.definition, self.definition))

    def test_registry_mapping_cannot_be_replaced_after_construction(self):
        with self.assertRaises(AttributeError):
            self.registry._definitions = {}

    def test_advertised_schema_is_a_defensive_copy(self):
        advertised = self.registry.advertised_tools()
        advertised[0]["input_schema"]["properties"]["path"]["maxLength"] = 1
        self.assertEqual(
            self.registry.advertised_tools()[0]["input_schema"]["properties"]["path"]["maxLength"],
            128,
        )

    def test_provider_call_envelope_is_not_execution_authority(self):
        call = self.call()
        self.assertIs(self.registry.validate_call(call), call)
        self.assertNotIn("dispatch", dir(self.registry))
        self.assertNotIn("execute", dir(self.registry))


if __name__ == "__main__":
    unittest.main()
