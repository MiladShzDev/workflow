import asyncio
import logging
import unittest
from unittest.mock import AsyncMock

from agent.task_runner import TaskRunner


class _RequestManager:
    def __init__(self):
        self.state = {"status": "running", "response": None}

    def set_response(self, request_id, response):
        if self.state["status"] in {"completed", "failed", "cancelled"}:
            return False
        self.state["response"] = response
        self.state["status"] = response["status"]
        return True

    def get(self, request_id):
        return self.state


class DeferredTaskDiagnosticsTest(unittest.TestCase):
    def make_runner(self):
        runner = TaskRunner.__new__(TaskRunner)
        runner.request_manager = _RequestManager()
        runner.run = AsyncMock()
        return runner

    def test_failed_result_logs_status_without_task_payload(self):
        runner = self.make_runner()
        runner.run.return_value = {
            "status": "failed",
            "data": {"success": False, "reason": "failure"},
        }

        with self.assertLogs("agent.task_runner", level=logging.WARNING) as captured:
            asyncio.run(
                runner._run_deferred(
                    task="private task text",
                    provider_name=None,
                    provider_names=None,
                    request_id="request-123",
                )
            )

        output = "\n".join(captured.output)
        self.assertIn("request_id=request-123", output)
        self.assertIn("status=failed", output)
        self.assertNotIn("private task text", output)

    def test_exception_logs_traceback_locations_not_exception_text(self):
        runner = self.make_runner()
        runner.run.side_effect = RuntimeError("private task text")
        runner.request_manager.state["status"] = "running"

        with self.assertLogs("agent.task_runner", level=logging.ERROR) as captured:
            asyncio.run(
                runner._run_deferred(
                    task="private task text",
                    provider_name=None,
                    provider_names=None,
                    request_id="request-456",
                )
            )

        output = "\n".join(captured.output)
        self.assertIn("request_id=request-456", output)
        self.assertIn("exception_type=RuntimeError", output)
        self.assertNotIn("private task text", output)
        self.assertEqual(runner.request_manager.state["status"], "failed")
        self.assertEqual(
            runner.request_manager.state["response"]["reason"],
            "Deferred task execution failed: private task text",
        )


if __name__ == "__main__":
    unittest.main()
