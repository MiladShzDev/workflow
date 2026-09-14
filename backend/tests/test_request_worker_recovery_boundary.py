import asyncio
import tempfile
import unittest
from pathlib import Path

from agent.core.request_state import RequestStateManager
from agent.execution.request_worker import RequestWorker
from agent.storage.request_store import RequestStore


class RequestWorkerRecoveryBoundaryTests(unittest.TestCase):
    def test_recovered_queued_request_cannot_be_resubmitted(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("queued-recovery-001", "provider_a", "execute task")
            self.assertTrue(
                manager.update_status("queued-recovery-001", "queued")
            )

            recovered = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(
                recovered.get("queued-recovery-001")["status"],
                "queued",
            )
            self.assertEqual(recovered.recover_interrupted_requests(), 1)
            self.assertEqual(
                recovered.get("queued-recovery-001")["status"],
                "failed",
            )

            worker = RequestWorker(object())
            submitted = asyncio.run(
                worker.submit(
                    request_id="queued-recovery-001",
                    project_id="project",
                    capability="coding",
                    task="execute task",
                    request_manager=recovered,
                )
            )

            self.assertFalse(submitted)
            self.assertFalse(worker.is_running("queued-recovery-001"))

    def test_recovered_running_request_cannot_be_resubmitted(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RequestStore(directory)
            manager = RequestStateManager(store)
            manager.create("running-recovery-001", "provider_a", "execute task")
            self.assertTrue(
                manager.update_status("running-recovery-001", "queued")
            )
            self.assertTrue(
                manager.update_status("running-recovery-001", "running")
            )

            recovered = RequestStateManager(RequestStore(Path(directory)))
            self.assertEqual(
                recovered.get("running-recovery-001")["status"],
                "running",
            )
            self.assertEqual(recovered.recover_interrupted_requests(), 1)
            self.assertEqual(
                recovered.get("running-recovery-001")["status"],
                "failed",
            )

            worker = RequestWorker(object())
            submitted = asyncio.run(
                worker.submit(
                    request_id="running-recovery-001",
                    project_id="project",
                    capability="coding",
                    task="execute task",
                    request_manager=recovered,
                )
            )

            self.assertFalse(submitted)
            self.assertFalse(worker.is_running("running-recovery-001"))


if __name__ == "__main__":
    unittest.main()
