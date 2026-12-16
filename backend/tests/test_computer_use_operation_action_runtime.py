from __future__ import annotations

import unittest
from unittest.mock import Mock

from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.action_descriptor_builder import _target_binding_ref
from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ActionDescriptorCatalogue,
    ActionDescriptorSpec,
    TargetBindingStrategy,
    TargetBindingStrategyRegistry,
)
from agent.computer_use.models import ComputerUseAction
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.operation_action_runtime import (
    OperationActionRuntimeBinding,
    OperationActionRuntimeRegistry,
)


class OperationActionRuntimeRegistryTests(unittest.TestCase):
    def _binding(self, **changes):
        values = {
            "adapter_operation": "document.insert",
            "verifier_source": "document.postcondition.v1",
            "adapter_id": "trusted.document.adapter",
            "capabilities": frozenset({"document.write"}),
            "risk_classes": frozenset({"medium"}),
            "max_timeout_seconds": 20,
            "supports_cancellation": True,
            "authorize": lambda *args: True,
            "revalidate_target": lambda *args: True,
            "dispatch": lambda request: object(),
            "verify": lambda request: object(),
        }
        values.update(changes)
        return OperationActionRuntimeBinding(**values)

    def _spec(self, **changes):
        values = {
            "action_type": "INSERT_DOCUMENT",
            "effect": "document.insert",
            "parameter_keys": frozenset({"document"}),
            "target_kind": "document",
            "target_parameter": "document",
            "intent_guard": "document_insert_intent",
            "postcondition_id": "document_contains_content",
            "verifier_source": "document.postcondition.v1",
            "target_binding_strategy": "workspace_path_v1",
            "target_scope_field": "allowed_paths",
            "scope_identity_field": "path",
            "adapter_operation": "document.insert",
            "required_capabilities": ("document.write",),
            "risk_class": "medium",
            "cancellation_required": True,
            "max_timeout_seconds": 15,
        }
        values.update(changes)
        return ActionDescriptorSpec(**values)

    def test_type_text_runtime_dispatch_requires_trusted_operation_context(self):
        self.assertIsNone(DEFAULT_ACTION_DESCRIPTOR_CATALOGUE.get("TYPE_TEXT"))
        spec = self._spec(
            "action_type": "TYPE_TEXT",
            "effect": "ui.type_text",
            "parameter_keys": frozenset({
                "observation_ref", "application_id", "window_id", "element_id",
            }),
            "target_kind": "semantic_element",
            "target_parameter": "application_id",
            "intent_guard": "approved_operation_text",
            "postcondition_id": "target_contains_approved_text",
            "verifier_source": "trusted_ax_value_postcondition",
            "target_binding_strategy": "application_target_v1",
            "target_scope_field": "application_targets",
            "scope_identity_field": "application",
            "adapter_operation": "type_text_semantic",
            "required_capabilities": ("ui.native.input",),
            "risk_class": "medium",
            "max_timeout_seconds": 15,
        )
        catalogue = ActionDescriptorCatalogue({"TYPE_TEXT": spec})
        engine = Mock()
        engine.operation_capabilities = ("ui.native.input",)
        engine.operation_risk_classes = ("medium",)
        engine.supports_cancellation = True
        engine.adapter_id = "trusted.macos.native-input"
        engine.validate_request.return_value = None
        engine.validate_proposal_request.return_value = None
        action_executor = Mock()
        action_executor.execute.return_value = ActionResult(True, "dispatched")
        verifier = Mock()
        verifier.verify.return_value = object()
        registry = OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor,
            engine=engine,
            verifier=verifier,
            catalogue=catalogue,
        )
        binding = registry.resolve(spec)
        self.assertIsNotNone(binding)
        request = ActionRequest(
            "computer_use",
            {"action":  ComputerUseAction.TYPE_TEXT.value, "parameters":  {}},
        )
        denied = binding.dispatch(request)
        self.assertFalse(denied.success)
        action_executor.execute.assert_not_called()

        request.trusted_context = OperationActionTrustedContext(
            operation_id="o" * 32,
            action_id="a" * 32,
            request_id="r",
            conversation_id="c" * 32,
            operation_record={},
            request_state={},
            approved_text="approved",
        )
        allowed = binding.dispatch(request)
        self.assertTrue(allowed.success)
        action_executor.execute.assert_called_once_with(request)

    def test_candidate_native_actions_require_separately_declared_native_runtime(self):
        from agent.computer_use.action_descriptor_catalogue import (
            BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )

        click_spec = BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE.get("CLICK")
        engine = Mock()
        engine.operation_capabilities = ("ui.application.control",)
        engine.operation_risk_classes = ("low",)
        engine.supports_cancellation = True
        engine.adapter_id = "macos.accessibility"
        engine.validate_request.return_value = "Computer-use action is not allowed"
        engine.validate_proposal_request.return_value = "Computer-use action is not allowed"
        action_executor = Mock()
        verifier = Mock()

        without_native = OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor,
            engine=engine,
            verifier=verifier,
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertIsNone(without_native.resolve(click_spec))

        native_input = Mock()
        native_input.operation_capabilities = ("ui.native.input",)
        native_input.operation_risk_classes = ("medium",)
        native_input.click_for_operation = Mock()
        native_input.press_key_for_operation = Mock()
        native_input.type_text_for_operation = Mock()
        with_native = OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor,
            engine=engine,
            verifier=verifier,
            native_input=native_input,
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        binding = with_native.resolve(click_spec)
        self.assertIsNotNone(binding)
        # A complete runtime binding does not override the independent Engine
        # policy decision; candidate Actions remain denied until policy changes.
        self.assertFalse(binding.authorize(click_spec, {}, {}, {}))
        action_executor.execute.assert_not_called()

    def test_visual_click_runtime_requires_its_dedicated_native_dispatch_method(self):
        from agent.computer_use.action_descriptor_catalogue import (
            BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )

        spec = BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE.get("CLICK")
        engine = Mock()
        engine.operation_capabilities = ("ui.application.control",)
        engine.operation_risk_classes = ("low",)
        engine.supports_cancellation = True
        engine.adapter_id = "macos.accessibility"
        engine.validate_request.return_value = None
        engine.validate_proposal_request.return_value = None
        action_executor = Mock()
        verifier = Mock()
        native_input = Mock()
        native_input.operation_capabilities = ("ui.native.input",)
        native_input.operation_risk_classes = ("medium",)
        native_input.click_for_operation = Mock()
        native_input.press_key_for_operation = Mock()
        native_input.type_text_for_operation = Mock()
        native_input.click_visual_for_operation = None

        without_visual_dispatch = OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor, engine=engine, verifier=verifier,
            native_input=native_input,
            catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertIsNone(without_visual_dispatch.resolve(spec))

        native_input.click_visual_for_operation = Mock()
        with_visual_dispatch = OperationActionRuntimeRegistry.from_trusted_dependencies(
            action_executor=action_executor, engine=engine, verifier=verifier,
            native_input=native_input,
            catalogue=BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        self.assertIsNotNone(with_visual_dispatch.resolve(spec))

    def test_backend_can_register_a_future_action_without_core_action_switch(self):
        spec = self._spec()
        catalogue = ActionDescriptorCatalogue({spec.action_type: spec})
        self.assertEqual(catalogue.action_types(), frozenset({"INSERT_DOCUMENT"}))
        self.assertIs(catalogue.get("INSERT_DOCUMENT"), spec)
        registry = OperationActionRuntimeRegistry((self._binding(),))
        self.assertIs(registry.resolve(spec), registry._bindings[("document.insert", "document.postcondition.v1")])

    def test_missing_capability_risk_or_cancellation_fails_closed(self):
        spec = self._spec()
        self.assertIsNone(OperationActionRuntimeRegistry((
            self._binding(capabilities=frozenset({"document.read"})),
        )).resolve(spec))
        self.assertIsNone(OperationActionRuntimeRegistry((
            self._binding(risk_classes=frozenset({"low"})),
        )).resolve(spec))
        self.assertIsNone(OperationActionRuntimeRegistry((
            self._binding(supports_cancellation=False),
        )).resolve(spec))

    def test_adapter_and_verifier_bindings_must_match_exact_spec(self):
        spec = self._spec()
        self.assertIsNone(OperationActionRuntimeRegistry((
            self._binding(verifier_source="other.verifier"),
        )).resolve(spec))
        self.assertIsNone(OperationActionRuntimeRegistry((
            self._binding(adapter_operation="other.operation"),
        )).resolve(spec))

    def test_duplicate_adapter_operation_is_rejected(self):
        with self.assertRaises(ValueError):
            OperationActionRuntimeRegistry((self._binding(), self._binding()))

    def test_custom_target_strategy_uses_generic_operation_bound_reference(self):
        target = {"document_id":  "doc-123"}
        first = _target_binding_ref("a" * 32, "INSERT_DOCUMENT", "document_ref_v1", target)
        second = _target_binding_ref("a" * 32, "INSERT_DOCUMENT", "document_ref_v1", target)
        changed = _target_binding_ref(
            "a" * 32, "INSERT_DOCUMENT", "document_ref_v1", {"document_id":  "doc-456"}
        )
        self.assertTrue(first.startswith("operation-target:v1:"))
        self.assertEqual(first, second)
        self.assertNotEqual(first, changed)

    def test_target_binding_strategies_are_injectable_and_fail_closed(self):
        strategies = TargetBindingStrategyRegistry({
            "document_ref_v1": TargetBindingStrategy(
                lambda value: isinstance(value, dict) and set(value) == {"document_id"},
                lambda value: value.get("document_id") if isinstance(value, dict) else None,
            )
        })
        target = {"document_id":  "doc-123"}
        self.assertTrue(strategies.validate("document_ref_v1", target))
        self.assertEqual(strategies.scope_identity("document_ref_v1", target), "doc-123")
        self.assertFalse(strategies.validate("unknown", target))


if __name__ == "__main__": 
    unittest.main()
