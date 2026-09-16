import asyncio
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult
from agent.execution.execution_engine import ExecutionEngine
from agent.process_manager import ProcessManager


class _BlockingOrchestrator:
    def __init__(self, delay=0.25):
        self.delay = delay

    def execute(self, actions, request_id=None):
        time.sleep(self.delay)
        request = actions[0]
        return [
            ActionExecutionResult(
                request=request,
                result=ActionResult(True, "ok"),
                request_id=request_id,
            )
        ]


class _ProcessOrchestrator:
    def __init__(self, manager, directory):
        self.manager = manager
        self.directory = directory

    def execute(self, actions, request_id=None):
        token = self.manager.set_request_id(request_id)
        try:
            process_result = self.manager.run(
                "python",
                ["-c", "import time; time.sleep(30)"],
                self.directory,
                30,
            )
        finally:
            self.manager.reset_request_id(token)
        request = actions[0]
        return [
            ActionExecutionResult(
                request=request,
                result=ActionResult(
                    process_result.success,
                    process_result.message,
                    {"cancelled": process_result.cancelled},
                ),
                request_id=request_id,
            )
        ]


class _ProcessCancellationStub:
    def __init__(self):
        self.request_id = None

    def cancel(self, request_id):
        self.request_id = request_id
        return 1


class ExecutionEngineProcessLifecycleTests(unittest.IsolatedAsyncioTestCase):
    def _engine_for_local_actions(self, orchestrator):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.orchestrator = orchestrator
        engine.context_tracker = Mock()
        engine.context_tracker.file_changed = Mock()
        engine.context = Mock()
        engine.context.update_task = Mock()
        engine.context.get_context.return_value = {"tasks": []}
        return engine

    async def test_sync_orchestrator_action_execution_does_not_block_event_loop(self):
        engine = self._engine_for_local_actions(_BlockingOrchestrator())
        import agent.execution.execution_engine as execution_engine_module
        original_publish = execution_engine_module.event_manager.publish
        execution_engine_module.event_manager.publish = AsyncMock()
        try:
            action = ActionRequest("process", {"executable": "flutter", "arguments": []})
            result_task = asyncio.create_task(
                engine._execute_actions(
                    "project",
                    "task",
                    "request-async-boundary",
                    "local",
                    {},
                    [action],
                    0,
                    engine.context,
                    {"result": "", "metadata": {}, "raw": None, "semantic": {}},
                    "action_executed",
                    None,
                    "completed",
                    "failed",
                )
            )
            await asyncio.sleep(0.05)
            self.assertFalse(result_task.done())
            result = await result_task
            self.assertEqual(result["status"], "completed")
        finally:
            execution_engine_module.event_manager.publish = original_publish

    async def test_cancel_propagates_to_process_manager_and_provider_bridge(self):
        engine = ExecutionEngine.__new__(ExecutionEngine)
        engine.process_manager = _ProcessCancellationStub()
        engine.bridge = Mock()
        engine.bridge.cancel = AsyncMock(return_value=False)

        result = await engine.cancel("request-process-cancel")

        self.assertTrue(result)
        self.assertEqual(engine.process_manager.request_id, "request-process-cancel")
        engine.bridge.cancel.assert_awaited_once_with("request-process-cancel")

    async def test_engine_cancel_terminates_active_local_process(self):
        manager = ProcessManager()
        with tempfile.TemporaryDirectory() as directory:
            engine = self._engine_for_local_actions(
                _ProcessOrchestrator(manager, Path(directory))
            )
            engine.process_manager = manager
            engine.bridge = Mock()
            engine.bridge.cancel = AsyncMock(return_value=False)
            import agent.execution.execution_engine as execution_engine_module
            original_publish = execution_engine_module.event_manager.publish
            execution_engine_module.event_manager.publish = AsyncMock()
            try:
                action = ActionRequest(
                    "process",
                    {"executable": "flutter", "arguments": []},
                )
                task = asyncio.create_task(
                    engine._execute_actions(
                        "project",
                        "task",
                        "request-engine-cancel",
                        "local",
                        {},
                        [action],
                        0,
                        engine.context,
                        {"result": "", "metadata": {}, "raw": None, "semantic": {}},
                        "action_executed",
                        None,
                        "completed",
                        "failed",
                    )
                )
                deadline = time.monotonic() + 5
                while manager.active_count() != 1 and time.monotonic() < deadline:
                    await asyncio.sleep(0.01)
                self.assertEqual(manager.active_count(), 1)
                self.assertTrue(await engine.cancel("request-engine-cancel"))
                result = await asyncio.wait_for(task, timeout=5)
            finally:
                execution_engine_module.event_manager.publish = original_publish

        self.assertEqual(result["status"], "failed")
        self.assertEqual(manager.active_count(), 0)


class ProcessManagerCancellationRaceTests(unittest.TestCase):
    def test_cancellation_before_process_start_prevents_execution(self):
        manager = ProcessManager()
        request_id = "request-pre-cancel"
        token = manager.set_request_id(request_id)
        try:
            self.assertEqual(manager.cancel(request_id), 0)
            with tempfile.TemporaryDirectory() as directory:
                marker = Path(directory) / "created.txt"
                result = manager.run(
                    "python",
                    ["-c", f"from pathlib import Path; Path({str(marker)!r}).write_text('ran')"],
                    Path(directory),
                    10,
                )
        finally:
            manager.reset_request_id(token)

        self.assertFalse(result.success)
        self.assertTrue(result.cancelled)
        self.assertFalse(marker.exists())
        self.assertEqual(manager.active_count(), 0)


if __name__ == "__main__":
    unittest.main()
