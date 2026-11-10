import hashlib
import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.actions.models import ActionResult
from agent.actions.computer_use import ComputerUseActionExecutor
from agent.actions.executor import ActionExecutor
from agent.actions.registry import ActionRegistry
from agent.computer_use.models import ComputerUseResult
from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.computer_use.execution_models import (
    ComputerUseExecutionRequest,
    ComputerUseExecutionStatus,
)
from agent.computer_use.execution_use_case import ComputerUseExecutionUseCase
from agent.computer_use.outcome_verification import (
    ActionOutcomeAttestation,
    ActionOutcomeVerificationService,
)
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class ComputerUseExecutionUseCaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = ComputerUseApprovalStore(self.temp.name, ttl_seconds=60)
        self.proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="click",
            parameters={
                "x": 10, "y": 20, "target_application": "TextEdit",
                "observation_ref": "o" * 43,
                "application_id": "com.apple.TextEdit", "window_id": "window-1",
                "element_id": "element-1", "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
            timeout_seconds=2,
            destructive=False,
            idempotency_key="request-1-action-1",
        )
        self.store.decide(
            self.proposal["proposal_id"],
            decision="approved",
            expected_digest=self.proposal["digest"],
        )
        self.executor = Mock()
        self.executor.execute.return_value = ActionResult(True, "done", {"sensitive": "not returned"})
        self.coordinator = ComputerUseExecutionCoordinator(max_concurrent=1)
        self.use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )

    def tearDown(self):
        self.coordinator.shutdown(wait=True)
        self.temp.cleanup()

    def _request(self, **overrides):
        values = {
            "proposal_id": self.proposal["proposal_id"],
            "expected_digest": self.proposal["digest"],
            "request_id": "request-1",
            "conversation_id": "a" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
        }
        values.update(overrides)
        return ComputerUseExecutionRequest(**values)

    def test_running_application_inventory_result_requires_bound_bounded_ax_evidence(self):
        data = {
            "schema_version": 1,
            "status": "complete",
            "observed_at": "2026-11-10T12:00:00Z",
            "applications": [{
                "application_id": "com.apple.TextEdit",
                "name": "TextEdit",
                "windows": ["Notes"],
            }],
        }
        encoded = json.dumps(
            data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        data["evidence"] = {
            "schema_version": 1,
            "request_id": "request-1",
            "source_adapter_id": "macos.accessibility",
            "source_kind": "macos_accessibility",
            "target_kind": "desktop",
            "target_id": "running-applications:v1",
            "locator": "running-applications:v1",
            "content_type": "application/json",
            "completeness": "complete",
            "trust_class": "local_source_untrusted_content",
            "observed_at": data["observed_at"],
            "content_ref": "evidence-ref",
            "content_sha256": hashlib.sha256(encoded).hexdigest(),
        }
        self.assertTrue(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", data
            )
        )
        tampered_evidence = dict(data)
        tampered_evidence["evidence"] = dict(data["evidence"], content_sha256="0" * 64)
        self.assertFalse(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", tampered_evidence
            )
        )
        extra_evidence_field = dict(data)
        extra_evidence_field["evidence"] = dict(data["evidence"], provider_claim=True)
        self.assertFalse(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", extra_evidence_field
            )
        )
        bad_locator = dict(data)
        bad_locator["evidence"] = dict(data["evidence"], locator="other-desktop")
        self.assertFalse(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", bad_locator
            )
        )
        bad_timestamp = dict(data, observed_at="not-an-iso-timestamp")
        self.assertFalse(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", bad_timestamp
            )
        )
        malformed = dict(data, applications=[dict(data["applications"][0], windows=[42])])
        self.assertFalse(
            ComputerUseExecutionUseCase._is_valid_running_application_discovery_result(
                "request-1", malformed
            )
        )

    def test_execution_is_disabled_by_default_without_explicit_override(self):
        default_disabled = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {
                'status': 'awaiting_computer_use',
                'computer_use_enabled': True,
            },
            conversation_id_for_request=lambda _request_id: 'a' * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
        )

        result = default_disabled.execute(self._request())

        self.assertEqual(result.status, ComputerUseExecutionStatus.DISABLED)
        self.assertEqual(result.result_code, 'execution_disabled')
        self.executor.execute.assert_not_called()

    def test_observation_result_is_returned_only_with_request_bound_evidence_digest(self):
        observed_at = datetime.now(timezone.utc).isoformat()
        observation = {
            "schema_version": 1,
            "status": "complete",
            "application_id": "com.apple.TextEdit",
            "window_id": "window-1",
            "observed_at": observed_at,
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "text": "Untitled",
            "elements": [],
            "observation_ref": "o" * 43,
        }
        encoded = json.dumps(
            observation, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        observation["evidence"] = {
            "schema_version": 1,
            "request_id": "request-1",
            "source_adapter_id": "macos.accessibility",
            "source_kind": "macos_accessibility",
            "target_kind": "application",
            "target_id": "com.apple.TextEdit",
            "locator": "focused-window:window-1",
            "observed_at": observed_at,
            "content_ref": "opaque-evidence-ref",
            "content_sha256": hashlib.sha256(encoded).hexdigest(),
            "content_type": "application/json",
            "completeness": "complete",
            "trust_class": "local_source_untrusted_content",
        }
        proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="observe_ui_text",
            parameters={"application_id": "com.apple.TextEdit"},
            timeout_seconds=15,
            destructive=False,
            idempotency_key="request-1-observe-1",
        )
        self.store.decide(
            proposal["proposal_id"], decision="approved",
            expected_digest=proposal["digest"],
        )
        self.executor.execute.return_value = ActionResult(
            True, "observation captured", observation,
        )
        release = Mock(return_value=True)
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {
                "status": "awaiting_computer_use", "computer_use_enabled": True,
            },
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            request_admission_release=release,
            enabled=True,
        )
        request = ComputerUseExecutionRequest(
            proposal_id=proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
        )

        result = use_case.execute(request)

        self.assertEqual(result.status, ComputerUseExecutionStatus.SUCCEEDED)
        self.assertEqual(result.result_code, "ui_observation_captured_untrusted")
        self.assertEqual(result.result_data, observation)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "succeeded")
        release.assert_called_once_with("request-1")

    def test_unavailable_observation_fails_without_forwarding_content_and_releases_step(self):
        proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="observe_ui_text",
            parameters={"application_id": "com.apple.textedit"},
            timeout_seconds=15,
            destructive=False,
            idempotency_key="request-1-observe-unavailable",
        )
        self.store.decide(
            proposal["proposal_id"], decision="approved",
            expected_digest=proposal["digest"],
        )
        self.executor.execute.return_value = ActionResult(
            False, "Accessibility observation unavailable", {"status": "unavailable"},
        )
        release = Mock(return_value=True)
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {
                "status": "awaiting_computer_use", "computer_use_enabled": True,
            },
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            request_admission_release=release,
            enabled=True,
        )
        request = ComputerUseExecutionRequest(
            proposal_id=proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
        )

        result = use_case.execute(request)

        self.assertEqual(result.status, ComputerUseExecutionStatus.FAILED)
        self.assertEqual(result.result_code, "ui_observation_unavailable_or_invalid")
        self.assertIsNone(result.result_data)
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "failed")
        release.assert_called_once_with("request-1")

    def test_type_text_dispatch_receipt_remains_unverified_not_unknown(self):
        proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="type_text",
            parameters={
                "target_application": "TextEdit",
                "text": "hello",
                "observation_ref": "o" * 43,
                "application_id": "com.apple.TextEdit",
                "window_id": "window-1",
                "element_id": "element-1",
                "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
            timeout_seconds=15,
            destructive=False,
            idempotency_key="request-1-type-1",
        )
        self.store.decide(
            proposal["proposal_id"], decision="approved",
            expected_digest=proposal["digest"],
        )
        self.executor.execute.return_value = ActionResult(
            False,
            "Unicode events dispatched; insertion unverified",
            {"verification": {"status": "dispatch_unverified"}},
        )
        release = Mock(return_value=True)
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {
                "status": "awaiting_computer_use", "computer_use_enabled": True,
            },
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            request_admission_release=release,
            target_revalidator=lambda *_args: True,
            enabled=True,
        )
        request = ComputerUseExecutionRequest(
            proposal_id=proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
        )

        result = use_case.execute(request)

        self.assertEqual(result.status, ComputerUseExecutionStatus.UNVERIFIED)
        self.assertEqual(result.result_code, "action_dispatch_succeeded_outcome_unverified")
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "unknown")
        release.assert_called_once_with("request-1")

    def test_explicitly_disabled_use_case_does_not_claim_or_dispatch(self):
        disabled = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "running"},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            enabled=False,
        )
        result = disabled.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.DISABLED)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_enabled_property_reflects_the_composed_runtime_gate(self):
        self.assertIs(self.use_case.enabled, True)
        disabled = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "running"},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            enabled=False,
        )
        self.assertIs(disabled.enabled, False)

    def test_request_level_computer_use_flag_is_required(self):
        disabled_request = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "running", "computer_use_enabled": False},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )
        result = disabled_request.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_executes_exactly_one_server_reconstructed_action(self):
        result = self.use_case.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.UNVERIFIED)
        self.assertEqual(result.result_code, "action_dispatch_succeeded_outcome_unverified")
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "unknown")
        self.executor.execute.assert_called_once()
        action = self.executor.execute.call_args.args[0]
        self.assertEqual(action.name, "computer_use")
        self.assertEqual(action.request_id, "request-1")
        self.assertEqual(action.parameters, {
            "action": "click",
            "parameters": {
                "x": 10, "y": 20, "target_application": "TextEdit",
                "observation_ref": "o" * 43,
                "application_id": "com.apple.TextEdit", "window_id": "window-1",
                "element_id": "element-1", "process_id": 4321,
                "process_instance_id": "4321:1793872800000",
            },
            "timeout_seconds": 2,
            "destructive": False,
            "confirmation_required": False,
        })
        self.assertIsInstance(result.execution_id, str)
        self.assertIsNone(result.result_data)
        persisted = self.store.get(self.proposal["proposal_id"])
        self.assertIsNone(persisted["execution_result_data"])


    def test_stale_ui_target_is_rejected_before_action_executor(self):
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: False,
            enabled=True,
        )
        result = use_case.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(result.result_code, "ui_target_stale_or_ambiguous_before_dispatch")
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "failed")
        self.executor.execute.assert_not_called()

    def test_use_case_dispatches_through_canonical_action_executor(self):
        engine = Mock()
        engine.execute.return_value = ComputerUseResult(True, "done", {})
        registry = ActionRegistry()
        registry.register(ComputerUseActionExecutor(engine))
        canonical_executor = ActionExecutor(registry)
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=canonical_executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )

        result = use_case.execute(self._request())

        self.assertEqual(result.status, ComputerUseExecutionStatus.UNVERIFIED)
        engine.execute.assert_called_once()
        computer_request = engine.execute.call_args.args[0]
        self.assertEqual(computer_request.action.value, "click")
        self.assertEqual(computer_request.parameters, self.proposal["parameters"])

    def test_trusted_macos_launch_receipt_verifies_exact_postcondition(self):
        proposal = self.store.create(
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
            action="launch_application",
            parameters={"application": "TextEdit"},
            timeout_seconds=2,
            destructive=False,
            idempotency_key="request-1-launch-1",
        )
        self.store.decide(
            proposal["proposal_id"],
            decision="approved",
            expected_digest=proposal["digest"],
        )

        def verified_dispatch(action_request):
            return ActionResult(True, "verified", {
                "verification": {
                    "status": "verified",
                    "method": "system_events_process_state",
                    "source_adapter_id": "macos.accessibility",
                    "action": "launch_application",
                    "application": "TextEdit",
                    "request_id": action_request.request_id,
                    "observed_at": datetime.now(timezone.utc).isoformat(),
                    "property": "running",
                    "expected": "true",
                    "actual": "true",
                },
            })

        self.executor.execute.side_effect = verified_dispatch
        use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            enabled=True,
        )
        request = ComputerUseExecutionRequest(
            proposal_id=proposal["proposal_id"],
            expected_digest=proposal["digest"],
            request_id="request-1",
            conversation_id="a" * 32,
            provider_id="provider-1",
            model_id="model-1",
        )

        result = use_case.execute(request)
        self.assertEqual(result.status, ComputerUseExecutionStatus.SUCCEEDED)
        self.assertEqual(result.result_code, "action_outcome_verified")
        self.assertEqual(self.store.get(proposal["proposal_id"])["status"], "succeeded")

    def test_trusted_postcondition_attestation_is_required_for_succeeded(self):
        evidence = b'{"observed":"expected"}'

        class Registry:
            def resolve(self, capability_id, *, operation, target_kind, read_only=True):
                if (capability_id, operation, target_kind, read_only) != (
                    "ui.accessibility", "observe_ui_text", "application", True
                ):
                    return None
                return SimpleNamespace(adapter_id="ui.accessibility")

            def read_evidence(self, *, request_id, content_ref):
                if (request_id, content_ref) != ("request-1", "evidence-1"):
                    return None
                return evidence

        class Verifier:
            def verify(self, verification_request):
                observed = (
                    datetime.fromisoformat(
                        verification_request.dispatched_at
                    ) + timedelta(seconds=1)
                ).isoformat()
                return ActionOutcomeAttestation(
                    request_id=verification_request.request_id,
                    execution_id=verification_request.execution_id,
                    action=verification_request.action,
                    target_kind=verification_request.target_kind,
                    target_id=verification_request.target_id,
                    parameters_sha256=verification_request.parameters_sha256,
                    source_adapter_id="ui.accessibility",
                    capability_id="ui.accessibility",
                    operation="observe_ui_text",
                    evidence_ref="evidence-1",
                    evidence_sha256=hashlib.sha256(evidence).hexdigest(),
                    observed_at=observed,
                    completeness="complete",
                    trust_class="local_source_untrusted_content",
                    postcondition_id=verification_request.postcondition_id,
                    postcondition_matched=True,
                )

        service = ActionOutcomeVerificationService(Verifier(), Registry())
        verified_use_case = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            outcome_verification_service=service,
            enabled=True,
        )

        result = verified_use_case.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.SUCCEEDED)
        self.assertEqual(result.result_code, "action_outcome_verified")
        self.assertEqual(
            self.store.get(self.proposal["proposal_id"])["status"],
            "succeeded",
        )

    def test_replay_does_not_dispatch_twice(self):
        first = self.use_case.execute(self._request())
        second = self.use_case.execute(self._request())
        self.assertEqual(first.status, ComputerUseExecutionStatus.UNVERIFIED)
        self.assertEqual(second.status, ComputerUseExecutionStatus.CONFLICT)
        self.executor.execute.assert_called_once()

    def test_parent_request_must_belong_to_bound_conversation(self):
        mismatched = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "awaiting_computer_use", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "b" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )
        result = mismatched.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(result.result_code, "parent_conversation_mismatch")
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_identity_mismatch_does_not_consume_approval(self):
        result = self.use_case.execute(self._request(provider_id="other-provider"))
        self.assertEqual(result.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_persisted_record_digest_is_recomputed_before_claim(self):
        path = self.store.base_path / f"{self.proposal['proposal_id']}.json"
        import json
        record = json.loads(path.read_text(encoding="utf-8"))
        record["parameters"]["x"] = 999
        path.write_text(json.dumps(record), encoding="utf-8")
        result = self.use_case.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_cancelled_parent_request_prevents_claim(self):
        cancelled = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: {"status": "cancelled", "computer_use_enabled": True},
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (True, operation()),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )
        result = cancelled.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CANCELLED)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_cancellation_after_claim_but_before_dispatch_is_not_executed(self):
        states = iter(({"status": "awaiting_computer_use", "computer_use_enabled": True}, {"status": "cancelled", "computer_use_enabled": True}))
        guarded = ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=lambda _request_id: next(states),
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=lambda _request_id, operation: (False, None),
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )
        result = guarded.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.CANCELLED)
        record = self.store.get(self.proposal["proposal_id"])
        self.assertEqual(record["status"], "approved")
        self.executor.execute.assert_not_called()

    def test_timeout_is_unknown_and_worker_slot_is_held_until_thread_exits(self):
        started = threading.Event()
        release = threading.Event()
        finished = threading.Event()

        def slow_action(_request):
            started.set()
            release.wait(timeout=5)
            finished.set()
            return ActionResult(True, "late completion")

        self.executor.execute.side_effect = slow_action
        result = self.use_case.execute(self._request())
        self.assertTrue(started.is_set())
        self.assertEqual(result.status, ComputerUseExecutionStatus.UNKNOWN)
        record = self.store.get(self.proposal["proposal_id"])
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(record["execution_result_code"], "execution_timeout_outcome_unknown")
        # The timed-out OS call may still be running; capacity must not be reused.
        second = self.use_case.execute(self._request())
        self.assertEqual(second.status, ComputerUseExecutionStatus.BUSY)
        release.set()
        self.assertTrue(finished.wait(timeout=2))
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "unknown")
        self.executor.execute.assert_called_once()

    def test_unconfirmed_action_failure_is_unknown_not_retried(self):
        self.executor.execute.return_value = ActionResult(False, "adapter failed")
        result = self.use_case.execute(self._request())
        self.assertEqual(result.status, ComputerUseExecutionStatus.UNKNOWN)
        self.assertEqual(self.store.get(self.proposal["proposal_id"])["status"], "unknown")
        self.assertEqual(self.use_case.execute(self._request()).status, ComputerUseExecutionStatus.CONFLICT)
        self.executor.execute.assert_called_once()


    def _request_manager(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        manager = RequestStateManager(RequestStore(temp.name))
        manager.create(
            "request-1",
            "provider-1",
            "original prompt",
            computer_use_enabled=True,
        )
        self.assertTrue(manager.update_status("request-1", "queued"))
        self.assertTrue(manager.update_status("request-1", "running"))
        self.assertTrue(manager.update_status("request-1", "awaiting_computer_use"))
        return manager

    def _use_case_for_request_manager(self, manager, *, request_admission=None):
        return ComputerUseExecutionUseCase(
            approval_store=self.store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=manager.get,
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=request_admission or manager.run_if_computer_use_active,
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )

    def test_cancel_wins_before_execution_admission_and_preserves_approval(self):
        manager = self._request_manager()
        self.assertTrue(manager.cancel("request-1"))

        use_case = self._use_case_for_request_manager(manager)
        result = use_case.execute(self._request())

        self.assertEqual(result.status, ComputerUseExecutionStatus.CANCELLED)
        self.assertEqual(
            self.store.get(self.proposal["proposal_id"])["status"],
            "approved",
        )
        self.executor.execute.assert_not_called()

    def test_execution_admission_wins_concurrent_cancel_race(self):
        manager = self._request_manager()
        claim_entered = threading.Event()
        release_claim = threading.Event()
        cancel_started = threading.Event()
        execution_result = {}
        cancellation_result = {}

        def admission(request_id, operation):
            def claim_while_locked():
                claim_entered.set()
                if not release_claim.wait(timeout=5):
                    raise TimeoutError("test did not release the admission gate")
                return operation()

            return manager.run_if_computer_use_active(request_id, claim_while_locked)

        use_case = self._use_case_for_request_manager(
            manager,
            request_admission=admission,
        )

        def execute():
            execution_result["result"] = use_case.execute(self._request())

        def cancel():
            cancel_started.set()
            cancellation_result["result"] = manager.cancel("request-1")

        execution_thread = threading.Thread(target=execute)
        execution_thread.start()
        self.assertTrue(claim_entered.wait(timeout=2))

        cancellation_thread = threading.Thread(target=cancel)
        cancellation_thread.start()
        self.assertTrue(cancel_started.wait(timeout=2))

        # The admission callback owns the RequestStateManager lock. Releasing
        # it commits the approval claim and durable admission fence before the
        # competing cancellation can inspect the request state.
        release_claim.set()
        execution_thread.join(timeout=5)
        cancellation_thread.join(timeout=5)

        self.assertFalse(execution_thread.is_alive())
        self.assertFalse(cancellation_thread.is_alive())
        self.assertEqual(
            execution_result["result"].status,
            ComputerUseExecutionStatus.UNVERIFIED,
        )
        self.assertIs(cancellation_result["result"], False)
        self.assertIs(
            manager.get("request-1").get("computer_use_execution_admitted"),
            True,
        )
        self.executor.execute.assert_called_once()

    def test_admission_fence_persistence_failure_marks_claim_unknown_without_dispatch(self):
        manager = self._request_manager()
        original_save = manager.store.save

        def fail_admission_fence(request_id, state):
            if state.get("computer_use_execution_admitted") is True:
                raise OSError("simulated request-state persistence failure")
            return original_save(request_id, state)

        use_case = self._use_case_for_request_manager(manager)
        with patch.object(
            manager.store,
            "save",
            side_effect=fail_admission_fence,
        ):
            result = use_case.execute(self._request())

        record = self.store.get(self.proposal["proposal_id"])
        self.assertEqual(result.status, ComputerUseExecutionStatus.UNKNOWN)
        self.assertEqual(record["status"], "unknown")
        self.assertEqual(
            record["execution_result_code"],
            "admission_persistence_failed",
        )
        self.assertIsNone(
            manager.get("request-1").get("computer_use_execution_admitted"),
        )
        self.executor.execute.assert_not_called()

    def test_restart_recovers_admitted_request_and_execution_as_non_replayable(self):
        manager = self._request_manager()
        identity = {
            "expected_digest": self.proposal["digest"],
            "request_id": "request-1",
            "conversation_id": "a" * 32,
            "provider_id": "provider-1",
            "model_id": "model-1",
        }
        admitted, claim = manager.run_if_computer_use_active(
            "request-1",
            lambda: self.store.claim_for_execution(
                self.proposal["proposal_id"],
                **identity,
            ),
        )
        self.assertTrue(admitted)
        self.assertIsInstance(claim, dict)

        restored_store = ComputerUseApprovalStore(self.temp.name, ttl_seconds=60)
        self.assertEqual(restored_store.recover_interrupted_executions(), 1)
        self.assertEqual(
            restored_store.get(self.proposal["proposal_id"])["status"],
            "unknown",
        )

        # Re-open the same durable request-state store used by the original manager.
        restored_manager = RequestStateManager(manager.store)
        self.assertEqual(restored_manager.recover_interrupted_requests(), 1)
        self.assertEqual(restored_manager.get("request-1")["status"], "failed")

        recovered_use_case = ComputerUseExecutionUseCase(
            approval_store=restored_store,
            action_executor=self.executor,
            coordinator=self.coordinator,
            request_state_getter=restored_manager.get,
            conversation_id_for_request=lambda _request_id: "a" * 32,
            request_admission=restored_manager.run_if_computer_use_active,
            target_revalidator=lambda _request_id, _action, _parameters, _timeout: True,
            enabled=True,
        )
        replay = recovered_use_case.execute(self._request())
        self.assertEqual(replay.status, ComputerUseExecutionStatus.CONFLICT)
        self.assertEqual(
            restored_store.get(self.proposal["proposal_id"])["status"],
            "unknown",
        )
        self.executor.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
