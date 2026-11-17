import tempfile
import unittest
import unittest.mock
from types import SimpleNamespace
from unittest.mock import Mock

from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
from agent.computer_use.terminal import TerminalProcessBoundary
from core.agent_container import container


class AgentContainerComputerUseCompositionTests(unittest.TestCase):
    def test_request_manager_uses_container_terminal_payload_cleanup(self):
        from core.agent_container import AgentContainer

        callback = container.request_manager._on_terminal
        self.assertIs(callback.__self__, container)
        self.assertIs(
            callback.__func__,
            AgentContainer._on_request_terminal,
        )
        completion_callback = container.request_manager._before_complete
        self.assertIs(completion_callback.__self__, container)
        self.assertIs(
            completion_callback.__func__,
            AgentContainer._before_request_completion,
        )
        preparation_callback = container.request_manager._prepare_complete
        self.assertIs(preparation_callback.__self__, container)
        self.assertIs(
            preparation_callback.__func__,
            AgentContainer._prepare_request_completion,
        )
        self.assertIs(
            container.request_worker._prepare_computer_use_completion.__self__,
            container,
        )
        self.assertIs(
            container.request_worker._prepare_computer_use_completion.__func__,
            AgentContainer._prepare_request_completion,
        )
        self.assertIs(container.computer_use_disclosure_service._payloads, container.computer_use_payload_store)

    def test_container_composes_durable_task_evidence_store(self):
        from agent.computer_use.task_completion_evidence_store import TaskCompletionEvidenceStore
        from agent.computer_use.task_completion_attestation_store import TaskCompletionAttestationStore
        from agent.computer_use.task_postcondition_verifier import TaskPostconditionVerifier
        from agent.computer_use.task_completion_finalizer import TaskCompletionFinalizer
        from agent.computer_use.task_postcondition_evidence_capture import TaskPostconditionEvidenceCapture

        expected_root = container.computer_use_session_store.base_path.parent
        expected_path = expected_root / "computer_use_task_evidence"
        expected_attestation_path = expected_root / "computer_use_task_attestations"
        self.assertIsInstance(
            container.computer_use_task_evidence_store,
            TaskCompletionEvidenceStore,
        )
        self.assertEqual(container.computer_use_task_evidence_store.base_path, expected_path)
        self.assertIsInstance(
            container.computer_use_task_postcondition_verifier,
            TaskPostconditionVerifier,
        )
        self.assertIs(
            container.computer_use_task_postcondition_verifier._store,
            container.computer_use_task_evidence_store,
        )
        self.assertIsInstance(
            container.computer_use_task_attestation_store,
            TaskCompletionAttestationStore,
        )
        self.assertEqual(
            container.computer_use_task_attestation_store.base_path,
            expected_attestation_path,
        )
        self.assertIsInstance(
            container.computer_use_task_postcondition_evidence_capture,
            TaskPostconditionEvidenceCapture,
        )
        self.assertIsInstance(
            container.computer_use_task_completion_finalizer,
            TaskCompletionFinalizer,
        )
        self.assertIs(
            container.computer_use_task_completion_finalizer._evidence_capture,
            container.computer_use_task_postcondition_evidence_capture,
        )
        self.assertIs(
            container.computer_use_session_store._completion_attestation_store,
            container.computer_use_task_attestation_store,
        )

    def test_terminal_callback_delegates_to_container_payload_cleanup(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.request_manager = Mock()
        instance.request_manager.get.return_value = {"computer_use_enabled": False}
        instance.cleanup_computer_use_payloads_for_request = Mock(return_value=4)

        self.assertEqual(AgentContainer._on_request_terminal(instance, "request-1"), 4)
        instance.cleanup_computer_use_payloads_for_request.assert_called_once_with("request-1")

    def test_terminal_callback_preserves_generated_assets_after_success(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.request_manager = Mock()
        instance.request_manager.get.return_value = {
            "computer_use_enabled": False, "status": "completed"
        }
        instance.chat_asset_manager = Mock()
        instance.cleanup_computer_use_payloads_for_request = Mock(return_value=0)

        self.assertEqual(AgentContainer._on_request_terminal(instance, "request-1"), 0)
        instance.chat_asset_manager.clear_request.assert_called_once_with(
            "request-1", purpose="input"
        )

    def test_terminal_callback_clears_all_transient_assets_after_failure_or_cancellation(self):
        from core.agent_container import AgentContainer

        for terminal_status in ("failed", "cancelled"):
            with self.subTest(status=terminal_status):
                instance = AgentContainer.__new__(AgentContainer)
                instance.request_manager = Mock()
                instance.request_manager.get.return_value = {
                    "computer_use_enabled": False, "status": terminal_status
                }
                instance.chat_asset_manager = Mock()
                instance.cleanup_computer_use_payloads_for_request = Mock(return_value=0)

                self.assertEqual(
                    AgentContainer._on_request_terminal(instance, "request-1"), 0
                )
                instance.chat_asset_manager.clear_request.assert_called_once_with("request-1")

    def test_registering_approval_store_replays_durable_terminal_cleanup(self):
        from pathlib import Path
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance._computer_use_approval_stores = {}
        instance.request_manager = Mock()
        store = SimpleNamespace(
            base_path=Path("/tmp/myagent-approval-store-registration"),
            cancel_unconsumed_for_request=Mock(),
            cancel_unconsumed_operations_for_request=Mock(),
        )

        AgentContainer._register_computer_use_approval_store(instance, store)
        instance.request_manager.reconcile_terminal_requests.assert_called_once_with()
        self.assertIs(
            instance._computer_use_approval_stores[str(store.base_path.absolute())],
            store,
        )
        AgentContainer._register_computer_use_approval_store(instance, store)
        instance.request_manager.reconcile_terminal_requests.assert_called_once_with()

    def test_terminal_callback_cancels_unconsumed_approval_records_before_session_reconcile(self):
        from pathlib import Path
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.request_manager = Mock()
        instance.request_manager.get.return_value = {
            "request_id": "request-terminal",
            "computer_use_enabled": True,
            "status": "rejected",
        }
        instance.computer_use_session_store = Mock()
        instance.cleanup_computer_use_payloads_for_request = Mock(return_value=0)
        store = Mock()
        instance._computer_use_approval_stores = {str(Path("/tmp/approval-store")): store}

        with unittest.mock.patch(
            "core.agent_container.reconcile_terminal_request_session"
        ) as reconcile:
            AgentContainer._on_request_terminal(instance, "request-terminal")

        store.cancel_unconsumed_for_request.assert_called_once_with("request-terminal")
        store.cancel_unconsumed_operations_for_request.assert_called_once_with("request-terminal")
        reconcile.assert_called_once_with(
            instance.computer_use_session_store,
            instance.request_manager.get.return_value,
        )
        instance.cleanup_computer_use_payloads_for_request.assert_called_once_with("request-terminal")

    def test_terminal_callback_does_not_terminalize_session_if_approval_cleanup_fails(self):
        from pathlib import Path
        from unittest.mock import patch
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.request_manager = Mock()
        instance.request_manager.get.return_value = {
            "request_id": "request-terminal",
            "computer_use_enabled": True,
            "status": "rejected",
        }
        instance.computer_use_session_store = Mock()
        instance.cleanup_computer_use_payloads_for_request = Mock(return_value=0)
        store = Mock()
        store.cancel_unconsumed_operations_for_request.side_effect = OSError("storage unavailable")
        instance._computer_use_approval_stores = {str(Path("/tmp/approval-store")): store}

        with patch("core.agent_container.reconcile_terminal_request_session") as reconcile:
            with self.assertRaisesRegex(RuntimeError, "terminal reconciliation or cleanup failed"):
                AgentContainer._on_request_terminal(instance, "request-terminal")

        reconcile.assert_not_called()
        instance.cleanup_computer_use_payloads_for_request.assert_called_once_with("request-terminal")

    def test_container_registers_exact_workspace_evidence_adapter(self):
        from agent.computer_use.capability import CapabilityAccessMode

        adapter = container.computer_use_workspace_evidence_adapter
        registration = container.computer_use_capability_registry.resolve(
            "workspace.files",
            operation="read_text_file",
            target_kind="workspace",
            read_only=True,
        )

        self.assertIsNotNone(registration)
        self.assertIs(registration.adapter, adapter)
        self.assertEqual(registration.adapter_id, "workspace.filesystem")
        self.assertEqual(registration.capability.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertFalse(hasattr(adapter, "execute"))

    def test_container_registers_exact_read_only_process_evidence_adapter(self):
        from agent.computer_use.capability import CapabilityAccessMode

        adapter = container.computer_use_process_evidence_adapter
        registration = container.computer_use_capability_registry.resolve(
            "process.terminal",
            operation="read_terminal_results",
            target_kind="request",
            read_only=True,
        )

        self.assertIsNotNone(registration)
        self.assertIs(registration.adapter, adapter)
        self.assertEqual(registration.adapter_id, "process.manager")
        self.assertEqual(registration.capability.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertFalse(hasattr(adapter, "execute"))
        self.assertNotIn(
            ComputerUseAction.RUN_PROCESS,
            container.computer_use_engine._policy.allowed_actions,
        )

    def test_container_registers_generic_read_only_local_application_adapter(self):
        from agent.computer_use.capability import CapabilityAccessMode

        adapter = container.computer_use_local_application_adapter
        registration = container.computer_use_capability_registry.resolve(
            "local_application.read_only",
            operation="read_application_state",
            target_kind="application",
            read_only=True,
        )

        self.assertIsNotNone(registration)
        self.assertIs(registration.adapter, adapter)
        self.assertEqual(registration.adapter_id, "local_application.integration")
        self.assertEqual(registration.capability.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertFalse(hasattr(adapter, "execute"))
        self.assertFalse(adapter.discover()["available"])

    def test_container_registers_generic_read_only_ide_adapter(self):
        from agent.computer_use.capability import CapabilityAccessMode

        adapter = container.computer_use_ide_integration_adapter
        registration = container.computer_use_capability_registry.resolve(
            "ide.read_only",
            operation="read_diagnostics",
            target_kind="workspace",
            read_only=True,
        )

        self.assertIsNotNone(registration)
        self.assertIs(registration.adapter, adapter)
        self.assertEqual(registration.adapter_id, "ide.integration")
        self.assertEqual(registration.capability.access_mode, CapabilityAccessMode.READ_ONLY)
        self.assertFalse(hasattr(adapter, "execute"))
        self.assertFalse(adapter.discover()["available"])

    def test_container_composes_operation_action_executor_without_process_gate(self):
        from agent.computer_use.operation_action_execution import OperationActionExecutionUseCase
        from agent.computer_use.operation_evidence_store import OperationEvidenceStore
        from agent.computer_use.approval_store import ComputerUseApprovalStore

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        approval_store = ComputerUseApprovalStore(temp.name)
        use_case = container.build_operation_action_execution_use_case(
            approval_store=approval_store,
            conversation_id_for_request=lambda request_id: "c" * 32,
        )

        self.assertIsInstance(use_case, OperationActionExecutionUseCase)
        self.assertIsInstance(use_case._operation_evidence_store, OperationEvidenceStore)
        self.assertFalse(hasattr(use_case, "enabled"))
        registration = container.computer_use_capability_registry.resolve(
            "ui.accessibility",
            operation="verify_application_state",
            target_kind="application",
            read_only=True,
        )
        self.assertIsNotNone(registration)
        self.assertIs(registration.adapter, container.computer_use_adapter)
        discovery = container.computer_use_capability_registry.resolve(
            "ui.accessibility",
            operation="discover_running_applications",
            target_kind="desktop",
            read_only=True,
        )
        self.assertIsNotNone(discovery)
        self.assertIs(discovery.adapter, container.computer_use_adapter)
        self.assertNotIn(
            "OBSERVE_RUNNING_APPLICATIONS",
            container.computer_use_engine.allowed_operation_action_types,
        )

    def test_operation_runtime_receives_native_input_without_bypassing_engine_policy(self):
        from agent.computer_use.action_descriptor_catalogue import (
            BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )
        from agent.computer_use.approval_store import ComputerUseApprovalStore

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        use_case = container.build_operation_action_execution_use_case(
            approval_store=ComputerUseApprovalStore(temp.name),
            conversation_id_for_request=lambda request_id: "c" * 32,
            catalogue=BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE,
        )

        click_spec = BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE.get("CLICK")
        binding = use_case._runtime_registry.resolve(click_spec)

        self.assertIsNotNone(binding)
        self.assertIn("ui.native.input", binding.capabilities)
        self.assertIn("medium", binding.risk_classes)
        descriptor = {
            "parameters": {
                "target": {
                    "observation_ref": "o" * 43,
                    "application_id": "com.example.editor",
                    "window_id": "Document",
                    "element_id": "consent-checkbox",
                }
            }
        }
        self.assertFalse(binding.authorize(click_spec, {}, {}, descriptor))
        self.assertNotIn(
            ComputerUseAction.CLICK,
            container.computer_use_engine._policy.allowed_actions,
        )

    def test_container_composes_operation_terminal_verifier_without_process_gate(self):
        from agent.computer_use.operation_terminal_verification import OperationTerminalVerificationUseCase
        from agent.computer_use.approval_store import ComputerUseApprovalStore

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        approval_store = ComputerUseApprovalStore(temp.name)
        use_case = container.build_operation_terminal_verification_use_case(
            approval_store=approval_store,
            conversation_id_for_request=lambda request_id: "c" * 32,
        )

        self.assertIsInstance(use_case, OperationTerminalVerificationUseCase)
        self.assertIs(use_case._verifier, container.computer_use_adapter)
        self.assertIs(use_case._capability_registry, container.computer_use_capability_registry)
        action_use_case = container.build_operation_action_execution_use_case(
            approval_store=approval_store,
            conversation_id_for_request=lambda request_id: "c" * 32,
        )
        self.assertIs(action_use_case._operation_evidence_store, use_case._evidence_store)
        self.assertFalse(hasattr(use_case, "enabled"))
        self.assertFalse(hasattr(action_use_case, "enabled"))

    def test_macos_adapter_receives_workspace_scoped_process_boundary(self):
        adapter = container.computer_use_engine._adapter

        self.assertIsInstance(adapter._terminal_boundary, TerminalProcessBoundary)
        self.assertIs(adapter._terminal_boundary._process_manager, container.process_manager)
        self.assertIs(adapter._terminal_boundary._workspace_manager, container.workspace_manager)

    def test_container_closes_payload_resources_on_shutdown(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.process_manager = Mock()
        instance.computer_use_payload_transfer = Mock()
        instance.computer_use_payload_store = Mock()
        instance.computer_use_disclosure_store = Mock()

        instance.close()

        instance.process_manager.cancel_all.assert_called_once_with()
        instance.computer_use_payload_transfer.close.assert_called_once_with()
        instance.computer_use_payload_store.close.assert_called_once_with()

    def test_container_restarts_payload_resources_after_lifespan_shutdown(self):
        from core.agent_container import AgentContainer
        from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
        from agent.computer_use.payload_store import ComputerUsePayloadStore
        from agent.computer_use.disclosure_store import ComputerUseDisclosureStore
        from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
        from agent.computer_use.operation_target_resolution import OperationTargetResolver
        from agent.computer_use.visual_evidence_store import VisualEvidenceStore

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        instance = AgentContainer.__new__(AgentContainer)
        instance._payload_resources_closed = True
        from agent.process_manager import ProcessManager

        instance.process_manager = ProcessManager()
        instance.computer_use_operation_target_resolver = OperationTargetResolver(
            ObservationSnapshotRegistry(),
            VisualEvidenceStore(),
        )
        previous_store = Mock()
        previous_transfer = Mock()
        previous_store.close.return_value = True
        previous_transfer.close.return_value = True
        instance.computer_use_payload_store = previous_store
        instance.computer_use_payload_transfer = previous_transfer
        instance.computer_use_disclosure_store = ComputerUseDisclosureStore(temp.name)
        instance.computer_use_engine = SimpleNamespace(
            _adapter=SimpleNamespace(_payload_transfer=previous_transfer)
        )

        instance.start_computer_use_payload_resources()

        previous_transfer.close.assert_called_once_with()
        previous_store.close.assert_called_once_with()

        self.assertIsInstance(instance.computer_use_payload_store, ComputerUsePayloadStore)
        self.assertIsInstance(instance.computer_use_payload_transfer, MacOSPayloadTransfer)
        self.assertIs(
            instance.computer_use_native_input._resolver,
            instance.computer_use_operation_target_resolver,
        )
        self.assertIs(
            instance.computer_use_engine._adapter._payload_transfer,
            instance.computer_use_payload_transfer,
        )
        self.assertIs(instance.computer_use_disclosure_service._payloads, instance.computer_use_payload_store)
        self.assertIs(instance.computer_use_disclosure_service._disclosures, instance.computer_use_disclosure_store)
        instance.close()

    def test_container_exposes_expiry_cleanup_for_both_payload_layers(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.computer_use_payload_store = Mock()
        instance.computer_use_payload_transfer = Mock()
        instance.computer_use_payload_store.cleanup.return_value = 2
        instance.computer_use_payload_transfer.cleanup_expired.return_value = 3
        instance.request_manager = Mock()
        instance.process_manager = Mock()

        self.assertEqual(instance.cleanup_expired_computer_use_payloads(), (2, 3))
        instance.request_manager.retry_terminal_cleanup.assert_called_once_with()
        instance.process_manager.cleanup_expired_terminal_results.assert_called_once_with()

    def test_container_cleans_source_but_retains_app_staged_copy_until_ttl(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance.computer_use_payload_store = Mock()
        instance.computer_use_payload_transfer = Mock()
        instance.computer_use_disclosure_store = Mock()
        instance.computer_use_observation_registry = Mock()
        instance.computer_use_capability_registry = Mock()
        instance.process_manager = Mock()
        instance.computer_use_payload_store.cleanup_request.return_value = 2

        self.assertEqual(
            instance.cleanup_computer_use_payloads_for_request("request-1"),
            2,
        )
        instance.computer_use_payload_store.cleanup_request.assert_called_once_with("request-1")
        instance.computer_use_disclosure_store.cancel_unconsumed_for_request.assert_called_once_with("request-1")
        instance.process_manager.clear_terminal_results.assert_called_once_with("request-1")
        instance.computer_use_observation_registry.clear_request.assert_called_once_with("request-1")
        instance.computer_use_capability_registry.clear_request.assert_called_once_with("request-1")
        # open -a may return before the target application has finished reading
        # its staged file; only the bounded TTL sweep may remove it automatically.
        instance.computer_use_payload_transfer.cleanup_request.assert_not_called()

    def test_restart_refuses_to_replace_temp_indexes_when_cleanup_fails(self):
        from core.agent_container import AgentContainer

        instance = AgentContainer.__new__(AgentContainer)
        instance._payload_resources_closed = True
        old_store = Mock()
        old_transfer = Mock()
        old_store.close.return_value = True
        old_transfer.close.return_value = False
        instance.computer_use_payload_store = old_store
        instance.computer_use_payload_transfer = old_transfer

        with self.assertRaisesRegex(RuntimeError, "could not be safely closed"):
            instance.start_computer_use_payload_resources()

        self.assertIs(instance.computer_use_payload_store, old_store)
        self.assertIs(instance.computer_use_payload_transfer, old_transfer)
        old_transfer.close.assert_called_once_with()
        old_store.close.assert_called_once_with()

    def test_chat_policy_keeps_destructive_and_process_actions_disabled(self):
        engine = container.computer_use_engine

        for action in (ComputerUseAction.CLOSE_APPLICATION, ComputerUseAction.RUN_PROCESS):
            with self.subTest(action=action):
                error = engine.validate_request(
                    ComputerUseRequest(
                        action=action,
                        parameters=(
                            {"application": "Calculator"}
                            if action is ComputerUseAction.CLOSE_APPLICATION
                            else {"executable": "flutter", "arguments": [], "cwd": "."}
                        ),
                        destructive=action is ComputerUseAction.CLOSE_APPLICATION,
                        confirmation_required=action is ComputerUseAction.CLOSE_APPLICATION,
                    )
                )
                self.assertEqual(error, "Computer-use action is not allowed")

    def test_non_destructive_policy_actions_are_explicitly_allowlisted(self):
        policy = container.computer_use_engine._policy

        for action in (
            ComputerUseAction.CLICK,
            ComputerUseAction.TYPE_TEXT,
            ComputerUseAction.PRESS_KEY,
        ):
            with self.subTest(action=action):
                self.assertNotIn(action, policy.allowed_actions)
                self.assertNotIn(action.name, container.computer_use_engine.allowed_operation_action_types)

        self.assertEqual(
            policy.allowed_actions,
            frozenset({
                ComputerUseAction.LAUNCH_APPLICATION,
                ComputerUseAction.FOCUS_APPLICATION,
                ComputerUseAction.OBSERVE_UI_TEXT,
                ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS,
                ComputerUseAction.IMPORT_PAYLOAD,
            }),
        )


if __name__ == "__main__":
    unittest.main()
