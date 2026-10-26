import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.task import router


class TaskApiRecoveryTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_recovered_failed_task_is_exposed_as_terminal_status(self):
        from api.task import runner

        original_get_status = runner.get_status
        runner.get_status = lambda request_id: {
            "id": request_id,
            "task": "interrupted task",
            "status": "failed",
            "message": "Execution interrupted by process restart",
            "created_at": "2026-09-14T00:00:00+00:00",
            "updated_at": "2026-09-14T00:01:00+00:00",
            "data": {
                "success": False,
                "status": "failed",
                "reason": "Execution interrupted by process restart",
            },
            "actions": [],
        }
        try:
            response = self.client.get("/api/v1/task/recovery-001")
        finally:
            runner.get_status = original_get_status

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["request"]["status"], "failed")
        self.assertEqual(
            body["request"]["data"]["reason"],
            "Execution interrupted by process restart",
        )

    def test_recovered_queued_task_is_exposed_as_terminal_failure(self):
        from api.task import runner

        original_get_status = runner.get_status
        runner.get_status = lambda request_id: {
            "id": request_id,
            "task": "queued task interrupted by restart",
            "status": "failed",
            "message": "Execution interrupted by process restart",
            "created_at": "2026-09-14T00:00:00+00:00",
            "updated_at": "2026-09-14T00:01:00+00:00",
            "data": {
                "success": False,
                "status": "failed",
                "reason": "Execution interrupted by process restart",
            },
            "actions": [],
        }
        try:
            response = self.client.get("/api/v1/task/recovery-queued-001")
        finally:
            runner.get_status = original_get_status

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["request"]["status"], "failed")
        self.assertEqual(
            body["request"]["data"]["reason"],
            "Execution interrupted by process restart",
        )

    def test_recovered_failed_task_cannot_be_cancelled_again(self):
        from api.task import runner

        original_get_status = runner.get_status
        original_cancel = runner.cancel
        original_persist = __import__("api.task", fromlist=["_persist_terminal_conversation_turn"])._persist_terminal_conversation_turn
        cancel_calls = []
        persist_calls = []

        def persist_terminal(request_id, state):
            persist_calls.append((request_id, state["status"]))

        def recovered_status(request_id):
            return {
                "id": request_id,
                "task": "interrupted task",
                "status": "failed",
                "message": "Execution interrupted by process restart",
                "created_at": "2026-09-14T00:00:00+00:00",
                "updated_at": "2026-09-14T00:01:00+00:00",
                "data": {
                    "success": False,
                    "status": "failed",
                    "reason": "Execution interrupted by process restart",
                },
                "actions": [],
            }

        def unexpected_cancel(request_id):
            cancel_calls.append(request_id)
            return True

        runner.get_status = recovered_status
        runner.cancel = unexpected_cancel
        import api.task as task_api
        task_api._persist_terminal_conversation_turn = persist_terminal
        try:
            response = self.client.post("/api/v1/task/recovery-002/cancel")
        finally:
            runner.get_status = original_get_status
            runner.cancel = original_cancel
            task_api._persist_terminal_conversation_turn = original_persist

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["success"])
        self.assertEqual(
            body["message"],
            "Task is already in a terminal state",
        )
        self.assertEqual(cancel_calls, [])
        self.assertEqual(persist_calls, [("recovery-002", "failed")])


if __name__ == "__main__":
    unittest.main()
