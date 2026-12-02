import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.session_store import ComputerUseSessionStore
from agent.computer_use.workspace_operation_store import WorkspaceOperationStore
from agent.computer_use.workspace_tool_handlers import (
    WorkspaceToolError,
    WorkspaceToolHandlers,
)
from agent.core.request_state import RequestStateManager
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
                "deadline_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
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


if __name__ == "__main__":
    unittest.main()
