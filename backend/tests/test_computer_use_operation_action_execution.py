from __future__ import annotations

import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

from agent.actions.models import ActionRequest, ActionResult
from agent.computer_use.approval_store import ApprovalConflict, ComputerUseApprovalStore
from agent.computer_use.action_descriptor_builder import build_trusted_operation_action_descriptor
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.operation_evidence_store import (
    OperationEvidenceConflict,
    OperationEvidenceStore,
)
from agent.computer_use.operation_action_execution import (
    OperationActionExecutionRequest,
    OperationActionExecutionStatus,
    OperationActionExecutionUseCase,
    OperationActionTrustedContext,
)
from agent.computer_use.outcome_verification import (
    ActionOutcomeAttestation,
    ActionOutcomeVerificationService,
    ActionOutcomeVerificationStatus,
)
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class _RuntimeAdapter:
    adapter_id = "test.computer-use"
    operation_capabilities = ("ui.application.control",)
    operation_risk_classes = ("low",)

    def cancel(self, request_id):
        return True


class _Engine:
    policy_version = "policy-v1"
    allowed_operation_action_types = frozenset({"LAUNCH_APPLICATION"})
    operation_capabilities = ("ui.application.control",)
    operation_risk_classes = ("low",)
    adapter_id = "test.computer-use"
    supports_cancellation = True
    _adapter = _RuntimeAdapter()

    def validate_request(self, request):
        return None

    def validate_proposal_request(self, request):
        return None


class _ActionExecutor:
    def __init__(self, result=None):
        self.result = result or ActionResult(True, "dispatch returned")
        self.calls = []

    def execute(self, request):
        self.calls.append(request)
        return self.result


class _EvidenceRegistry:
    def __init__(self, content):
        self.content = content

    def resolve(self, capability_id, *, operation, target_kind, read_only=True):
        if (
            capability_id != "ui.accessibility"
            or operation not in {"verify_application_state", "verify_ui_action_postcondition"}
            or target_kind not in {"application", "semantic_element"}
            or read_only is not True
        ):
            return None
        return SimpleNamespace(adapter_id="macos.accessibility")

    def read_evidence(self, *, request_id, content_ref):
        if request_id != "request-1" or content_ref != "evidence-1":
            return None
        return self.content


class _EvidenceVerifier:
    def __init__(self, *, matched=True):
        self.matched = matched
        self.requests = []

    def verify(self, request):
        self.requests.append(request)
        observed = datetime.now(timezone.utc).isoformat()
        content = b'{"application":"Calculator","running":true}'
        return ActionOutcomeAttestation(
            request_id=request.request_id,
            execution_id=request.execution_id,
            action=request.action,
            target_kind=request.target_kind,
            target_id=request.target_id,
            parameters_sha256=request.parameters_sha256,
            source_adapter_id="macos.accessibility",
            capability_id="ui.accessibility",
            operation=(
                "verify_ui_action_postcondition"
                if request.action in {"click", "press_key"}
                else "verify_application_state"
            ),
            evidence_ref="evidence-1",
            evidence_sha256=hashlib.sha256(content).hexdigest(),
            observed_at=observed,
            completeness="complete",
            trust_class="local_source_untrusted_content",
            postcondition_id=request.postcondition_id,
            postcondition_matched=self.matched,
        )


def _action():
    return {
        "name": "computer_use",
        "parameters": {
            "action": "launch_application",
            "parameters": {"application": "Calculator"},
            "timeout_seconds": 30,
            "destructive": False,
            "confirmation_required": False,
        },
    }


def _proposal():
    return {
        "intent": {
            "goal": "Open Calculator",
            "success_conditions": ["application_running"],
        },
        "scope": {
            "application_targets": ["Calculator"],
            "allowed_paths": [],
            "allowed_effects": ["application.launch"],
            "allowed_action_types": ["LAUNCH_APPLICATION"],
            "max_action_count": 4,
            "deadline_seconds": 120,
        },
        "content_bindings": [],
        "visual_observation": {
            "local_capture_allowed": False,
            "remote_provider_disclosure_allowed": False,
        },
    }


class OperationActionExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ComputerUseApprovalStore(self.temp.name)
        self.evidence_store = OperationEvidenceStore(self.temp.name + "/operation-evidence")
        self.manager = RequestStateManager(RequestStore(self.temp.name + "/requests"))
        self.manager.register_local_computer_use_request(
            "request-1", "provider-local", "User: open Calculator",
            model_id="model-local",
        )
        self.manager.update_status("request-1", "queued")
        self.manager.update_status("request-1", "running")
        self.manager.update_status("request-1", "awaiting_computer_use")
        self.operation = ComputerUseOperation.from_proposal(
            _proposal(),
            request_id="request-1",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        self.record = self.store.create_operation(
            self.operation, idempotency_key="operation-key"
        )
        self.record = self.store.decide_operation(
            self.record["operation_id"],
            approval_id=self.record["approval_id"],
            decision="approved",
            expected_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        canonical_action = ActionRequest(
            name="computer_use",
            request_id="request-1",
            parameters={
                "action": "launch_application",
                "parameters": {"application": "Calculator"},
                "timeout_seconds": 30,
                "destructive": False,
                "confirmation_required": False,
            },
        )
        descriptor = build_trusted_operation_action_descriptor(
            canonical_action,
            operation_record=self.record,
            request_state=self.manager.get("request-1"),
            conversation_id="c" * 32,
            engine=_Engine(),
        )
        admitted, self.entry = self.manager.run_if_operation_action_active(
            "request-1",
            self.record["operation_id"],
            lambda: self.store.admit_operation_action(
                self.record["operation_id"],
                approval_id=self.record["approval_id"],
                expected_digest=self.record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
                action=descriptor.to_store_dict(),
                idempotency_key="action-key",
            ),
        )
        self.assertTrue(admitted)

    def _use_case(self, *, matched=True, action_executor=None):
        content = b'{"application":"Calculator","running":true}'
        verifier = _EvidenceVerifier(matched=matched)
        self.evidence_registry = _EvidenceRegistry(content)
        service = ActionOutcomeVerificationService(
            verifier,
            self.evidence_registry,
            clock=lambda: datetime.now(timezone.utc),
        )
        self.verifier = verifier
        self.action_executor = action_executor or _ActionExecutor()
        return OperationActionExecutionUseCase(
            approval_store=self.store,
            action_executor=self.action_executor,
            engine=_Engine(),
            coordinator=ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0),
            request_state_getter=self.manager.get,
            conversation_id_for_request=lambda request_id: "c" * 32,
            request_fence_release=self.manager.release_operation_action_admission,
            request_scope_release=self.manager.release_operation_scope,
            outcome_verification_service=service,
            operation_evidence_store=self.evidence_store,
            evidence_reader=self.evidence_registry.read_evidence,
        )

    def _request(self):
        return OperationActionExecutionRequest(
            operation_id=self.record["operation_id"],
            action_id=self.entry["action_id"],
            approval_id=self.record["approval_id"],
            expected_operation_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )

    def test_type_text_context_resolves_only_from_trusted_operation_payload(self):
        calls = []
        def resolver(**kwargs):
            calls.append(kwargs)
            return "Exact approved text"

        use_case = OperationActionExecutionUseCase(
            approval_store=self.store,
            action_executor=_ActionExecutor(),
            engine=_Engine(),
            coordinator=ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0),
            request_state_getter=self.manager.get,
            conversation_id_for_request=lambda request_id: "c" * 32,
            request_fence_release=self.manager.release_operation_action_admission,
            request_scope_release=self.manager.release_operation_scope,
            outcome_verification_service=ActionOutcomeVerificationService(
                _EvidenceVerifier(), _EvidenceRegistry(b"evidence"),
                clock=lambda: datetime.now(timezone.utc),
            ),
            operation_evidence_store=self.evidence_store,
            evidence_reader=lambda **kwargs: b"evidence",
            approved_text_resolver=resolver,
        )
        request = self._request()
        context = use_case._build_approved_text_context(
            request=request,
            operation=self.record,
            request_state=self.manager.get("request-1"),
        )
        self.assertIsInstance(context, OperationActionTrustedContext)
        self.assertEqual(context.approved_text, "Exact approved text")
        self.assertEqual(context.operation_id, self.record["operation_id"])
        self.assertEqual(context.action_id, self.entry["action_id"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["conversation_id"], "c" * 32)
        self.assertNotIn("approved_text", self.entry["parameters"])

    def test_type_text_context_fails_closed_without_trusted_resolver(self):
        use_case = self._use_case()
        with self.assertRaisesRegex(ValueError, "resolver_unavailable"):
            use_case._build_approved_text_context(
                request=self._request(),
                operation=self.record,
                request_state=self.manager.get("request-1"),
            )

    def test_descriptor_execution_uses_catalogue_postcondition_contract(self):
        use_case = self._use_case(matched=True)
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.SUCCEEDED)
        verification_request = self.verifier.requests[0]
        self.assertEqual(verification_request.target_kind, "application")
        self.assertEqual(verification_request.postcondition_id, "application_running")

    def test_verified_success_persists_outcome_before_releasing_exact_fence(self):
        use_case = self._use_case(matched=True)
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.SUCCEEDED)
        self.assertEqual(result.result_code, "action_outcome_verified")
        self.assertEqual(len(self.action_executor.calls), 1)
        self.assertEqual(len(self.verifier.requests), 1)
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "executing")
        self.assertEqual(operation["action_ledger"][0]["status"], "succeeded")
        self.assertIs(operation["action_ledger"][0]["outcome_verified"], True)
        evidence_id = operation["action_ledger"][0]["evidence_id"]
        reopened = OperationEvidenceStore(self.temp.name + "/operation-evidence")
        persisted = reopened.read_action_evidence(
            operation_id=self.record["operation_id"],
            evidence_id=evidence_id,
            operation_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
            action_id=self.entry["action_id"],
            action_digest=self.entry["action_digest"],
        )
        self.assertEqual(persisted, b'{"application":"Calculator","running":true}')
        state = self.manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], False)
        self.assertEqual(state["computer_use_operation_id"], self.record["operation_id"])
        self.assertIsNone(state["computer_use_operation_action_id"])


    def test_semantic_input_receipt_locator_is_forwarded_to_independent_verifier(self):
        from agent.computer_use.action_descriptor_builder import ActionIntentGuardRegistry
        from agent.computer_use.action_descriptor_catalogue import (
            ActionDescriptorCatalogue, ActionDescriptorSpec,
        )
        from agent.computer_use.outcome_verification import semantic_target_verification_id

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        store = ComputerUseApprovalStore(temporary.name)
        evidence_store = OperationEvidenceStore(temporary.name + "/operation-evidence")
        manager = RequestStateManager(RequestStore(temporary.name + "/requests"))
        manager.register_local_computer_use_request(
            "request-1", "provider-local", "User: toggle the checkbox in Example Editor",
            model_id="model-local",
        )
        manager.update_status("request-1", "queued")
        manager.update_status("request-1", "running")
        manager.update_status("request-1", "awaiting_computer_use")

        locator = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "ax_identifier": "consent-checkbox",
        }
        target = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
        }
        spec = ActionDescriptorSpec(
            action_type="CLICK",
            effect="ui.checkbox.toggle",
            parameter_keys=frozenset({"target"}),
            target_kind="semantic_element",
            target_parameter="target",
            intent_guard="explicit_semantic_click",
            postcondition_id="checkbox_state_toggled",
            verifier_source="trusted_macos_semantic_input",
            target_binding_strategy="semantic_action_target_v1",
            target_scope_field="application_targets",
            scope_identity_field="application",
            adapter_operation="semantic_click",
            required_capabilities=("ui.application.control", "ui.native.input"),
            risk_class="medium",
            max_timeout_seconds=15,
        )
        catalogue = ActionDescriptorCatalogue({"CLICK": spec})
        guards = ActionIntentGuardRegistry({"explicit_semantic_click": lambda prompt, value: True})
        proposal = {
            "intent": {
                "goal": "Toggle the selected checkbox",
                "success_conditions": ["checkbox_state_toggled"],
            },
            "scope": {
                "application_targets": ["com.example.editor"],
                "allowed_paths": [],
                "allowed_effects": ["ui.checkbox.toggle"],
                "allowed_action_types": ["CLICK"],
                "max_action_count": 1,
                "deadline_seconds": 60,
            },
            "action_plan": [{
                "action_type": "CLICK",
                "target": {
                    "kind": "semantic_element",
                    "role": "AXCheckBox",
                    "label": "Enable feature",
                    "identifier": "consent-checkbox",
                },
            }],
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": False,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal,
            request_id="request-1",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        record = store.create_operation(operation, idempotency_key="semantic-click-operation")
        record = store.decide_operation(
            record["operation_id"],
            approval_id=record["approval_id"],
            decision="approved",
            expected_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )

        class ClickEngine(_Engine):
            allowed_operation_action_types = frozenset({"CLICK"})

        engine = ClickEngine()
        from types import SimpleNamespace
        native_input = SimpleNamespace(
            operation_capabilities=("ui.native.input",),
            operation_risk_classes=("medium",),
            click_for_operation=lambda *args, **kwargs: None,
            press_key_for_operation=lambda *args, **kwargs: None,
            type_text_for_operation=lambda *args, **kwargs: None,
        )
        action = ActionRequest(
            name="computer_use",
            request_id="request-1",
            parameters={
                "action": "click",
                "parameters": {"target": target},
                "timeout_seconds": 15,
                "destructive": False,
                "confirmation_required": False,
            },
        )
        descriptor = build_trusted_operation_action_descriptor(
            action,
            operation_record=record,
            request_state=manager.get("request-1"),
            conversation_id="c" * 32,
            engine=engine,
            native_input=native_input,
            catalogue=catalogue,
            intent_guards=guards,
        )
        admitted, entry = manager.run_if_operation_action_active(
            "request-1",
            record["operation_id"],
            lambda: store.admit_operation_action(
                record["operation_id"],
                approval_id=record["approval_id"],
                expected_digest=record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
                action=descriptor.to_store_dict(),
                idempotency_key="semantic-click-action",
            ),
        )
        self.assertTrue(admitted)

        content = b'{"application":"Calculator","running":true}'
        verifier = _EvidenceVerifier(matched=True)
        evidence_registry = _EvidenceRegistry(content)
        service = ActionOutcomeVerificationService(
            verifier, evidence_registry, clock=lambda: datetime.now(timezone.utc)
        )
        executor = _ActionExecutor(ActionResult(
            True, "native click dispatched",
            {"verification_target": locator},
        ))
        use_case = OperationActionExecutionUseCase(
            approval_store=store,
            action_executor=executor,
            engine=engine,
            coordinator=ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0),
            request_state_getter=manager.get,
            conversation_id_for_request=lambda request_id: "c" * 32,
            request_fence_release=manager.release_operation_action_admission,
            request_scope_release=manager.release_operation_scope,
            outcome_verification_service=service,
            operation_evidence_store=evidence_store,
            evidence_reader=evidence_registry.read_evidence,
            catalogue=catalogue,
            intent_guards=guards,
            native_input=native_input,
        )
        result = use_case.execute(OperationActionExecutionRequest(
            operation_id=record["operation_id"],
            action_id=entry["action_id"],
            approval_id=record["approval_id"],
            expected_operation_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        ))
        self.assertEqual(
            result.status, OperationActionExecutionStatus.SUCCEEDED,
            f"unexpected Operation Action result: {result.result_code}",
        )
        self.assertEqual(verifier.requests[0].target_locator, locator)
        self.assertEqual(verifier.requests[0].postcondition_id, "checkbox_state_toggled")
        self.assertEqual(verifier.requests[0].target_id, semantic_target_verification_id(locator))
        trusted_context = executor.calls[0].trusted_context
        self.assertIsInstance(trusted_context, OperationActionTrustedContext)
        self.assertEqual(trusted_context.operation_id, record["operation_id"])
        self.assertEqual(trusted_context.action_id, entry["action_id"])
        self.assertIsNone(trusted_context.approved_text)

    def test_semantic_click_pre_dispatch_rejection_releases_fence_without_verification(self):
        from agent.computer_use.action_descriptor_builder import ActionIntentGuardRegistry
        from agent.computer_use.action_descriptor_catalogue import (
            ActionDescriptorCatalogue, ActionDescriptorSpec,
        )
        from agent.computer_use.outcome_verification import semantic_target_verification_id

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        store = ComputerUseApprovalStore(temporary.name)
        evidence_store = OperationEvidenceStore(temporary.name + "/operation-evidence")
        manager = RequestStateManager(RequestStore(temporary.name + "/requests"))
        manager.register_local_computer_use_request(
            "request-1", "provider-local", "User: toggle the checkbox in Example Editor",
            model_id="model-local",
        )
        manager.update_status("request-1", "queued")
        manager.update_status("request-1", "running")
        manager.update_status("request-1", "awaiting_computer_use")

        locator = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "ax_identifier": "consent-checkbox",
        }
        target = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
        }
        spec = ActionDescriptorSpec(
            action_type="CLICK",
            effect="ui.checkbox.toggle",
            parameter_keys=frozenset({"target"}),
            target_kind="semantic_element",
            target_parameter="target",
            intent_guard="explicit_semantic_click",
            postcondition_id="checkbox_state_toggled",
            verifier_source="trusted_macos_semantic_input",
            target_binding_strategy="semantic_action_target_v1",
            target_scope_field="application_targets",
            scope_identity_field="application",
            adapter_operation="semantic_click",
            required_capabilities=("ui.application.control", "ui.native.input"),
            risk_class="medium",
            max_timeout_seconds=15,
        )
        catalogue = ActionDescriptorCatalogue({"CLICK": spec})
        guards = ActionIntentGuardRegistry({"explicit_semantic_click": lambda prompt, value: True})
        proposal = {
            "intent": {
                "goal": "Toggle the selected checkbox",
                "success_conditions": ["checkbox_state_toggled"],
            },
            "scope": {
                "application_targets": ["com.example.editor"],
                "allowed_paths": [],
                "allowed_effects": ["ui.checkbox.toggle"],
                "allowed_action_types": ["CLICK"],
                "max_action_count": 1,
                "deadline_seconds": 60,
            },
            "action_plan": [{
                "action_type": "CLICK",
                "target": {
                    "kind": "semantic_element",
                    "role": "AXCheckBox",
                    "label": "Enable feature",
                    "identifier": "consent-checkbox",
                },
            }],
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": False,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal,
            request_id="request-1",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        record = store.create_operation(operation, idempotency_key="semantic-click-operation")
        record = store.decide_operation(
            record["operation_id"],
            approval_id=record["approval_id"],
            decision="approved",
            expected_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )

        class ClickEngine(_Engine):
            allowed_operation_action_types = frozenset({"CLICK"})

        engine = ClickEngine()
        from types import SimpleNamespace
        native_input = SimpleNamespace(
            operation_capabilities=("ui.native.input",),
            operation_risk_classes=("medium",),
            click_for_operation=lambda *args, **kwargs: None,
            press_key_for_operation=lambda *args, **kwargs: None,
            type_text_for_operation=lambda *args, **kwargs: None,
        )
        action = ActionRequest(
            name="computer_use",
            request_id="request-1",
            parameters={
                "action": "click",
                "parameters": {"target": target},
                "timeout_seconds": 15,
                "destructive": False,
                "confirmation_required": False,
            },
        )
        descriptor = build_trusted_operation_action_descriptor(
            action,
            operation_record=record,
            request_state=manager.get("request-1"),
            conversation_id="c" * 32,
            engine=engine,
            native_input=native_input,
            catalogue=catalogue,
            intent_guards=guards,
        )
        admitted, entry = manager.run_if_operation_action_active(
            "request-1",
            record["operation_id"],
            lambda: store.admit_operation_action(
                record["operation_id"],
                approval_id=record["approval_id"],
                expected_digest=record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
                action=descriptor.to_store_dict(),
                idempotency_key="semantic-click-action",
            ),
        )
        self.assertTrue(admitted)

        content = b'{"application":"Calculator","running":true}'
        verifier = _EvidenceVerifier(matched=True)
        evidence_registry = _EvidenceRegistry(content)
        service = ActionOutcomeVerificationService(
            verifier, evidence_registry, clock=lambda: datetime.now(timezone.utc)
        )
        executor = _ActionExecutor(ActionResult(
            False, "native input rejected before dispatch",
            {"native_dispatch_state": "not_dispatched"},
        ))
        use_case = OperationActionExecutionUseCase(
            approval_store=store,
            action_executor=executor,
            engine=engine,
            coordinator=ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0),
            request_state_getter=manager.get,
            conversation_id_for_request=lambda request_id: "c" * 32,
            request_fence_release=manager.release_operation_action_admission,
            request_scope_release=manager.release_operation_scope,
            outcome_verification_service=service,
            operation_evidence_store=evidence_store,
            evidence_reader=evidence_registry.read_evidence,
            catalogue=catalogue,
            intent_guards=guards,
            native_input=native_input,
        )
        result = use_case.execute(OperationActionExecutionRequest(
            operation_id=record["operation_id"],
            action_id=entry["action_id"],
            approval_id=record["approval_id"],
            expected_operation_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        ))
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "native_input_rejected_before_dispatch")
        self.assertEqual(verifier.requests, [])
        ledger = store.get_operation(record["operation_id"])["action_ledger"]
        self.assertEqual(ledger[0]["status"], "unknown")
        self.assertEqual(store.get_operation(record["operation_id"])["recovery_code"], "native_input_rejected_before_dispatch")
        state = manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], False)
        self.assertIsNone(state["computer_use_operation_action_id"])

    def test_semantic_click_unverified_readback_retains_operation_fence(self):
        from agent.computer_use.action_descriptor_builder import ActionIntentGuardRegistry
        from agent.computer_use.action_descriptor_catalogue import (
            ActionDescriptorCatalogue, ActionDescriptorSpec,
        )
        from agent.computer_use.outcome_verification import semantic_target_verification_id

        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        store = ComputerUseApprovalStore(temporary.name)
        evidence_store = OperationEvidenceStore(temporary.name + "/operation-evidence")
        manager = RequestStateManager(RequestStore(temporary.name + "/requests"))
        manager.register_local_computer_use_request(
            "request-1", "provider-local", "User: toggle the checkbox in Example Editor",
            model_id="model-local",
        )
        manager.update_status("request-1", "queued")
        manager.update_status("request-1", "running")
        manager.update_status("request-1", "awaiting_computer_use")

        locator = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "ax_identifier": "consent-checkbox",
        }
        target = {
            "observation_ref": "o" * 43,
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "consent-checkbox",
        }
        spec = ActionDescriptorSpec(
            action_type="CLICK",
            effect="ui.checkbox.toggle",
            parameter_keys=frozenset({"target"}),
            target_kind="semantic_element",
            target_parameter="target",
            intent_guard="explicit_semantic_click",
            postcondition_id="checkbox_state_toggled",
            verifier_source="trusted_macos_semantic_input",
            target_binding_strategy="semantic_action_target_v1",
            target_scope_field="application_targets",
            scope_identity_field="application",
            adapter_operation="semantic_click",
            required_capabilities=("ui.application.control", "ui.native.input"),
            risk_class="medium",
            max_timeout_seconds=15,
        )
        catalogue = ActionDescriptorCatalogue({"CLICK": spec})
        guards = ActionIntentGuardRegistry({"explicit_semantic_click": lambda prompt, value: True})
        proposal = {
            "intent": {
                "goal": "Toggle the selected checkbox",
                "success_conditions": ["checkbox_state_toggled"],
            },
            "scope": {
                "application_targets": ["com.example.editor"],
                "allowed_paths": [],
                "allowed_effects": ["ui.checkbox.toggle"],
                "allowed_action_types": ["CLICK"],
                "max_action_count": 1,
                "deadline_seconds": 60,
            },
            "action_plan": [{
                "action_type": "CLICK",
                "target": {
                    "kind": "semantic_element",
                    "role": "AXCheckBox",
                    "label": "Enable feature",
                    "identifier": "consent-checkbox",
                },
            }],
            "content_bindings": [],
            "visual_observation": {
                "local_capture_allowed": False,
                "remote_provider_disclosure_allowed": False,
            },
        }
        operation = ComputerUseOperation.from_proposal(
            proposal,
            request_id="request-1",
            conversation_id="c" * 32,
            provider_id="provider-local",
            model_id="model-local",
            workspace_root_id="workspace-1",
            policy_version="policy-v1",
        )
        record = store.create_operation(operation, idempotency_key="semantic-click-operation")
        record = store.decide_operation(
            record["operation_id"],
            approval_id=record["approval_id"],
            decision="approved",
            expected_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )

        class ClickEngine(_Engine):
            allowed_operation_action_types = frozenset({"CLICK"})

        engine = ClickEngine()
        from types import SimpleNamespace
        native_input = SimpleNamespace(
            operation_capabilities=("ui.native.input",),
            operation_risk_classes=("medium",),
            click_for_operation=lambda *args, **kwargs: None,
            press_key_for_operation=lambda *args, **kwargs: None,
            type_text_for_operation=lambda *args, **kwargs: None,
        )
        action = ActionRequest(
            name="computer_use",
            request_id="request-1",
            parameters={
                "action": "click",
                "parameters": {"target": target},
                "timeout_seconds": 15,
                "destructive": False,
                "confirmation_required": False,
            },
        )
        descriptor = build_trusted_operation_action_descriptor(
            action,
            operation_record=record,
            request_state=manager.get("request-1"),
            conversation_id="c" * 32,
            engine=engine,
            native_input=native_input,
            catalogue=catalogue,
            intent_guards=guards,
        )
        admitted, entry = manager.run_if_operation_action_active(
            "request-1",
            record["operation_id"],
            lambda: store.admit_operation_action(
                record["operation_id"],
                approval_id=record["approval_id"],
                expected_digest=record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
                action=descriptor.to_store_dict(),
                idempotency_key="semantic-click-action",
            ),
        )
        self.assertTrue(admitted)

        content = b'{"application":"Calculator","running":true}'
        class UnavailableVerifier:
            def verify(self, request):
                raise RuntimeError("fresh AX readback unavailable")

        verifier = UnavailableVerifier()
        evidence_registry = _EvidenceRegistry(content)
        service = ActionOutcomeVerificationService(
            verifier, evidence_registry, clock=lambda: datetime.now(timezone.utc)
        )
        executor = _ActionExecutor(ActionResult(
            True, "native click dispatched",
            {"verification_target": locator},
        ))
        use_case = OperationActionExecutionUseCase(
            approval_store=store,
            action_executor=executor,
            engine=engine,
            coordinator=ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0),
            request_state_getter=manager.get,
            conversation_id_for_request=lambda request_id: "c" * 32,
            request_fence_release=manager.release_operation_action_admission,
            request_scope_release=manager.release_operation_scope,
            outcome_verification_service=service,
            operation_evidence_store=evidence_store,
            evidence_reader=evidence_registry.read_evidence,
            catalogue=catalogue,
            intent_guards=guards,
            native_input=native_input,
        )
        result = use_case.execute(OperationActionExecutionRequest(
            operation_id=record["operation_id"],
            action_id=entry["action_id"],
            approval_id=record["approval_id"],
            expected_operation_digest=record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        ))
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "outcome_verifier_unavailable")
        self.assertEqual(len(executor.calls), 1)
        ledger = store.get_operation(record["operation_id"])["action_ledger"]
        self.assertEqual(ledger[0]["status"], "unknown")
        self.assertEqual(store.get_operation(record["operation_id"])["recovery_code"], "outcome_verifier_unavailable")
        state = manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], True)
        self.assertEqual(state["computer_use_operation_action_id"], entry["action_id"])

    def test_expired_operation_deadline_prevents_native_dispatch(self):
        operation = self.store._read_operation(self.record["operation_id"])
        operation["created_at"] = (
            datetime.now(timezone.utc) - timedelta(seconds=121)
        ).isoformat()
        self.store._write_operation(operation)

        use_case = self._use_case()
        result = use_case.execute(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.FAILED)
        self.assertEqual(result.result_code, "operation_deadline_expired_before_dispatch")
        self.assertEqual(self.action_executor.calls, [])
        recovered = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(recovered["status"], "expired")
        self.assertEqual(recovered["recovery_code"], "operation_deadline_expired_before_dispatch")
        self.assertEqual(recovered["action_ledger"][0]["status"], "failed")
        self.assertIs(recovered["action_ledger"][0]["outcome_verified"], False)
        state = self.manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], False)
        self.assertIsNone(state["computer_use_operation_id"])

    def test_terminal_action_replay_returns_persisted_result_without_dispatch(self):
        use_case = self._use_case(matched=True)
        first = use_case.execute(self._request())
        replay = use_case.execute(self._request())
        self.assertEqual(first.status, OperationActionExecutionStatus.SUCCEEDED)
        self.assertEqual(replay.status, OperationActionExecutionStatus.SUCCEEDED)
        self.assertEqual(replay.result_code, "terminal_action_replay")
        self.assertEqual(len(self.action_executor.calls), 1)
        self.assertEqual(len(self.verifier.requests), 1)

    def test_verified_postcondition_miss_fails_operation_and_releases_scope(self):
        use_case = self._use_case(matched=False)
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.FAILED)
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "failed")
        self.assertEqual(operation["action_ledger"][0]["status"], "failed")
        self.assertIn("evidence_id", operation["action_ledger"][0])
        reconciliation_args = {
            "action_id": self.entry["action_id"],
            "expected_action_digest": self.entry["action_digest"],
            "expected_operation_digest": self.record["operation_digest"],
            "request_id": "request-1",
            "conversation_id": "c" * 32,
            "evidence_id": operation["action_ledger"][0]["evidence_id"],
        }
        with self.assertRaises(ApprovalConflict):
            self.store.reconcile_operation_action_outcome(
                self.record["operation_id"],
                **reconciliation_args,
                outcome="succeeded",
            )
        replayed = self.store.reconcile_operation_action_outcome(
            self.record["operation_id"],
            **reconciliation_args,
            outcome="failed",
        )
        self.assertEqual(replayed["status"], "failed")
        replay_result = use_case.reconcile_unknown_action(self._request())
        self.assertEqual(replay_result.status, OperationActionExecutionStatus.FAILED)
        self.assertEqual(replay_result.result_code, "reconciled_action_replay")
        self.assertEqual(len(self.verifier.requests), 1)
        state = self.manager.get("request-1")
        self.assertIs(state["computer_use_execution_admitted"], False)
        self.assertIsNone(state["computer_use_operation_id"])

    def test_unavailable_independent_verifier_marks_unknown_without_retry(self):
        use_case = self._use_case(matched=False)
        use_case._outcome_verification_service.verify = lambda request: SimpleNamespace(
            status=ActionOutcomeVerificationStatus.UNVERIFIED,
            result_code="outcome_verifier_unavailable",
        )
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "outcome_verifier_unavailable")
        self.assertEqual(len(self.action_executor.calls), 1)
        self.assertEqual(len(self.verifier.requests), 0)
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertEqual(operation["action_ledger"][0]["status"], "unknown")
        self.assertIs(operation["action_ledger"][0]["outcome_verified"], False)
        self.assertIs(
            self.manager.get("request-1")["computer_use_execution_admitted"], False
        )
        self.assertIsNone(self.manager.get("request-1")["computer_use_operation_id"])

    def test_executor_exception_marks_unknown_and_retains_cancellation_fence(self):
        class RaisingExecutor:
            def execute(self, request):
                raise RuntimeError("worker state uncertain")

        use_case = self._use_case(action_executor=RaisingExecutor())
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(
            result.result_code, "action_executor_exception_outcome_unknown"
        )
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertIs(
            self.manager.get("request-1")["computer_use_execution_admitted"], True
        )


    def test_durable_evidence_rejects_foreign_action_binding(self):
        use_case = self._use_case(matched=True)
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.SUCCEEDED)
        evidence_id = self.store.get_operation(self.record["operation_id"])["action_ledger"][0]["evidence_id"]
        with self.assertRaises(OperationEvidenceConflict):
            self.evidence_store.read_action_evidence(
                operation_id=self.record["operation_id"],
                evidence_id=evidence_id,
                operation_digest=self.record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
                action_id="f" * 32,
                action_digest=self.entry["action_digest"],
            )

    def test_durable_evidence_write_failure_marks_action_unknown(self):
        use_case = self._use_case(matched=True)

        def fail_persistence(**kwargs):
            raise OSError("durable evidence store unavailable")

        self.evidence_store.store_action_evidence = fail_persistence
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "action_evidence_persistence_failed")
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertEqual(operation["action_ledger"][0]["status"], "unknown")
        self.assertNotIn("evidence_id", operation["action_ledger"][0])
        self.assertIs(
            self.manager.get("request-1")["computer_use_execution_admitted"], False
        )

    def test_live_request_fence_is_revalidated_immediately_before_dispatch(self):
        use_case = self._use_case()
        original_getter = use_case._request_state_getter
        calls = {"count": 0}

        def change_before_dispatch(request_id):
            calls["count"] += 1
            state = original_getter(request_id)
            if calls["count"] > 1:
                state["computer_use_execution_admitted"] = False
            return state

        use_case._request_state_getter = change_before_dispatch
        result = use_case.execute(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(
            result.result_code, "operation_target_revalidation_context_changed"
        )
        self.assertEqual(self.action_executor.calls, [])

    def test_operation_deadline_is_rechecked_after_target_revalidation(self):
        use_case = self._use_case()

        def expire_during_revalidation(*args):
            operation = self.store._read_operation(self.record["operation_id"])
            operation["created_at"] = (
                datetime.now(timezone.utc) - timedelta(seconds=121)
            ).isoformat()
            self.store._write_operation(operation)
            return True

        runtime = SimpleNamespace(
            max_timeout_seconds=120,
            authorize=lambda *args: True,
            revalidate_target=expire_during_revalidation,
            dispatch=self.action_executor.execute,
            verify=use_case._outcome_verification_service.verify,
        )
        with patch.object(use_case._runtime_registry, "resolve", return_value=runtime):
            result = use_case.execute(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.FAILED)
        self.assertEqual(result.result_code, "operation_deadline_expired_before_dispatch")
        self.assertEqual(self.action_executor.calls, [])
        self.assertEqual(
            self.store.get_operation(self.record["operation_id"])["status"],
            "expired",
        )

    def test_request_cancellation_during_target_revalidation_blocks_dispatch(self):
        use_case = self._use_case()

        def cancel_during_revalidation(*args):
            self.assertTrue(self.manager.cancel("request-1"))
            return True

        runtime = SimpleNamespace(
            max_timeout_seconds=120,
            authorize=lambda *args: True,
            revalidate_target=cancel_during_revalidation,
            dispatch=self.action_executor.execute,
            verify=use_case._outcome_verification_service.verify,
        )
        with patch.object(use_case._runtime_registry, "resolve", return_value=runtime):
            result = use_case.execute(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "operation_final_dispatch_context_changed")
        self.assertEqual(self.action_executor.calls, [])
        self.assertEqual(self.manager.get("request-1")["status"], "cancelled")

    def test_wrong_action_fence_prevents_dispatch(self):
        state = self.manager.get("request-1")
        state["computer_use_operation_action_id"] = "f" * 32
        self.manager.store.save("request-1", state)
        self.manager.requests["request-1"] = state
        use_case = self._use_case()
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.CONFLICT)
        self.assertEqual(result.result_code, "exact_request_action_fence_missing")
        self.assertEqual(self.action_executor.calls, [])


    def _recover_dispatched_action(self, *, request_terminal=False):
        self.store.mark_operation_action_dispatch_started(
            self.record["operation_id"],
            action_id=self.entry["action_id"],
            expected_action_digest=self.entry["action_digest"],
            expected_operation_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        if request_terminal:
            self.assertTrue(self.manager.cancel("request-1"))
        self.assertEqual(self.store.recover_interrupted_operations(), 1)
        recovered = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(recovered["status"], "unknown")
        self.assertEqual(recovered["action_ledger"][0]["status"], "unknown")
        self.assertIsInstance(recovered["action_ledger"][0].get("dispatch_started_at"), str)

    def test_restart_reconciliation_verifies_unknown_launch_without_redispatch(self):
        self._recover_dispatched_action(request_terminal=True)
        use_case = self._use_case(matched=True)
        result = use_case.reconcile_unknown_action(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.SUCCEEDED)
        self.assertEqual(
            result.result_code,
            "action_outcome_reconciled_operation_still_requires_terminal_verification",
        )
        self.assertEqual(self.action_executor.calls, [])
        self.assertEqual(len(self.verifier.requests), 1)
        self.assertEqual(
            self.verifier.requests[0].dispatched_at,
            self.store.get_operation(self.record["operation_id"])["action_ledger"][0]["dispatch_started_at"],
        )
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertEqual(operation["recovery_code"], "operation_terminal_verification_required")
        self.assertEqual(operation["action_ledger"][0]["status"], "succeeded")
        self.assertIs(operation["action_ledger"][0]["outcome_verified"], True)
        self.assertIn("evidence_id", operation["action_ledger"][0])
        state = self.manager.get("request-1")
        self.assertEqual(state["status"], "cancelled")
        self.assertIs(state["computer_use_execution_admitted"], False)

    def test_reconciliation_survives_request_scope_already_released_by_unknown_path(self):
        self._recover_dispatched_action()
        self.assertTrue(self.manager.release_operation_action_admission(
            "request-1", self.record["operation_id"], self.entry["action_id"]
        ))
        self.assertTrue(self.manager.release_operation_scope(
            "request-1", self.record["operation_id"]
        ))
        use_case = self._use_case(matched=True)

        result = use_case.reconcile_unknown_action(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.SUCCEEDED)
        self.assertEqual(
            result.result_code,
            "action_outcome_reconciled_operation_still_requires_terminal_verification_request_fence_cleanup_pending",
        )
        self.assertEqual(self.action_executor.calls, [])
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertEqual(operation["action_ledger"][0]["status"], "succeeded")

    def test_restart_reconciliation_records_verified_postcondition_miss(self):
        self._recover_dispatched_action()
        use_case = self._use_case(matched=False)
        result = use_case.reconcile_unknown_action(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.FAILED)
        self.assertEqual(result.result_code, "action_outcome_reconciled_failed")
        self.assertEqual(self.action_executor.calls, [])
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "failed")
        self.assertEqual(operation["action_ledger"][0]["status"], "failed")
        self.assertIs(operation["action_ledger"][0]["outcome_verified"], True)
        self.assertIn("evidence_id", operation["action_ledger"][0])

    def test_unknown_action_without_dispatch_marker_cannot_be_reconciled(self):
        self.store.record_operation_action_outcome(
            self.record["operation_id"],
            action_id=self.entry["action_id"],
            expected_action_digest=self.entry["action_digest"],
            outcome="unknown",
            verified=False,
            recovery_code="pre_dispatch_failure",
        )
        use_case = self._use_case(matched=True)
        result = use_case.reconcile_unknown_action(self._request())

        self.assertEqual(result.status, OperationActionExecutionStatus.CONFLICT)
        self.assertEqual(result.result_code, "action_not_eligible_for_reconciliation")
        self.assertEqual(self.action_executor.calls, [])
        self.assertEqual(self.verifier.requests, [])

    def test_dispatch_marker_persistence_failure_prevents_action_dispatch(self):
        use_case = self._use_case()
        with patch.object(
            self.store,
            "mark_operation_action_dispatch_started",
            side_effect=OSError("durable marker unavailable"),
        ):
            result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(result.result_code, "action_dispatch_marker_persistence_failed")
        self.assertEqual(self.action_executor.calls, [])
        operation = self.store.get_operation(self.record["operation_id"])
        self.assertEqual(operation["status"], "unknown")
        self.assertEqual(operation["action_ledger"][0]["status"], "unknown")
        self.assertNotIn("dispatch_started_at", operation["action_ledger"][0])

    def test_execute_never_replays_an_action_with_existing_dispatch_marker(self):
        self.store.mark_operation_action_dispatch_started(
            self.record["operation_id"],
            action_id=self.entry["action_id"],
            expected_action_digest=self.entry["action_digest"],
            expected_operation_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        use_case = self._use_case()
        result = use_case.execute(self._request())
        self.assertEqual(result.status, OperationActionExecutionStatus.UNKNOWN)
        self.assertEqual(
            result.result_code,
            "action_dispatch_already_started_requires_reconciliation",
        )
        self.assertEqual(self.action_executor.calls, [])

    def test_dispatch_marker_is_single_use_and_never_replaced(self):
        first = self.store.mark_operation_action_dispatch_started(
            self.record["operation_id"],
            action_id=self.entry["action_id"],
            expected_action_digest=self.entry["action_digest"],
            expected_operation_digest=self.record["operation_digest"],
            request_id="request-1",
            conversation_id="c" * 32,
        )
        with self.assertRaisesRegex(ApprovalConflict, "already started"):
            self.store.mark_operation_action_dispatch_started(
                self.record["operation_id"],
                action_id=self.entry["action_id"],
                expected_action_digest=self.entry["action_digest"],
                expected_operation_digest=self.record["operation_digest"],
                request_id="request-1",
                conversation_id="c" * 32,
            )
        self.assertEqual(
            self.store.get_operation(self.record["operation_id"])["action_ledger"][0]["dispatch_started_at"],
            first["dispatch_started_at"],
        )


if __name__ == "__main__":
    unittest.main()
