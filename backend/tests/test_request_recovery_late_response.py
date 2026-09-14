import tempfile
import unittest
from pathlib import Path

from agent.core.request_state import RequestStateManager
from agent.storage.request_store import RequestStore


class RequestRecoveryLateResponseTests(unittest.TestCase):
    def test_recovered_request_rejects_late_execution_response(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("recovery-late-001", "provider_a", "execute task")
            self.assertTrue(manager.update_status("recovery-late-001", "queued"))
            self.assertTrue(manager.update_status("recovery-late-001", "running"))

            recovered = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(
                recovered.get("recovery-late-001")["status"],
                "running",
            )
            self.assertEqual(recovered.recover_interrupted_requests(), 1)
            self.assertEqual(
                recovered.get("recovery-late-001")["status"],
                "failed",
            )

            accepted = recovered.set_response(
                "recovery-late-001",
                {
                    "success": True,
                    "status": "completed",
                    "result": "stale execution result",
                },
            )

            self.assertFalse(accepted)
            state = recovered.get("recovery-late-001")
            self.assertEqual(state["status"], "failed")
            self.assertEqual(
                state["response"]["reason"],
                "Execution interrupted by process restart",
            )


if __name__ == "__main__":
    unittest.main()
