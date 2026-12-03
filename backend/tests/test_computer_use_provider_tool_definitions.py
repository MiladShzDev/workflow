from __future__ import annotations

import unittest

from agent.computer_use.provider_tool_contract import (
    ProviderToolCall,
    ProviderToolContractError,
)
from agent.computer_use.provider_tool_definitions import (
    build_computer_use_tool_registry,
    validate_reviewed_operation_proposal,
)


def _proposal():
    return {
        "intent": {
            "goal": "Open the editor",
            "success_conditions": ["The editor is running"],
        },
        "scope": {
            "application_targets": ["com.example.editor"],
            "allowed_paths": [],
            "allowed_effects": ["application.launch"],
            "allowed_action_types": ["LAUNCH_APPLICATION"],
            "max_action_count": 1,
            "deadline_seconds": 60,
        },
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }


def _call(proposal):
    return ProviderToolCall.from_untrusted({
        "schema_version": "1.0",
        "session_id": "a" * 32,
        "iteration_id": "b" * 32,
        "provider_interaction_id": "c" * 32,
        "tool_call_id": "d" * 32,
        "tool_name": "propose_operation",
        "arguments": {"proposal": proposal},
        "idempotency_key": "tc:reviewed-schema",
    })


class ReviewedComputerUseToolDefinitionTests(unittest.TestCase):
    def setUp(self):
        self.registry = build_computer_use_tool_registry(
            include_workspace_tools=True,
            include_workspace_tests=True,
        )

    def test_workspace_execution_tool_requires_only_approved_operation_identity(self):
        self.assertEqual(
            self.registry.names,
            (
                "execute_workspace_action",
                "inspect_workspace",
                "observe_application",
                "propose_operation",
                "propose_workspace_changes",
                "read_workspace_file",
                "run_workspace_tests",
            ),
        )
        execution_call = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "execute_workspace_action",
            "arguments": {
                "operation_id": "e" * 32,
                "operation_digest": "f" * 64,
            },
            "idempotency_key": "tc:approved-workspace-action",
        })
        self.assertIs(self.registry.validate_call(execution_call), execution_call)
        for arguments in (
            {"operation_id": "e" * 32, "operation_digest": "f" * 64, "actions": []},
            {"operation_id": "e" * 32},
            {"operation_id": "../outside", "operation_digest": "f" * 64},
        ):
            invalid_call = ProviderToolCall.from_untrusted({
                "schema_version": "1.0",
                "session_id": "a" * 32,
                "iteration_id": "b" * 32,
                "provider_interaction_id": "c" * 32,
                "tool_call_id": "d" * 32,
                "tool_name": "execute_workspace_action",
                "arguments": arguments,
                "idempotency_key": "tc:invalid-workspace-action",
            })
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(invalid_call)
        self.assertEqual(
            self.registry.resolve("propose_operation").description,
            "Submit one bounded application launch/focus proposal for explicit user approval. This does not execute the Action.",
        )

    def test_default_registry_is_fail_closed_to_application_tools(self):
        registry = build_computer_use_tool_registry()
        self.assertEqual(
            registry.names,
            ("observe_application", "propose_operation"),
        )

    def test_application_task_registry_excludes_all_workspace_tools(self):
        registry = build_computer_use_tool_registry(
            include_workspace_tools=False,
            include_workspace_tests=False,
        )
        self.assertEqual(
            registry.names,
            ("observe_application", "propose_operation"),
        )
        with self.assertRaises(ValueError):
            build_computer_use_tool_registry(
                include_workspace_tools=False,
                include_workspace_tests=True,
            )

    def test_observation_tool_accepts_only_one_application_target(self):
        valid = ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "observe_application",
            "arguments": {"application_id": "com.apple.TextEdit"},
            "idempotency_key": "tc:observe-application",
        })
        self.assertIs(self.registry.validate_call(valid), valid)
        for arguments in (
            {},
            {"application_id": "com.apple.TextEdit", "window_id": "provider-selected"},
            {"application_id": ""},
        ):
            invalid = ProviderToolCall.from_untrusted({
                "schema_version": "1.0",
                "session_id": "a" * 32,
                "iteration_id": "b" * 32,
                "provider_interaction_id": "c" * 32,
                "tool_call_id": "d" * 32,
                "tool_name": "observe_application",
                "arguments": arguments,
                "idempotency_key": "tc:invalid-observation",
            })
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(invalid)

    def test_minimal_launch_proposal_passes_closed_schema(self):
        call = _call(_proposal())
        self.assertIs(self.registry.validate_call(call), call)

    def test_workspace_paths_content_visual_capture_and_remote_disclosure_are_excluded(self):
        mutations = []
        proposal = _proposal()
        proposal["scope"]["allowed_paths"] = ["../../outside"]
        mutations.append(proposal)
        proposal = _proposal()
        proposal["content_bindings"] = [{"text": "secret"}]
        mutations.append(proposal)
        proposal = _proposal()
        proposal["visual_observation"]["local_capture_allowed"] = True
        mutations.append(proposal)
        proposal = _proposal()
        proposal["visual_observation"]["remote_provider_disclosure_allowed"] = True
        mutations.append(proposal)
        for proposal in mutations:
            with self.subTest(proposal=proposal), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(_call(proposal))

    def test_interactive_and_arbitrary_actions_are_not_advertised(self):
        for action in ("CLICK", "TYPE_TEXT", "DELETE_FILE", "RUN_COMMAND"):
            proposal = _proposal()
            proposal["scope"]["allowed_action_types"] = [action]
            with self.subTest(action=action), self.assertRaises(ProviderToolContractError):
                self.registry.validate_call(_call(proposal))

    def test_action_effect_pairing_is_enforced_by_trusted_consumer_policy(self):
        proposal = _proposal()
        proposal["scope"]["allowed_effects"] = ["application.focus"]
        with self.assertRaises(ValueError):
            validate_reviewed_operation_proposal(proposal)
        proposal = _proposal()
        proposal["scope"]["allowed_action_types"] = ["FOCUS_APPLICATION"]
        proposal["scope"]["allowed_effects"] = ["application.focus"]
        validate_reviewed_operation_proposal(proposal)

    def test_multi_application_and_unknown_proposal_fields_are_rejected(self):
        proposal = _proposal()
        proposal["scope"]["application_targets"].append("com.example.other")
        with self.assertRaises(ProviderToolContractError):
            self.registry.validate_call(_call(proposal))
        proposal = _proposal()
        proposal["provider_approval"] = True
        with self.assertRaises(ProviderToolContractError):
            self.registry.validate_call(_call(proposal))


