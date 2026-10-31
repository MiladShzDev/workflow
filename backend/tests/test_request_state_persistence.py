import tempfile
import unittest
from pathlib import Path

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestStatePersistenceTests(unittest.TestCase):

    def test_request_state_survives_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            first = RequestStateManager(store)

            first.create("request-1", "chatgpt_web", "hello")
            self.assertTrue(first.update_status("request-1", "queued"))
            self.assertTrue(first.update_status("request-1", "running"))
            self.assertTrue(first.set_response("request-1", {
                "success": True,
                "result": "hello",
            }))

            second = RequestStateManager(RequestStore(directory))
            state = second.get("request-1")

            self.assertIsNotNone(state)
            self.assertEqual(state["status"], "completed")
            self.assertEqual(state["provider"], "chatgpt_web")
            self.assertIs(state["computer_use_enabled"], False)
            self.assertEqual(state["response"]["result"], "hello")

    def test_computer_use_request_intent_survives_manager_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            first = RequestStateManager(RequestStore(directory))
            first.create(
                "request-computer-use",
                "chatgpt_web",
                "inspect screen",
                computer_use_enabled=True,
            )

            second = RequestStateManager(RequestStore(directory))
            state = second.get("request-computer-use")

            self.assertIsNotNone(state)
            self.assertIs(state["computer_use_enabled"], True)

    def test_request_store_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            with self.assertRaises(ValueError):
                store.save("../escape", {})


if __name__ == "__main__":
    unittest.main()
