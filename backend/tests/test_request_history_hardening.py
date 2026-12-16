import tempfile
import unittest

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestHistoryHardeningTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manager = RequestStateManager(
            RequestStore(self.temp_dir.name)
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def _create(self, request_id: str, status: str):
        self.manager.create(request_id, "auto", f"task-{request_id}")
        self.assertTrue(self.manager.update_status(request_id, "queued"))
        if status != "queued":
            self.assertTrue(self.manager.update_status(request_id, "running"))
            self.assertTrue(self.manager.update_status(request_id, status))

    def test_history_is_newest_first(self):
        self._create("request-1", "completed")
        self._create("request-2", "failed")
        self._create("request-3", "queued")

        history = self.manager.list_requests()

        self.assertEqual(
            [item["request_id"] for item in history],
            ["request-3", "request-2", "request-1"],
        )

    def test_history_supports_status_filter(self):
        self._create("request-1", "completed")
        self._create("request-2", "failed")
        self._create("request-3", "completed")

        history = self.manager.list_requests(status="completed")

        self.assertEqual(
            [item["request_id"] for item in history],
            ["request-3", "request-1"],
        )

    def test_history_supports_bounded_pagination(self):
        for index in range(5):
            self._create(f"request-{index}", "completed")

        history = self.manager.list_requests(limit=2, offset=1)

        self.assertEqual(
            [item["request_id"] for item in history],
            ["request-3", "request-2"],
        )

    def test_history_rejects_invalid_query_parameters(self):
        with self.assertRaises(ValueError):
            self.manager.list_requests(limit=0)

        with self.assertRaises(ValueError):
            self.manager.list_requests(offset=-1)

        with self.assertRaises(ValueError):
            self.manager.list_requests(status="unknown")


if __name__ == "__main__":
    unittest.main()
