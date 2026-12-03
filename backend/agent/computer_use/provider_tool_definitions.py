"""Reviewed ADR-080 Provider Tool schemas for the trusted dispatch slice.

The Registry exposes a request-scoped read-only AX observation and the pending
application Operation proposal. Workspace Tools are available only to explicitly
separate CU-F compositions; the canonical Computer Use Task runtime excludes them.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from agent.computer_use.provider_tool_registry import (
    ProviderToolDefinition,
    ProviderToolSchemaRegistry,
)


def build_computer_use_tool_registry(
    *,
    include_workspace_tools: bool = False,
    include_workspace_tests: bool = False,
) -> ProviderToolSchemaRegistry:
    """Build the immutable Tool allowlist from trusted Backend capabilities."""
    if type(include_workspace_tools) is not bool:
        raise TypeError("include_workspace_tools must be a boolean")
    if type(include_workspace_tests) is not bool:
        raise TypeError("include_workspace_tests must be a boolean")
    if include_workspace_tests and not include_workspace_tools:
        raise ValueError("Workspace test Tools require Workspace Tools to be included")
    text = {"type": "string", "minLength": 1, "maxLength": 512}
    bounded_strings = {
        "type": "array",
        "items": text,
        "minItems": 1,
        "maxItems": 16,
    }
    proposal_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["intent", "scope", "content_bindings", "visual_observation"],
        "properties": {
            "intent": {
                "type": "object",
                "additionalProperties": False,
                "required": ["goal", "success_conditions"],
                "properties": {
                    "goal": {"type": "string", "minLength": 1, "maxLength": 1024},
                    "success_conditions": bounded_strings,
                },
            },
            "scope": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "application_targets", "allowed_paths", "allowed_effects",
                    "allowed_action_types", "max_action_count", "deadline_seconds",
                ],
                "properties": {
                    "application_targets": {
                        "type": "array",
                        "items": {"type": "string", "minLength": 1, "maxLength": 256},
                        "minItems": 1,
                        "maxItems": 1,
                    },
                    "allowed_paths": {
                        "type": "array",
                        "items": {"type": "string", "maxLength": 512},
                        "maxItems": 0,
                    },
                    "allowed_effects": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["application.launch", "application.focus"],
                        },
                        "minItems": 1,
                        "maxItems": 1,
                    },
                    "allowed_action_types": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": ["LAUNCH_APPLICATION", "FOCUS_APPLICATION"],
                        },
                        "minItems": 1,
                        "maxItems": 1,
                    },
                    "max_action_count": {
                        "type": "integer", "minimum": 1, "maximum": 1,
                    },
                    "deadline_seconds": {
                        "type": "integer", "minimum": 1, "maximum": 300,
                    },
                },
            },
            "content_bindings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": [
                        "content_id", "media_type", "encoding", "byte_length",
                        "sha256", "binding_mode",
                    ],
                    "properties": {
                        "content_id": text,
                        "media_type": text,
                        "encoding": text,
                        "byte_length": {"type": "integer", "minimum": 0, "maximum": 0},
                        "sha256": {"type": "string", "minLength": 64, "maxLength": 64},
                        "binding_mode": {
                            "type": "string", "enum": ["exact"],
                        },
                    },
                },
                "maxItems": 0,
            },
            "visual_observation": {
                "type": "object",
                "additionalProperties": False,
                "required": ["local_capture_allowed", "remote_provider_disclosure_allowed"],
                "properties": {
                    "local_capture_allowed": {"type": "boolean", "enum": [False]},
                    "remote_provider_disclosure_allowed": {"type": "boolean", "enum": [False]},
                },
            },
        },
    }
    observe_definition = ProviderToolDefinition.from_trusted(
        name="observe_application",
        description=(
            "Read one fresh, bounded Accessibility snapshot from the exact application "
            "declared in the user's Backend-admitted Task. Use the canonical macOS bundle "
            "identifier: TextEdit=com.apple.TextEdit, Calculator=com.apple.calculator, "
            "Finder=com.apple.finder, Safari=com.apple.Safari, "
            "Visual Studio Code=com.microsoft.VSCode. Do not select another target. "
            "If the Task manifest declares required_tool=observe_application, call this "
            "Tool successfully before declaring completion. Focus-only Tasks do not "
            "authorize reading application content. Read-only; does not capture "
            "screenshots, execute Actions, or grant approval."
        ),
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["application_id"],
            "properties": {
                "application_id": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 256,
                },
            },
        },
    )
    definition = ProviderToolDefinition.from_trusted(
        name="propose_operation",
        description=(
            "Submit one bounded application launch/focus proposal for explicit "
            "user approval. This does not execute the Action."
        ),
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["proposal"],
            "properties": {"proposal": proposal_schema},
        },
    )
    path_schema = {"type": "string", "minLength": 1, "maxLength": 512}
    inspect_definition = ProviderToolDefinition.from_trusted(
        name="inspect_workspace",
        description="Inspect one bounded Workspace directory through the trusted Local Agent; read-only.",
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["path"],
            "properties": {"path": path_schema},
        },
    )
    read_definition = ProviderToolDefinition.from_trusted(
        name="read_workspace_file",
        description="Read one bounded UTF-8 Workspace file through the trusted Local Agent; read-only.",
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["path"],
            "properties": {"path": path_schema},
        },
    )
    workspace_proposal = ProviderToolDefinition.from_trusted(
        name="propose_workspace_changes",
        description="Create a bounded immutable Workspace change proposal for separate explicit user approval; does not change files.",
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["intent", "actions", "deadline_seconds"],
            "properties": {
                "intent": {"type": "string", "minLength": 1, "maxLength": 1024},
                "deadline_seconds": {"type": "integer", "minimum": 1, "maximum": 300},
                "actions": {
                    "type": "array", "minItems": 1, "maxItems": 8,
                    "items": {
                        "type": "object", "additionalProperties": False,
                        "required": ["name", "parameters"],
                        "properties": {
                            "name": {"type": "string", "enum": [
                                "create_file", "write_file", "delete_file", "move_file", "create_directory",
                            ]},
                            "parameters": {
                                "type": "object", "additionalProperties": False, "required": [],
                                "properties": {
                                    "path": path_schema,
                                    "content": {"type": "string", "maxLength": 65536},
                                    "expected_prior_sha256": {"type": "string", "minLength": 64, "maxLength": 64},
                                    "source": path_schema, "destination": path_schema,
                                },
                            },
                        },
                    },
                },
            },
        },
    )
    execute_workspace_action = ProviderToolDefinition.from_trusted(
        name="execute_workspace_action",
        description="Execute only the exact previously approved Workspace Operation; no Action payload is accepted.",
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["operation_id", "operation_digest"],
            "properties": {
                "operation_id": {"type": "string", "minLength": 32, "maxLength": 32},
                "operation_digest": {"type": "string", "minLength": 64, "maxLength": 64},
            },
        },
    )
    workspace_tests = ProviderToolDefinition.from_trusted(
        name="run_workspace_tests",
        description=(
            "Propose one bounded Python pytest file for separate explicit Workspace approval. "
            "After approval, resubmit the same target and timeout with the exact operation_id "
            "and operation_digest; Backend uses only its fixed Python/pytest command profile."
        ),
        input_schema={
            "type": "object",
            "additionalProperties": False,
            "required": ["target", "timeout_seconds"],
            "properties": {
                "target": path_schema,
                "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 300},
                "operation_id": {"type": "string", "minLength": 32, "maxLength": 32},
                "operation_digest": {"type": "string", "minLength": 64, "maxLength": 64},
            },
        },
    )
    definitions = (observe_definition, definition)
    if include_workspace_tools:
        definitions += (
            inspect_definition,
            read_definition,
            workspace_proposal,
            execute_workspace_action,
        )
        if include_workspace_tests:
            definitions += (workspace_tests,)
    return ProviderToolSchemaRegistry(definitions)


def validate_reviewed_operation_proposal(proposal: Mapping[str, Any]) -> None:
    """Enforce the cross-field Action/effect pairing not expressible in the schema."""
    if not isinstance(proposal, Mapping):
        raise TypeError("Operation proposal must be an object")
    scope = proposal.get("scope")
    if not isinstance(scope, Mapping):
        raise TypeError("Operation proposal scope must be an object")
    actions = scope.get("allowed_action_types")
    effects = scope.get("allowed_effects")
    expected = {
        "LAUNCH_APPLICATION": "application.launch",
        "FOCUS_APPLICATION": "application.focus",
    }
    if (
        not isinstance(actions, list)
        or len(actions) != 1
        or not isinstance(effects, list)
        or len(effects) != 1
        or expected.get(actions[0]) != effects[0]
    ):
        raise ValueError("Operation Action type and effect must match the reviewed allowlist")
