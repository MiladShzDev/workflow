import asyncio
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionRequest
from agent.actions.process import ProcessAction
from agent.actions.registry import ActionRegistry
from agent.context.context_tracker import ContextTracker
from agent.core.request_state import RequestStateManager
from agent.execution.execution_engine import ExecutionEngine
from agent.execution.request_worker import RequestWorker
from agent.orchestrator import Orchestrator
from agent.process_manager import ProcessManager
from agent.storage.request_store import RequestStore
from agent.workspace import WorkspaceManager


@unittest.skipUnless(shutil.which("dart"), "Dart executable is required for this real E2E test")
class RequestWorkerRealProcessCancellationE2ETests(unittest.IsolatedAsyncioTestCase):
    async def test_real_process_cancellation_propagates_to_request_boundary(self):
        with tempfile.TemporaryDirectory() as workspace_directory, tempfile.TemporaryDirectory() as request_store_directory:
            workspace = Path(workspace_directory)
            project = workspace / "demo"
            project.mkdir()
            sleeper = project / "sleeper.dart"
            sleeper.write_text(
                "import 'dart:async';\n"
                "void main() async { await Future<void>.delayed(const Duration(seconds: 30)); }\n",
                encoding="utf-8",
            )

            workspace_manager = WorkspaceManager()
            workspace_manager.set_workspace(str(workspace))

            process_manager = ProcessManager()
            registry = ActionRegistry()
            registry.register(ProcessAction(process_manager, workspace_manager))
            action_executor = ActionExecutor(
                registry,
                workspace_manager=workspace_manager,
            )
            orchestrator = Orchestrator(
                action_executor,
                process_manager=process_manager,
            )

            context = Mock()
            context.get_context.return_value = {"tasks": []}
            engine = ExecutionEngine.__new__(ExecutionEngine)
            engine.orchestrator = orchestrator
            engine.process_manager = process_manager
            engine.context = context
            engine.context_tracker = ContextTracker(context)
            async def build_local_actions_async(task, request_id):
                return (
                    [
                        ActionRequest(
                            "process",
                            {
                                "executable": "dart",
                                "arguments": ["sleeper.dart"],
                                "cwd": "demo",
                                "timeout": 120,
                            },
                        )
                    ],
                    {"requires_execution": True},
                )

            engine._build_local_actions_async = build_local_actions_async

            request_manager = RequestStateManager(
                RequestStore(request_store_directory)
            )
            request_id = "real-process-cancellation-e2e"
            request_manager.create(
                request_id,
                "local",
                "real process cancellation e2e",
            )
            worker = RequestWorker(
                engine,
                max_concurrent_requests=1,
                max_pending_requests=1,
                timeout_seconds=120,
            )

            submitted = await worker.submit(
                request_id=request_id,
                project_id="default",
                capability="local_execution",
                task="real process cancellation e2e",
                request_manager=request_manager,
            )
            self.assertTrue(submitted)

            for _ in range(300):
                if process_manager.active_count() == 1:
                    break
                await asyncio.sleep(0.01)
            else:
                self.fail("Real process did not start within the test timeout")

            self.assertTrue(worker.cancel(request_id, request_manager))

            task = worker._tasks.get(request_id)
            self.assertIsNotNone(task)
            with self.assertRaises(asyncio.CancelledError):
                await task

            for _ in range(300):
                if process_manager.active_count() == 0 and not worker.is_running(request_id):
                    break
                await asyncio.sleep(0.01)
            else:
                self.fail("Real cancelled process did not terminate within the test timeout")

            state = request_manager.get(request_id)
            self.assertIsNotNone(state)
            self.assertEqual(state["status"], "cancelled")
            self.assertIsInstance(state["response"], dict)
            self.assertFalse(state["response"]["success"])
            self.assertEqual(state["response"]["status"], "cancelled")
            self.assertEqual(process_manager.active_count(), 0)
            self.assertFalse(worker.is_running(request_id))


if __name__ == "__main__":
    unittest.main()
