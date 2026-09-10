import tempfile
import unittest

from agent.core.request_metrics import RequestMetrics
from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestMetricsLifecycleTests(unittest.TestCase):
    def test_status_counters_follow_request_lifecycle(self):
        metrics = RequestMetrics()

        metrics.request_created("req-1")
        metrics.status_changed("req-1", "created", "queued")
        metrics.status_changed("req-1", "queued", "running")
        metrics.status_changed("req-1", "running", "completed")

        snapshot = metrics.snapshot()

        self.assertEqual(snapshot["total_requests"], 1)
        self.assertEqual(snapshot["queued_requests"], 0)
        self.assertEqual(snapshot["running_requests"], 0)
        self.assertEqual(snapshot["completed_requests"], 1)
        self.assertEqual(snapshot["failed_requests"], 0)
        self.assertEqual(snapshot["cancelled_requests"], 0)

    def test_queued_and_cancelled_request_are_counted_without_execution(self):
        metrics = RequestMetrics()

        metrics.request_created("req-queued")
        metrics.status_changed("req-queued", "created", "queued")

        metrics.request_created("req-cancelled")
        metrics.status_changed("req-cancelled", "created", "queued")
        metrics.status_changed("req-cancelled", "queued", "cancelled")

        snapshot = metrics.snapshot()

        self.assertEqual(snapshot["total_requests"], 2)
        self.assertEqual(snapshot["queued_requests"], 1)
        self.assertEqual(snapshot["cancelled_requests"], 1)
        self.assertEqual(snapshot["running_requests"], 0)
        self.assertEqual(snapshot["completed_requests"], 0)

    def test_state_manager_updates_shared_metrics_on_transitions(self):
        from agent.core import request_metrics as request_metrics_module

        request_metrics_module.request_metrics.reset()

        with tempfile.TemporaryDirectory() as directory:
            manager = RequestStateManager(RequestStore(directory))
            manager.create("req-state", "chatgpt_web", "test")
            manager.update_status("req-state", "queued")
            manager.update_status("req-state", "running")
            manager.update_status("req-state", "failed")

        snapshot = request_metrics_module.request_metrics.snapshot()

        self.assertEqual(snapshot["total_requests"], 1)
        self.assertEqual(snapshot["completed_requests"], 0)
        self.assertEqual(snapshot["failed_requests"], 1)
        self.assertEqual(snapshot["cancelled_requests"], 0)
        self.assertEqual(snapshot["queued_requests"], 0)
        self.assertEqual(snapshot["running_requests"], 0)


if __name__ == "__main__":
    unittest.main()
