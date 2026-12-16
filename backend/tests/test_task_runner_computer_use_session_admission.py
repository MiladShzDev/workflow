import asyncio
import tempfile
import unittest
from pathlib import Path
from threading import Event, Thread
from unittest.mock import Mock, patch

from agent.computer_use.session_lifecycle import reconcile_terminal_request_session
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore
from agent.task_runner import TaskRunner


class TaskRunnerComputerUseSessionAdmissionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.request_manager = RequestStateManager(RequestStore(str(root / "requests")))
        self.session_store = ComputerUseSessionStore(root / "sessions")
        self.runner = TaskRunner(
            workspace_manager=Mock(),
            orchestrator=Mock(),
            planner=Mock(),
            request_worker=Mock(timeout_seconds=180),
            context=Mock(),
            request_manager=self.request_manager,
            intent_integration=Mock(),
            computer_use_session_store=self.session_store,
        )

    def tearDown(self):
        self.temp.cleanup()

    async def test_task_admission_creates_durable_session_bound_to_request_identity(self):
        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
            computer_use_postconditions=[{
                "condition": "application_running",
                "application_id": "Calculator",
            }],
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "queued")
        request_id = result["id"]
        request = self.request_manager.get(request_id)
        session = self.session_store.find_by_request(request_id)

        self.assertIsNotNone(session)
        self.assertEqual(session["request_id"], request_id)
        self.assertEqual(session["conversation_id"], "c" * 32)
        self.assertEqual(session["provider_id"], "provider-local")
        self.assertEqual(session["model_id"], "model-local")
        self.assertEqual(session["provider_fingerprint"], "a" * 64)
        self.assertEqual(session["status"], "created")
        manifest = session["task_postcondition_manifest"]
        self.assertEqual(manifest["verification_status"], "ready")
        self.assertEqual(manifest["postconditions"][0]["condition"], "application_running")
        self.assertEqual(manifest["postconditions"][0]["application_id"], "Calculator")
        self.assertEqual(manifest, request["computer_use_task_postcondition_manifest"])
        self.assertLessEqual(
            session["deadline_at"],
            request["deadline_at"],
        )
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    async def test_task_admission_derives_manifest_for_exact_supported_application_intent(self):
        result = await self.runner.run(
            "Open TextEdit",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertTrue(result["success"])
        request = self.request_manager.get(result["id"])
        session = self.session_store.find_by_request(result["id"])
        self.assertIsNotNone(session)
        manifest = request["computer_use_task_postcondition_manifest"]
        self.assertEqual(manifest["verification_status"], "ready")
        self.assertEqual(
            manifest["postconditions"],
            [{
                "condition": "application_running",
                "application_id": "com.apple.TextEdit",
                "verifier_id": manifest["postconditions"][0]["verifier_id"],
                "evidence_source": manifest["postconditions"][0]["evidence_source"],
            }],
        )
        self.assertEqual(session["task_postcondition_manifest"], manifest)
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    async def test_observation_task_manifest_requires_observe_application_tool(self):
        result = await self.runner.run(
            "Observe the visible UI text in TextEdit.",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertTrue(result["success"])
        request = self.request_manager.get(result["id"])
        session = self.session_store.find_by_request(result["id"])
        manifest = request["computer_use_task_postcondition_manifest"]
        self.assertEqual(
            manifest["postconditions"][0]["required_tool"],
            "observe_application",
        )
        self.assertEqual(session["task_postcondition_manifest"], manifest)
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    async def test_compound_interaction_admission_separates_observation_scope(self):
        task = "برنامه TextEdit را باز کن و داخل پنجره برنامه focus کن و بنوی سلام"
        result = await self.runner.run(
            task,
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertTrue(result["success"])
        request = self.request_manager.get(result["id"])
        session = self.session_store.find_by_request(result["id"])
        manifest = request["computer_use_task_postcondition_manifest"]
        self.assertEqual(manifest["observation_targets"], ["com.apple.TextEdit"])
        self.assertEqual(manifest["postconditions"], [])
        self.assertEqual(manifest["verification_status"], "unverifiable")
        self.assertEqual(session["task_postcondition_manifest"], manifest)
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    def test_session_admission_rejects_custom_request_mapping_before_field_access(self):
        request_id = "request-session-admission-custom-mapping"
        self.request_manager.create(
            request_id,
            "provider-local",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        state = self.request_manager.get(request_id)

        class CustomRequest(dict):
            def get(self, key, default=None):
                raise AssertionError("custom Request mapping accessor executed")

        with (
            patch.object(self.session_store, "create") as create_session,
            self.assertRaisesRegex(RuntimeError, "Request state is unavailable"),
        ):
            self.runner._create_task_computer_use_session_from_state(
                request_id, CustomRequest(state), self.session_store, None,
            )

        create_session.assert_not_called()
        self.assertIsNone(self.session_store.find_by_request(request_id))

    def test_session_admission_rejects_untrusted_embedded_request_identity_before_comparison(self):
        request_id = "request-session-admission-exact-identity"
        self.request_manager.create(
            request_id,
            "provider-local",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        state = self.request_manager.get(request_id)

        class EqualityBomb:
            compared = False

            def __eq__(self, other):
                self.compared = True
                raise RuntimeError("custom Request identity comparison executed")

            def __ne__(self, other):
                self.compared = True
                raise RuntimeError("custom Request identity comparison executed")

        bomb = EqualityBomb()
        state["request_id"] = bomb
        with (
            patch.object(self.session_store, "create") as create_session,
            self.assertRaisesRegex(RuntimeError, "Request state is unavailable"),
        ):
            self.runner._create_task_computer_use_session_from_state(
                request_id, state, self.session_store, None,
            )

        self.assertFalse(bomb.compared)
        create_session.assert_not_called()
        self.assertIsNone(self.session_store.find_by_request(request_id))

    def test_session_admission_rejects_malformed_provider_binding_before_session_creation(self):
        request_id = "request-session-admission-provider-type"
        self.request_manager.create(
            request_id,
            "provider-local",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        state = self.request_manager.get(request_id)
        state["computer_use_provider_id"] = object()

        with (
            patch.object(self.session_store, "create") as create_session,
            self.assertRaisesRegex(RuntimeError, "Request binding is invalid"),
        ):
            self.runner._create_task_computer_use_session_from_state(
                request_id, state, self.session_store, None,
            )

        create_session.assert_not_called()
        self.assertIsNone(self.session_store.find_by_request(request_id))

    def test_session_creation_is_serialized_with_request_terminalization(self):
        request_id = "request-session-admission-terminal-race"
        self.request_manager.create(
            request_id,
            "provider-local",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        terminal_sessions = []

        def reconcile_terminal(request_key):
            terminal_request = self.request_manager.get(request_key)
            terminal_sessions.append(
                reconcile_terminal_request_session(self.session_store, terminal_request)
            )

        self.request_manager._on_terminal = reconcile_terminal
        create_entered = Event()
        release_create = Event()
        terminalization_started = Event()
        terminalization_finished = Event()
        terminalization_results = []
        thread_errors = []
        original_create = self.session_store.create

        def blocked_create(snapshot, *, idempotency_key):
            create_entered.set()
            if not release_create.wait(5):
                raise TimeoutError("test did not release Session creation")
            return original_create(snapshot, idempotency_key=idempotency_key)

        def create_session():
            try:
                self.runner._create_task_computer_use_session(request_id)
            except Exception as exc:  # noqa: BLE001 - collect thread failures for assertion.
                thread_errors.append(exc)

        def terminalize_request():
            terminalization_started.set()
            try:
                terminalization_results.append(
                    self.request_manager.update_status(request_id, "failed")
                )
            except Exception as exc:  # noqa: BLE001 - collect thread failures for assertion.
                thread_errors.append(exc)
            finally:
                terminalization_finished.set()

        with patch.object(self.session_store, "create", side_effect=blocked_create):
            create_thread = Thread(target=create_session)
            create_thread.start()
            self.assertTrue(create_entered.wait(2))

            terminalization_thread = Thread(target=terminalize_request)
            terminalization_thread.start()
            self.assertTrue(terminalization_started.wait(2))
            # Terminalization must wait for the in-lock durable Session creation.
            self.assertFalse(terminalization_finished.wait(0.05))
            release_create.set()

            create_thread.join(2)
            terminalization_thread.join(2)

        self.assertFalse(create_thread.is_alive())
        self.assertFalse(terminalization_thread.is_alive())
        self.assertEqual(thread_errors, [])
        self.assertEqual(terminalization_results, [True])
        self.assertEqual(len(terminal_sessions), 1)
        self.assertIsNotNone(terminal_sessions[0])
        self.assertEqual(terminal_sessions[0]["status"], "failed")
        self.assertEqual(
            self.request_manager.get(request_id)["status"],
            "failed",
        )

    def test_session_admission_rejects_terminal_request_before_session_creation(self):
        request_id = "request-session-admission-already-terminal"
        self.request_manager.create(
            request_id,
            "provider-local",
            "Open Calculator",
            computer_use_enabled=True,
            conversation_id="c" * 32,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        self.assertTrue(self.request_manager.update_status(request_id, "failed"))

        with (
            patch.object(self.session_store, "create") as create_session,
            self.assertRaisesRegex(
                RuntimeError,
                "no longer eligible for Session admission",
            ),
        ):
            self.runner._create_task_computer_use_session(request_id)

        create_session.assert_not_called()
        self.assertIsNone(self.session_store.find_by_request(request_id))
        self.assertEqual(self.request_manager.get(request_id)["status"], "failed")

    async def test_unsupported_task_postcondition_is_rejected_before_request_creation(self):
        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
            computer_use_postconditions=[{
                "condition": "file_was_written",
                "application_id": "TextEdit",
            }],
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "invalid_request")
        self.assertEqual(self.request_manager.requests, {})

    async def test_missing_task_postconditions_are_persisted_as_unverifiable(self):
        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )
        self.assertTrue(result["success"])
        session = self.session_store.find_by_request(result["id"])
        self.assertEqual(session["task_postcondition_manifest"]["verification_status"], "unverifiable")
        self.assertEqual(session["task_postcondition_manifest"]["postconditions"], [])
        for background in tuple(self.runner._background_runs):
            background.cancel()
        if self.runner._background_runs:
            await asyncio.gather(*tuple(self.runner._background_runs), return_exceptions=True)

    async def test_computer_use_admission_fails_closed_without_session_store(self):
        self.runner.computer_use_session_store = None

        result = await self.runner.run(
            "Open the target application",
            provider_name="provider-local",
            conversation_id="c" * 32,
            computer_use_enabled=True,
            computer_use_provider_id="provider-local",
            computer_use_model_id="model-local",
            computer_use_provider_fingerprint="a" * 64,
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            self.request_manager.get(result["id"])["status"],
            "failed",
        )


    async def test_session_admission_terminalization_failure_is_sanitized_and_reported(self):
        self.session_store.create = Mock(
            side_effect=RuntimeError("sensitive session storage detail"),
        )
        with (
            patch.object(
                self.request_manager,
                "update_status",
                side_effect=OSError("sensitive request storage detail"),
            ),
            self.assertLogs("agent.task_runner", level="ERROR") as captured,
        ):
            result = await self.runner.run(
                "Open the target application",
                provider_name="provider-local",
                conversation_id="c" * 32,
                computer_use_enabled=True,
                computer_use_provider_id="provider-local",
                computer_use_model_id="model-local",
                computer_use_provider_fingerprint="a" * 64,
            )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "computer_use_session_admission_state_unavailable",
        )
        self.assertFalse(result["request_terminalized"])
        self.assertEqual(
            self.request_manager.get(result["id"])["status"],
            "created",
        )
        self.assertNotIn("sensitive", "\n".join(captured.output))
        self.runner._request_worker.submit.assert_not_called()

    async def test_session_admission_terminalization_rejection_is_explicit(self):
        self.session_store.create = Mock(
            side_effect=RuntimeError("session creation failed"),
        )
        with patch.object(
            self.request_manager,
            "update_status",
            return_value=False,
        ):
            result = await self.runner.run(
                "Open the target application",
                provider_name="provider-local",
                conversation_id="c" * 32,
                computer_use_enabled=True,
                computer_use_provider_id="provider-local",
                computer_use_model_id="model-local",
                computer_use_provider_fingerprint="a" * 64,
            )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "computer_use_session_admission_terminalization_rejected",
        )
        self.assertFalse(result["request_terminalized"])
        self.assertEqual(
            self.request_manager.get(result["id"])["status"],
            "created",
        )
        self.runner._request_worker.submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
