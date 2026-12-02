import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from agent.inference.runtime_packages import PlatformTarget


class ApplicationLifespanTests(unittest.TestCase):
    def test_release_configuration_is_composed_before_startup_recovery(self):
        from main import app

        target = PlatformTarget("darwin", "arm64", "cpu", "generic")
        controller = SimpleNamespace(recover=lambda: "active")

        def configure(*, target, primary_runtime_id):
            self.assertEqual(target, target_expected)
            self.assertEqual(primary_runtime_id, "llama.cpp-cli")
            app.state.runtime_activation_controller = controller

        target_expected = target
        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

        with (
            patch.dict(os.environ, {"MYAGENT_PRIMARY_RUNTIME_ID": "llama.cpp-cli"}),
            patch.object(
                app.state.runtime_consent_candidate_provider,
                "activation_target",
                return_value=target,
            ),
            patch("main.configure_release_runtime_activation", side_effect=configure) as compose,
            patch("main.reconcile_terminal_conversation_turns"),
            patch("main.approval_store.recover_interrupted_executions", return_value=0),
            patch("main.workspace_operation_store.recover_interrupted_executions", return_value=0),
            patch("main.approval_store.recover_interrupted_operations", return_value=0),
            patch("main.container.computer_use_session_store.recover_interrupted"),
            patch("main.container.request_manager.recover_interrupted_requests"),
            patch("main.container.computer_use_disclosure_store.recover_interrupted_releases"),
            patch("main.container.cleanup_expired_computer_use_payloads"),
            patch("main.container.start_computer_use_payload_resources"),
            patch("main.container.close"),
            patch("main.recover_runtime_installations_at_startup", new_callable=AsyncMock),
            TestClient(app),
        ):
            self.assertIs(app.state.runtime_activation_controller, controller)
            self.assertEqual(app.state.runtime_activation_recovery_status, "active")
            self.assertIsNone(app.state.runtime_activation_recovery_error)

        compose.assert_called_once_with(
            target=target, primary_runtime_id="llama.cpp-cli"
        )
        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_lifecycle_started = False

    def test_missing_release_inputs_keep_activation_apis_fail_closed(self):
        from main import app

        app.state.runtime_activation_controller = None
        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

        with (
            patch.object(
                app.state.runtime_consent_candidate_provider,
                "activation_target",
                side_effect=RuntimeError("release inputs unavailable"),
            ),
            patch("main.reconcile_terminal_conversation_turns"),
            patch("main.approval_store.recover_interrupted_executions", return_value=0),
            patch("main.workspace_operation_store.recover_interrupted_executions", return_value=0),
            patch("main.approval_store.recover_interrupted_operations", return_value=0),
            patch("main.container.computer_use_session_store.recover_interrupted"),
            patch("main.container.request_manager.recover_interrupted_requests"),
            patch("main.container.computer_use_disclosure_store.recover_interrupted_releases"),
            patch("main.container.cleanup_expired_computer_use_payloads"),
            patch("main.container.start_computer_use_payload_resources"),
            patch("main.container.close"),
            patch("main.recover_runtime_installations_at_startup", new_callable=AsyncMock),
            TestClient(app),
        ):
            self.assertIsNone(app.state.runtime_activation_controller)
            self.assertEqual(
                app.state.runtime_activation_recovery_error,
                "release_composition_unavailable",
            )
            self.assertEqual(app.state.runtime_activation_recovery_status, "failed")

        app.state.runtime_activation_recovery_error = None
        app.state.runtime_activation_recovery_status = "not_configured"
        app.state.runtime_activation_lifecycle_started = False

    def test_startup_reconciles_recovered_task_conversations(self):
        from main import app

        with (
            patch("main.reconcile_terminal_conversation_turns") as reconcile,
            patch(
                "main.approval_store.recover_interrupted_executions", return_value=0
            ) as recover,
            patch("main.workspace_operation_store.recover_interrupted_executions", return_value=0),
            patch("main.recover_runtime_installations_at_startup", new_callable=AsyncMock),
            TestClient(app),
        ):
            pass

        recover.assert_called_once_with()
        reconcile.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
