from __future__ import annotations

import unittest

from agent.computer_use.action_descriptor_catalogue import (
    ActionDescriptorCatalogue,
    ActionDescriptorSpec,
    TargetBindingStrategy,
    TargetBindingStrategyRegistry,
)
from agent.computer_use.operation_action_runtime import (
    OperationActionRuntimeBinding,
    OperationActionRuntimeRegistry,
)
from agent.computer_use.action_descriptor_builder import _target_binding_ref


class OperationActionRuntimeRegistryTests(unittest.TestCase):
    def _binding(self, **changes):
        values = dict(
            adapter_operation="document.insert",
            verifier_source="document.postcondition.v1",
            adapter_id="trusted.document.adapter",
            capabilities=frozenset({"document.write"}),
            risk_classes=frozenset({"medium"}),
            max_timeout_seconds=20,
            supports_cancellation=True,
            authorize=lambda *args: True,
            revalidate_target=lambda *args: True,
            dispatch=lambda request: object(),
            verify=lambda request: object(),
        )
        values.update(changes)
        return OperationActionRuntimeBinding(**values)

    def _spec(self, **changes):
        values = dict(
            action_type="INSERT_DOCUMENT",
            effect="document.insert",
            parameter_keys=frozenset({"document"}),
            target_kind="document",
            target_parameter="document",
            intent_guard="document_insert_intent",
            postcondition_id="document_contains_content",
            verifier_source="document.postcondition.v1",
            target_binding_strategy="workspace_path_v1",
            target_scope_field="allowed_paths",
            scope_identity_field="path",
            adapter_operation="document.insert",
            required_capabilities=("document.write",),
            risk_class="medium",
            cancellation_required=True,
            max_timeout_seconds=15,
        )
        values.update(changes)
        return ActionDescriptorSpec(**values)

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
        target = {"document_id": "doc-123"}
        first = _target_binding_ref("a" * 32, "INSERT_DOCUMENT", "document_ref_v1", target)
        second = _target_binding_ref("a" * 32, "INSERT_DOCUMENT", "document_ref_v1", target)
        changed = _target_binding_ref(
            "a" * 32, "INSERT_DOCUMENT", "document_ref_v1", {"document_id": "doc-456"}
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
        target = {"document_id": "doc-123"}
        self.assertTrue(strategies.validate("document_ref_v1", target))
        self.assertEqual(strategies.scope_identity("document_ref_v1", target), "doc-123")
        self.assertFalse(strategies.validate("unknown", target))


if __name__ == "__main__":
    unittest.main()
