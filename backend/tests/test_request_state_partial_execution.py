import tempfile
import unittest
from pathlib import Path

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStatePartialExecutionTests(unittest.TestCase):
    def test_partial_execution_response_survives_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("partial-001", "provider_a", "create two files")

            self.assertTrue(manager.update_status("partial-001", "queued"))
            self.assertTrue(manager.update_status("partial-001", "running"))

            response = {
                "success": False,
                "status": "failed",
                "provider": "provider_a",
                "result": "first action completed; second action failed",
                "actions": [
                    {
                        "name": "create_file",
                        "success": True,
                        "message": "created first.txt",
                        "data": {"path": "first.txt"},
                    },
                    {
                        "name": "create_file",
                        "success": False,
                        "message": "permission denied",
                        "data": {"path": "second.txt"},
                    },
                ],
                "metadata": {"executed_count": 2, "requested_count": 3},
            }

            self.assertTrue(manager.set_response("partial-001", response))
            self.assertEqual(manager.get("partial-001")["status"], "failed")
            self.assertEqual(manager.get("partial-001")["response"], response)

            reloaded = RequestStateManager(RequestStore(Path(directory)))
            state = reloaded.get("partial-001")

            self.assertIsNotNone(state)
            self.assertEqual(state["status"], "failed")
            self.assertEqual(state["response"], response)
            self.assertEqual(len(state["response"]["actions"]), 2)
            self.assertTrue(state["response"]["actions"][0]["success"])
            self.assertFalse(state["response"]["actions"][1]["success"])
            self.assertEqual(state["response"]["metadata"]["executed_count"], 2)
            self.assertEqual(state["response"]["metadata"]["requested_count"], 3)


if __name__ == "__main__":
    unittest.main()
