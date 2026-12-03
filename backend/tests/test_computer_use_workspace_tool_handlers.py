import hashlib
import sys
import tempfile
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from agent.actions.create_directory import CreateDirectoryAction
from agent.actions.create_file import CreateFileAction
from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionMutationContext, ActionRequest, ActionResult
from agent.actions.registry import ActionRegistry
from agent.actions.validator import ActionValidator
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.workspace_operation_store import WorkspaceOperationStore
from agent.computer_use.workspace_tool_handlers import (
    WorkspaceToolError,
    WorkspaceToolHandlers,
)
from agent.core.request_state import RequestStateManager
from agent.filesystem import FileSystemManager
from agent.process_manager import ProcessManager, ProcessResult
from agent.workspace import WorkspaceManager


class WorkspaceToolPathContractTests(unittest.TestCase):
    def test_canonical_relative_paths_are_accepted(self):
        self.assertEqual(
            WorkspaceToolHandlers._relative_parts(".", allow_root=True),
            (),
        )
        self.assertEqual(
            WorkspaceToolHandlers._relative_parts("src/agent.py", allow_root=False),
            ("src", "agent.py"),
        )

    def test_traversal_absolute_and_alternate_separator_paths_are_rejected(self):
        for value in ("../outside", "src/../outside", "/etc/passwd", "src\\secret"):
            with self.subTest(path=value), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._relative_parts(value, allow_root=False)

    def test_noncanonical_and_control_character_paths_are_rejected(self):
        for value in ("src//agent.py", "src/./agent.py", "src/agent.py\n"):
            with self.subTest(path=value), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._relative_parts(value, allow_root=False)

    def test_file_tool_cannot_target_workspace_root(self):
        with self.assertRaises(WorkspaceToolError):
            WorkspaceToolHandlers._relative_parts(".", allow_root=False)



