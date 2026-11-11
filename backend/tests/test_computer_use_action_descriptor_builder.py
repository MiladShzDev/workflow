import unittest

from agent.actions.models import ActionRequest
from agent.computer_use.action_descriptor_builder import (
    ActionDescriptorBuildError,
    build_trusted_operation_action_descriptor,
)
from agent.computer_use.operation_models import ComputerUseOperation


class _Engine:
    policy_version = "policy-v1"
    allowed_operation_action_types = frozenset({
        "LAUNCH_APPLICATION", "FOCUS_APPLICATION",
    })

    def validate_proposal_request(self, request):
        return None


def _operation(*, target="Calculator", action="LAUNCH_APPLICATION",
               effect="application.launch", postcondition="application_running",
               policy_version="policy-v1"):
    proposal = {
        "intent": {
            "goal": "Open the requested application",
            "success_conditions": [postcondition],
        },
        "scope": {
            "application_targets": [target],
            "allowed_paths": [],
            "allowed_effects": [effect],
            "allowed_action_types": [action],
            "max_action_count": 4,
            "deadline_seconds": 120,
        },
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }
    value = ComputerUseOperation.from_proposal(
        proposal,
        request_id="request-1",
        conversation_id="c" * 32,
        provider_id="provider-local",
        model_id="model-local",
        workspace_root_id="workspace-1",
        policy_version=policy_version,
    )
    return {
        "operation_id": value.operation_id,
        "operation_digest": value.operation_digest,
        "policy_version": value.policy_version,
        "request_id": value.request_id,
        "conversation_id": value.conversation_id,
        "provider_id": value.provider_id,
        "model_id": value.model_id,
        "status": "approved",
        "envelope": value.to_dict(),
    }


def _request(action="launch_application", target="Calculator", **extra):
    return ActionRequest(
        name="computer_use",
        parameters={
            "action": action,
            "parameters": {"application": target, **extra},
            "timeout_seconds": 30,
            "destructive": False,
            "confirmation_required": False,
        },
    )


def _request_state(prompt="User: open Calculator"):
    return {
        "request_id": "request-1",
        "provider": "provider-local",
        "computer_use_model_id": "model-local",
        "computer_use_enabled": True,
        "status": "awaiting_computer_use",
        "prompt": prompt,
    }


class TrustedActionDescriptorBuilderTests(unittest.TestCase):
    def build(self, action=None, operation=None, request_state=None, engine=None,
              conversation_id=None):
        return build_trusted_operation_action_descriptor(
            action or _request(),
            operation_record=operation or _operation(),
            request_state=request_state or _request_state(),
            conversation_id=conversation_id or "c" * 32,
            engine=engine or _Engine(),
        )

    def test_launch_descriptor_is_backend_derived_and_bound_to_operation(self):
        descriptor = self.build()
        stored = descriptor.to_store_dict()
        self.assertEqual(stored["action_type"], "LAUNCH_APPLICATION")
        self.assertEqual(stored["effect"], "application.launch")
        self.assertEqual(stored["parameters"], {"application": "Calculator"})
        self.assertIsNone(stored["content_binding_ref"])
        self.assertEqual(stored["postconditions"], ["application_running"])
        self.assertTrue(stored["target_binding_ref"].startswith("application-target:v1:"))
        self.assertEqual(len(stored["target_binding_ref"]), len("application-target:v1:") + 64)

    def test_focus_descriptor_requires_focus_intent_and_exact_scope(self):
        descriptor = self.build(
            action=_request("focus_application", "TextEdit"),
            operation=_operation(
                target="TextEdit", action="FOCUS_APPLICATION",
                effect="application.focus", postcondition="application_focused",
            ),
            request_state=_request_state("User: focus TextEdit"),
        )
        self.assertEqual(descriptor.effect, "application.focus")
        self.assertEqual(descriptor.postconditions, ("application_focused",))

    def test_descriptor_target_reference_is_operation_bound_and_strategy_versioned(self):
        descriptor = self.build()
        self.assertTrue(descriptor.target_binding_ref.startswith("application-target:v1:"))
        self.assertEqual(len(descriptor.target_binding_ref), len("application-target:v1:") + 64)
        self.assertEqual(
            descriptor.preconditions,
            ("request_active", "effective_policy_allows_action", "explicit_user_intent_matches_target"),
        )

    def test_executing_operation_can_build_next_sequential_action(self):
        operation = _operation()
        operation["status"] = "executing"
        descriptor = self.build(operation=operation)
        self.assertEqual(descriptor.action_type, "LAUNCH_APPLICATION")

    def test_unapproved_operation_is_rejected(self):
        operation = _operation()
        operation["status"] = "awaiting_user_approval"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=operation)

    def test_operation_digest_tampering_is_rejected(self):
        operation = _operation()
        operation["envelope"]["intent"]["goal"] = "tampered"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=operation)

    def test_policy_drift_is_rejected(self):
        engine = _Engine()
        engine.policy_version = "different-policy"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(engine=engine)

    def test_request_identity_or_lifecycle_mismatch_is_rejected(self):
        state = _request_state()
        state["provider"] = "provider-other"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(request_state=state)
        state = _request_state()
        state["status"] = "cancelled"
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(request_state=state)

    def test_conversation_binding_mismatch_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(conversation_id="d" * 32)

    def test_action_outside_operation_effect_action_or_target_scope_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(effect="application.close"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(target="TextEdit"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(action="FOCUS_APPLICATION"))

    def test_missing_canonical_success_condition_is_rejected(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(operation=_operation(postcondition="some other condition"))

    def test_latest_registered_user_intent_must_match_exact_action(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(request_state=_request_state("User: open TextEdit"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(
                action=_request("focus_application", "TextEdit"),
                operation=_operation(
                    target="TextEdit", action="FOCUS_APPLICATION",
                    effect="application.focus", postcondition="application_focused",
                ),
                request_state=_request_state("User: open TextEdit"),
            )

    def test_provider_cannot_inject_descriptor_or_parameter_metadata(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=_request(effect="application.close"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=ActionRequest(
                name="computer_use",
                parameters={
                    "action": "launch_application",
                    "parameters": {"application": "Calculator"},
                    "timeout_seconds": 30,
                    "destructive": False,
                    "confirmation_required": False,
                    "effect": "application.close",
                },
            ))

    def test_unmapped_action_and_invalid_action_protocol_fail_closed(self):
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=_request("click", "Calculator"))
        with self.assertRaises(ActionDescriptorBuildError):
            self.build(action=ActionRequest(name="computer_use", parameters={}))

    def test_descriptor_projection_is_defensive(self):
        descriptor = self.build()
        projected = descriptor.to_store_dict()
        projected["parameters"]["application"] = "Other"
        projected["postconditions"].append("provider_claim")
        self.assertEqual(descriptor.parameters, {"application": "Calculator"})
        self.assertEqual(descriptor.postconditions, ("application_running",))


if __name__ == "__main__":
    unittest.main()
