import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.actions.computer_use import ComputerUseActionExecutor
from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.actions.registry import ActionRegistry
from agent.computer_use.approval_store import ComputerUseApprovalStore
from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.execution_coordinator import ComputerUseExecutionCoordinator
from agent.computer_use.execution_models import (
    ComputerUseExecutionRequest,
    ComputerUseExecutionStatus,
)
from agent.computer_use.execution_use_case import ComputerUseExecutionUseCase
from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy, ComputerUseRequest
from agent.computer_use.payload_store import ComputerUsePayloadStore
from agent.process_manager import ProcessManager, ProcessResult


class ComputerUsePayloadImportActionIntegrationTests(unittest.TestCase):
    def test_approved_payload_uses_canonical_action_path_and_remains_unverified(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            payload_store = ComputerUsePayloadStore(root / "payloads")
            process_manager = ProcessManager()
            transfer = MacOSPayloadTransfer(
                payload_store,
                process_manager,
                staging_dir=root / "staging",
            )
            payload_bytes = b"approved textual content\n"
            envelope = payload_store.stage(
                data=payload_bytes,
                direction=ComputerUseDataDirection.AGENT_TO_COMPUTER,
                media_type="text/plain",
                source="selected_provider",
                destination="TextEdit",
                request_id="request-1",
            )
            parameters = {
                "payload_ref": envelope.payload_ref,
                "sha256": envelope.sha256,
                "media_type": envelope.media_type,
                "target_application": "TextEdit",
                "payload_source": envelope.source,
            }

            approval_store = ComputerUseApprovalStore(str(root / "approvals"))
            proposal = approval_store.create(
                request_id="request-1",
                conversation_id="c" * 32,
                provider_id="provider-1",
                model_id="model-1",
                action="import_payload",
                parameters=parameters,
                timeout_seconds=10,
                destructive=False,
                idempotency_key="request-1-payload-1",
            )
            approval_store.decide(
                proposal["proposal_id"],
                decision="approved",
                expected_digest=proposal["digest"],
            )

            adapter = MacOSComputerAdapter(
                process_manager=process_manager,
                payload_transfer=transfer,
            )
            engine = ComputerUseEngine(
                adapter,
                ComputerUsePolicy(
                    allowed_actions=frozenset({ComputerUseAction.IMPORT_PAYLOAD}),
                    max_timeout_seconds=120,
                ),
            )
            registry = ActionRegistry()
            registry.register(ComputerUseActionExecutor(engine))
            canonical_executor = ActionExecutor(registry)
            coordinator = ComputerUseExecutionCoordinator(max_concurrent=1, max_pending=0)

            dispatched = {}

            def managed_open(executable, arguments, cwd, timeout_seconds, **kwargs):
                dispatched["request_id"] = ProcessManager.current_request_id()
                dispatched["executable"] = executable
                dispatched["arguments"] = list(arguments)
                staged_path = Path(arguments[-1])
                dispatched["bytes"] = staged_path.read_bytes()
                return ProcessResult(True, "opened", "", "", 0)

            with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
                process_manager, "run", side_effect=managed_open
            ):
                use_case = ComputerUseExecutionUseCase(
                    approval_store=approval_store,
                    action_executor=canonical_executor,
                    coordinator=coordinator,
                    request_state_getter=lambda _request_id: {
                        "status": "awaiting_computer_use",
                        "computer_use_enabled": True,
                    },
                    conversation_id_for_request=lambda _request_id: "c" * 32,
                    request_admission=lambda _request_id, operation: (True, operation()),
                    enabled=True,
                )
                try:
                    result = use_case.execute(
                        ComputerUseExecutionRequest(
                            proposal_id=proposal["proposal_id"],
                            expected_digest=proposal["digest"],
                            request_id="request-1",
                            conversation_id="c" * 32,
                            provider_id="provider-1",
                            model_id="model-1",
                        )
                    )
                finally:
                    coordinator.shutdown(wait=True)

            self.assertEqual(result.status, ComputerUseExecutionStatus.UNKNOWN)
            self.assertEqual(result.result_code, "action_result_unconfirmed")
            self.assertEqual(approval_store.get(proposal["proposal_id"])["status"], "unknown")
            self.assertEqual(dispatched["request_id"], "request-1")
            self.assertEqual(dispatched["executable"], "open")
            self.assertEqual(dispatched["arguments"][:2], ["-a", "TextEdit"])
            self.assertEqual(dispatched["bytes"], payload_bytes)
            self.assertFalse(result.result_data)
            payload_store.close()
            transfer.close()

    def test_payload_import_proposal_rejects_media_mime(self):
        adapter = MacOSComputerAdapter(payload_transfer=object())
        request = ComputerUseRequest(
            action=ComputerUseAction.IMPORT_PAYLOAD,
            parameters={
                "payload_ref": "opaque-ref",
                "sha256": "a" * 64,
                "media_type": "image/png",
                "target_application": "TextEdit",
                "payload_source": "selected_provider",
            },
        )
        self.assertEqual(
            adapter.validate_proposal_request(request),
            "Payload MIME type is not supported by text-only Computer Use",
        )

    def test_payload_import_proposal_requires_exact_bound_fields(self):
        adapter = MacOSComputerAdapter(payload_transfer=object())
        request = ComputerUseRequest(
            action=ComputerUseAction.IMPORT_PAYLOAD,
            parameters={
                "payload_ref": "opaque-ref",
                "sha256": "a" * 64,
                "media_type": "image/png",
                "target_application": "Preview",
                "unapproved_extra": True,
            },
        )
        self.assertEqual(
            adapter.validate_proposal_request(request),
            "Payload import parameters contain unexpected or missing fields",
        )


if __name__ == "__main__":
    unittest.main()