class WorkspaceTestToolContractTests(unittest.TestCase):
    def test_process_manager_is_required_before_test_tool_is_registered(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            requests = RequestStateManager()
            sessions = ComputerUseSessionStore(root / "sessions")
            operations = WorkspaceOperationStore(root / "operations")
            common = {
                "workspace_manager": workspace,
                "request_state_manager": requests,
                "session_store": sessions,
                "workspace_operation_store": operations,
            }
            read_only = WorkspaceToolHandlers(**common)
            with_process_manager = WorkspaceToolHandlers(
                **common, process_manager=ProcessManager(),
            )
        self.assertNotIn("run_workspace_tests", read_only.handlers)
        self.assertIn("run_workspace_tests", with_process_manager.handlers)

    def test_frozen_backend_does_not_register_pyinstaller_as_python(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            common = {
                "workspace_manager": workspace,
                "request_state_manager": RequestStateManager(),
                "session_store": ComputerUseSessionStore(root / "sessions"),
                "workspace_operation_store": WorkspaceOperationStore(root / "operations"),
            }
            with patch.object(sys, "frozen", True, create=True):
                handlers = WorkspaceToolHandlers(
                    **common, process_manager=ProcessManager(),
                )
        self.assertNotIn("run_workspace_tests", handlers.handlers)
        with self.assertRaises(WorkspaceToolError):
            handlers.run_workspace_tests(None, {})

    def test_workspace_action_execution_is_closed_without_explicit_runtime_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            common = {
                "workspace_manager": workspace,
                "request_state_manager": RequestStateManager(),
                "session_store": ComputerUseSessionStore(root / "sessions"),
                "workspace_operation_store": WorkspaceOperationStore(root / "operations"),
            }
            executor = ActionExecutor(ActionRegistry(), workspace_manager=workspace)
            validator = ActionValidator(ActionRegistry(), workspace_manager=workspace)
            default_handlers = WorkspaceToolHandlers(
                **common,
                action_executor=executor,
                action_validator=validator,
            )
            test_enabled_handlers = WorkspaceToolHandlers(
                **common,
                action_executor=executor,
                action_validator=validator,
                process_manager=ProcessManager(),
                workspace_action_execution_enabled=True,
            )

        self.assertNotIn("execute_workspace_action", default_handlers.handlers)
        self.assertIn("execute_workspace_action", test_enabled_handlers.handlers)
        with self.assertRaises(WorkspaceToolError):
            default_handlers.execute_workspace_action(None, {})

    def test_explicit_workspace_action_gate_requires_process_manager(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            common = {
                "workspace_manager": workspace,
                "request_state_manager": RequestStateManager(),
                "session_store": ComputerUseSessionStore(root / "sessions"),
                "workspace_operation_store": WorkspaceOperationStore(root / "operations"),
            }
            executor = ActionExecutor(ActionRegistry(), workspace_manager=workspace)
            validator = ActionValidator(ActionRegistry(), workspace_manager=workspace)
            with self.assertRaises(ValueError):
                WorkspaceToolHandlers(
                    **common,
                    action_executor=executor,
                    action_validator=validator,
                    workspace_action_execution_enabled=True,
                )


    def test_deadline_expiring_inside_workspace_action_blocks_next_filesystem_effect(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            filesystem = FileSystemManager(workspace)
            registry = ActionRegistry()
            registry.register(CreateFileAction(filesystem))
            executor = ActionExecutor(registry, workspace_manager=workspace)
            process_manager = ProcessManager()
            request_id = "request-cu-f-deadline-checkpoint"
            original_open_parent = filesystem._open_parent_directory

            def delayed_parent_open(path, create_missing=False):
                result = original_open_parent(path, create_missing=create_missing)
                time.sleep(0.25)
                return result

            request = ActionRequest(
                name="create_file",
                parameters={"path": "deadline-blocked.txt", "content": "blocked"},
                request_id=request_id,
                trusted_context=ActionMutationContext(
                    process_manager=process_manager,
                    request_id=request_id,
                    deadline_epoch=time.time() + 0.2,
                ),
            )
            with patch.object(
                filesystem, "_open_parent_directory", side_effect=delayed_parent_open,
            ):
                result = executor.execute(request)

            self.assertFalse(result.success)
            self.assertFalse((root / "deadline-blocked.txt").exists())
            self.assertFalse(
                any(path.name.startswith(".myagent-publish-") for path in root.iterdir())
            )

    def test_cancelled_request_cannot_enter_workspace_file_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            registry = ActionRegistry()
            registry.register(CreateFileAction(FileSystemManager(workspace)))
            executor = ActionExecutor(registry, workspace_manager=workspace)
            process_manager = ProcessManager()
            request_id = "request-cu-f-cancelled-mutation"
            self.assertTrue(process_manager.cancel_request(request_id))
            request = ActionRequest(
                name="create_file",
                parameters={"path": "must-not-exist.txt", "content": "blocked"},
                request_id=request_id,
                trusted_context=ActionMutationContext(
                    process_manager=process_manager,
                    request_id=request_id,
                    deadline_epoch=time.time() + 30,
                ),
            )
            result = executor.execute(request)
            self.assertFalse(result.success)
            self.assertFalse((root / "must-not-exist.txt").exists())


    def test_only_canonical_python_test_files_are_accepted(self):
        self.assertEqual(
            WorkspaceToolHandlers._test_target_parts("tests/test_workspace.py"),
            ("tests", "test_workspace.py"),
        )
        for target in (
            "../test_escape.py",
            "/tmp/test_escape.py",
            "tests/conftest.py",
            "tests/not_a_test.py",
            "--option/test_escape.py",
            "tests\\\\test_escape.py",
        ):
            with self.subTest(target=target), self.assertRaises(WorkspaceToolError):
                WorkspaceToolHandlers._test_target_parts(target)

    def test_test_command_is_backend_owned_and_contains_no_shell_or_provider_executable(self):
        self.assertEqual(
            WorkspaceToolHandlers._test_command_arguments("tests/test_workspace.py"),
            [
                "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                "--disable-warnings", "--maxfail=1", "tests/test_workspace.py",
            ],
        )

    def test_test_output_is_bounded(self):
        output, truncated = WorkspaceToolHandlers._bounded_test_output(
            "x" * (WorkspaceToolHandlers.MAX_TEST_OUTPUT_BYTES + 10)
        )
        self.assertTrue(truncated)
        self.assertLessEqual(
            len(output.encode("utf-8")),
            WorkspaceToolHandlers.MAX_TEST_OUTPUT_BYTES,
        )



class WorkspaceTestToolExecutionTests(unittest.TestCase):
    class RecordingProcessManager(ProcessManager):
        def __init__(self, result):
            super().__init__()
            self.result = result
            self.calls = []
            self.on_run = None

        def run_with_deadline(
            self, executable, arguments, cwd, timeout, *, deadline_epoch, input_data=None,
        ):
            self.calls.append((executable, list(arguments), cwd, timeout, deadline_epoch))
            if self.on_run is not None:
                self.on_run()
            return self.result

    def _execute_approved_test(self, process_result, *, stale_after_process=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            test_dir = root / "tests"
            test_dir.mkdir()
            (test_dir / "test_sample.py").write_text("def test_sample(): pass\n", encoding="utf-8")

            workspace = WorkspaceManager()
            workspace.set_workspace(directory)
            workspace_id = workspace.get_workspace_identity()
            requests = RequestStateManager()
            sessions = ComputerUseSessionStore(root / "sessions")
            operations = WorkspaceOperationStore(root / "operations")
            session = {
                "session_id": "a" * 32,
                "request_id": "request-workspace-test",
                "conversation_id": "conversation-workspace-test",
                "provider_id": "provider",
                "model_id": "model",
                "provider_fingerprint": "f" * 64,
                "status": "active",
                "cancellation_state": "not_cancelled",
                "active_iteration_id": "b" * 32,
                "active_provider_interaction_id": "c" * 32,
                "active_tool_call_id": "d" * 32,
                "revision": 1,
                "workspace_id": workspace_id,
                "deadline_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
            }
            sessions.get = lambda _session_id: dict(session)
            requests.run_computer_use_session_transition = (
                lambda _request_id, *, session_binding, transition: transition({})
            )
            process_manager = self.RecordingProcessManager(process_result)
            if stale_after_process:
                process_manager.on_run = lambda: session.update({"revision": 2})
            handlers = WorkspaceToolHandlers(
                workspace_manager=workspace,
                request_state_manager=requests,
                session_store=sessions,
                workspace_operation_store=operations,
                process_manager=process_manager,
            )

            def call(tool_call_id, arguments):
                session["active_tool_call_id"] = tool_call_id
                return ProviderToolCall.from_untrusted({
                    "schema_version": "1.0",
                    "session_id": session["session_id"],
                    "iteration_id": session["active_iteration_id"],
                    "provider_interaction_id": session["active_provider_interaction_id"],
                    "tool_call_id": tool_call_id,
                    "tool_name": "run_workspace_tests",
                    "arguments": arguments,
                    "idempotency_key": "workspace-test:" + tool_call_id,
                })

            proposal = handlers.run_workspace_tests(
                call("1" * 32, {"target": "tests/test_sample.py", "timeout_seconds": 60}),
                session,
            )
            self.assertEqual(process_manager.calls, [])
            pending = operations.get(proposal.operation_id)
            self.assertEqual(pending["status"], "awaiting_user_approval")
            approved = operations.decide(
                proposal.operation_id,
                approval_id=pending["approval_id"],
                expected_digest=pending["operation_digest"],
                request_id=session["request_id"],
                conversation_id=session["conversation_id"],
                decision="approved",
            )
            execution = handlers.run_workspace_tests(
                call("2" * 32, {
                    "target": "tests/test_sample.py",
                    "timeout_seconds": 60,
                    "operation_id": approved["operation_id"],
                    "operation_digest": approved["operation_digest"],
                }),
                session,
            )
            return execution, operations.get(proposal.operation_id), process_manager.calls, root

    def test_process_runs_only_after_separate_approval_with_fixed_command(self):
        result = ProcessResult(
            True, "completed", "1 passed", "", 0, process_started=True,
        )
        execution, record, calls, root = self._execute_approved_test(result)
        self.assertEqual(execution.status, "succeeded")
        self.assertEqual(record["status"], "succeeded")
        self.assertEqual(len(calls), 1)
        executable, arguments, cwd, timeout, _deadline = calls[0]
        self.assertTrue(Path(executable).is_absolute())
        self.assertEqual(executable, sys.executable)
        self.assertEqual(
            arguments,
            WorkspaceToolHandlers._test_command_arguments("tests/test_sample.py"),
        )
        self.assertEqual(cwd, root.resolve())
        self.assertLessEqual(timeout, 60)

    def test_stale_session_after_nonzero_process_result_is_unknown(self):
        result = ProcessResult(
            False, "failed", "", "failure", 1, process_started=True,
        )
        execution, record, calls, _root = self._execute_approved_test(
            result, stale_after_process=True,
        )
        self.assertEqual(execution.status, "unknown")
        self.assertTrue(execution.requires_reconciliation)
        self.assertEqual(record["status"], "outcome_unknown")
        self.assertEqual(len(calls), 1)

    def test_interrupted_process_returns_non_retryable_unknown(self):
        result = ProcessResult(
            False, "timed out", "", "", -15,
            timed_out=True, process_started=True,
        )
        execution, record, calls, _root = self._execute_approved_test(result)
        self.assertEqual(execution.status, "unknown")
        self.assertFalse(execution.retryable)
        self.assertTrue(execution.requires_reconciliation)
        self.assertEqual(record["status"], "outcome_unknown")
        self.assertEqual(len(calls), 1)



class WorkspaceActionExecutionCancellationTests(unittest.TestCase):
    def test_partial_action_batch_is_durably_unknown_and_never_replayed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            workspace_id = workspace.get_workspace_identity()
            request_id = "request-workspace-action-partial-effect"
            session = {
                "session_id": "a" * 32,
                "request_id": request_id,
                "conversation_id": "conversation-workspace-action-partial",
                "provider_id": "provider",
                "model_id": "model",
                "provider_fingerprint": "f" * 64,
                "status": "active",
                "cancellation_state": "not_cancelled",
                "active_iteration_id": "b" * 32,
                "active_provider_interaction_id": "c" * 32,
                "active_tool_call_id": "d" * 32,
                "revision": 1,
                "workspace_id": workspace_id,
                "deadline_at": (
                    datetime.now(UTC) + timedelta(minutes=5)
                ).isoformat(),
            }
            requests = RequestStateManager()
            requests.run_computer_use_session_transition = (
                lambda _request_id, *, session_binding, transition: transition({})
            )
            sessions = ComputerUseSessionStore(root / "sessions")
            sessions.get = lambda _session_id: dict(session)
            operations = WorkspaceOperationStore(root / "operations")
            process_manager = ProcessManager()

            registry = ActionRegistry()
            filesystem = FileSystemManager(workspace)
            registry.register(CreateDirectoryAction(filesystem))
            registry.register(CreateFileAction(filesystem))
            executor = ActionExecutor(registry, workspace_manager=workspace)
            validator = ActionValidator(registry, workspace_manager=workspace)
            handlers = WorkspaceToolHandlers(
                workspace_manager=workspace,
                request_state_manager=requests,
                session_store=sessions,
                workspace_operation_store=operations,
                action_executor=executor,
                action_validator=validator,
                process_manager=process_manager,
                workspace_action_execution_enabled=True,
            )

            policy_fingerprint = hashlib.sha256(
                b"myagent-adr080-workspace-action-policy-v1"
            ).hexdigest()
            envelope, digest = WorkspaceOperationStore.build_envelope(
                proposal={
                    "intent": "Create a directory and then a file inside it",
                    "actions": [
                        {
                            "name": "create_directory",
                            "parameters": {"path": "partial"},
                        },
                        {
                            "name": "create_file",
                            "parameters": {
                                "path": "partial/not-created.txt",
                                "content": "must not be published",
                            },
                        },
                    ],
                    "deadline_seconds": 60,
                },
                request_id=request_id,
                session_id=session["session_id"],
                conversation_id=session["conversation_id"],
                provider_id=session["provider_id"],
                model_id=session["model_id"],
                workspace_id=workspace_id,
                policy_fingerprint=policy_fingerprint,
            )
            pending = operations.create(
                envelope=envelope,
                digest=digest,
                idempotency_key="action-partial-effect-test",
            )
            approved = operations.decide(
                pending["operation_id"],
                approval_id=pending["approval_id"],
                expected_digest=digest,
                request_id=request_id,
                conversation_id=session["conversation_id"],
                decision="approved",
            )
            call = ProviderToolCall.from_untrusted({
                "schema_version": "1.0",
                "session_id": session["session_id"],
                "iteration_id": session["active_iteration_id"],
                "provider_interaction_id": session["active_provider_interaction_id"],
                "tool_call_id": session["active_tool_call_id"],
                "tool_name": "execute_workspace_action",
                "arguments": {
                    "operation_id": approved["operation_id"],
                    "operation_digest": digest,
                },
                "idempotency_key": "workspace-action-partial-effect-test",
            })

            original_execute = executor.execute
            execution_calls = 0

            def execute_first_action_then_fail(request):
                nonlocal execution_calls
                execution_calls += 1
                if execution_calls == 1:
                    return original_execute(request)
                return ActionResult(False, "simulated failure after prior filesystem effect")

            with patch.object(
                executor, "execute", side_effect=execute_first_action_then_fail,
            ):
                result = handlers.execute_workspace_action(call, session)
                self.assertEqual(result.status, "unknown")
                self.assertTrue(result.requires_reconciliation)

                # The first Action's effect remains, while the second Action never
                # publishes its file. The whole approved batch is therefore UNKNOWN.
                self.assertTrue((root / "partial").is_dir())
                self.assertFalse((root / "partial" / "not-created.txt").exists())

                # A fresh store instance must observe the persisted UNKNOWN state,
                # and the same approved digest cannot be dispatched again.
                recovered_store = WorkspaceOperationStore(root / "operations")
                recovered = recovered_store.get(approved["operation_id"])
                self.assertEqual(recovered["status"], "outcome_unknown")
                with self.assertRaises(WorkspaceToolError):
                    handlers.execute_workspace_action(call, session)
                self.assertEqual(execution_calls, 2)


    def test_action_executor_processes_inherit_request_cancellation_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = WorkspaceManager()
            workspace.set_workspace(root)
            workspace_id = workspace.get_workspace_identity()
            request_id = "request-workspace-action-cancel"
            session = {
                "session_id": "a" * 32,
                "request_id": request_id,
                "conversation_id": "conversation-workspace-action",
                "provider_id": "provider",
                "model_id": "model",
                "provider_fingerprint": "f" * 64,
                "status": "active",
                "cancellation_state": "not_cancelled",
                "active_iteration_id": "b" * 32,
                "active_provider_interaction_id": "c" * 32,
                "active_tool_call_id": "d" * 32,
                "revision": 1,
                "workspace_id": workspace_id,
                "deadline_at": (
                    datetime.now(UTC) + timedelta(minutes=5)
                ).isoformat(),
            }
            requests = RequestStateManager()
            requests.run_computer_use_session_transition = (
                lambda _request_id, *, session_binding, transition: transition({})
            )
            sessions = ComputerUseSessionStore(root / "sessions")
            sessions.get = lambda _session_id: dict(session)
            operations = WorkspaceOperationStore(root / "operations")
            process_manager = ProcessManager()

            class CancellationProbeExecutor(ActionExecutor):
                def __init__(self):
                    super().__init__(ActionRegistry(), workspace_manager=workspace)
                    self.observed_request_id = None
                    self.process_result = None

                def execute(self, request):
                    self.observed_request_id = ProcessManager.current_request_id()
                    self.assertion = process_manager.cancel_request(
                        self.observed_request_id
                    )
                    self.process_result = process_manager.run(
                        sys.executable, ["-c", "pass"], root, 5,
                    )
                    return ActionResult(False, "request cancelled")

            executor = CancellationProbeExecutor()
            validator = ActionValidator(ActionRegistry(), workspace_manager=workspace)
            validator.validate = lambda _request: ActionResult(True, "valid")
            handlers = WorkspaceToolHandlers(
                workspace_manager=workspace,
                request_state_manager=requests,
                session_store=sessions,
                workspace_operation_store=operations,
                action_executor=executor,
                action_validator=validator,
                process_manager=process_manager,
                workspace_action_execution_enabled=True,
            )

            envelope, digest = WorkspaceOperationStore.build_envelope(
                proposal={
                    "intent": "Create a directory",
                    "actions": [{
                        "name": "create_directory",
                        "parameters": {"path": "created"},
                    }],
                    "deadline_seconds": 60,
                },
                request_id=request_id,
                session_id=session["session_id"],
                conversation_id=session["conversation_id"],
                provider_id=session["provider_id"],
                model_id=session["model_id"],
                workspace_id=workspace_id,
                policy_fingerprint=hashlib.sha256(
                    b"myagent-adr080-workspace-action-policy-v1"
                ).hexdigest(),
            )
            pending = operations.create(
                envelope=envelope, digest=digest, idempotency_key="action-cancel-test",
            )
            approved = operations.decide(
                pending["operation_id"],
                approval_id=pending["approval_id"],
                expected_digest=digest,
                request_id=request_id,
                conversation_id=session["conversation_id"],
                decision="approved",
            )
            call = ProviderToolCall.from_untrusted({
                "schema_version": "1.0",
                "session_id": session["session_id"],
                "iteration_id": session["active_iteration_id"],
                "provider_interaction_id": session["active_provider_interaction_id"],
                "tool_call_id": session["active_tool_call_id"],
                "tool_name": "execute_workspace_action",
                "arguments": {
                    "operation_id": approved["operation_id"],
                    "operation_digest": digest,
                },
                "idempotency_key": "workspace-action-cancel-test",
            })

            result = handlers.execute_workspace_action(call, session)

            self.assertEqual(executor.observed_request_id, request_id)
            self.assertTrue(executor.assertion)
            self.assertTrue(executor.process_result.cancelled)
            self.assertFalse(executor.process_result.process_started)
            self.assertEqual(result.status, "unknown")
            self.assertTrue(result.requires_reconciliation)
            self.assertEqual(
                operations.get(approved["operation_id"])["status"],
                "outcome_unknown",
            )
            self.assertIsNone(ProcessManager.current_request_id())


if __name__ == "__main__":
    unittest.main()