if __name__ == "__main__":
    unittest.main()


class WorkspaceProposalToolSchemaTests(unittest.TestCase):
    @staticmethod
    def _workspace_test_call(arguments):
        return ProviderToolCall.from_untrusted({
            "schema_version": "1.0",
            "session_id": "a" * 32,
            "iteration_id": "b" * 32,
            "provider_interaction_id": "c" * 32,
            "tool_call_id": "d" * 32,
            "tool_name": "run_workspace_tests",
            "arguments": arguments,
            "idempotency_key": "workspace-test-tool:case",
        })

    def test_all_five_workspace_tools_are_registered(self):
        registry = build_computer_use_tool_registry(
            include_workspace_tools=True,
            include_workspace_tests=True,
        )
        for name in (
            "inspect_workspace", "read_workspace_file", "propose_workspace_changes",
            "execute_workspace_action", "run_workspace_tests",
        ):
            self.assertIn(name, registry.names)

    def test_workspace_test_tool_is_omitted_without_a_trusted_runtime(self):
        registry = build_computer_use_tool_registry(
            include_workspace_tools=True,
            include_workspace_tests=False,
        )
        self.assertNotIn("run_workspace_tests", registry.names)
        self.assertIn("inspect_workspace", registry.names)
        self.assertIn("propose_workspace_changes", registry.names)

    def test_workspace_test_registry_capability_flag_must_be_boolean(self):
        with self.assertRaises(TypeError):
            build_computer_use_tool_registry(include_workspace_tests=1)

    def test_workspace_test_tool_accepts_only_target_timeout_and_operation_identity(self):
        registry = build_computer_use_tool_registry(
            include_workspace_tools=True,
            include_workspace_tests=True,
        )
        proposal = self._workspace_test_call({
            "target": "tests/test_workspace.py",
            "timeout_seconds": 60,
        })
        self.assertIs(registry.validate_call(proposal), proposal)
        execution = self._workspace_test_call({
            "target": "tests/test_workspace.py",
            "timeout_seconds": 60,
            "operation_id": "e" * 32,
            "operation_digest": "f" * 64,
        })
        self.assertIs(registry.validate_call(execution), execution)
        for arguments in (
            {
                "target": "tests/test_workspace.py",
                "timeout_seconds": 60,
                "executable": "sh",
            },
        ):
            invalid = self._workspace_test_call(arguments)
            with self.subTest(arguments=arguments), self.assertRaises(ProviderToolContractError):
                registry.validate_call(invalid)
