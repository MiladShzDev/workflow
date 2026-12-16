import asyncio
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from agent.inference.runtime_install_operations import RuntimeInstallOperationManager


class RuntimeInstallOperationManagerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.manager = RuntimeInstallOperationManager()
        self.identity = {
            "runtime_id": "llama.cpp-cli",
            "version": "1.2.3",
            "candidate_fingerprint": "a" * 64,
        }

    async def test_latest_returns_most_recent_persisted_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "operations.sqlite3"
            manager = RuntimeInstallOperationManager(state_path=state_path, require_persistence=True)
            async def runner(_operation_id, _cancel_event, _report_progress):
                return {"status": "unexpected"}

            first = manager.start(**self.identity, runner=runner)
            latest = manager.latest()
            self.assertEqual(latest["operation_id"], first["operation_id"])
            self.assertEqual(latest["runtime_id"], self.identity["runtime_id"])

    async def test_operation_id_allows_status_retrieval_and_progress_after_start(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def runner(_operation_id, _cancel_event, report_progress):
            report_progress({"stage": "downloading", "completed": 1, "total": 3})
            started.set()
            await release.wait()
            return {"status": "installed_and_activated", **self.identity,
                    "runtime_selected_for_inference": True}

        created = self.manager.start(**self.identity, runner=runner)
        await started.wait()
        current = self.manager.get(created["operation_id"])
        self.assertEqual(current["operation_id"], created["operation_id"])
        self.assertEqual(current["stage"], "downloading")
        self.assertEqual(current["completed"], 1)
        self.assertEqual(current["total"], 3)
        release.set()
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["stage"], "complete")
        self.assertNotIn("entrypoint", final)

    async def test_native_archive_extraction_and_publication_progress_are_accepted(self):
        async def runner(_operation_id, _cancel_event, report_progress):
            report_progress({"stage": "extracting", "completed": 0, "total": 1})
            report_progress({"stage": "extracting", "completed": 1, "total": 1})
            report_progress({"stage": "publishing", "completed": 0, "total": 1})
            report_progress({"stage": "publishing", "completed": 1, "total": 1})
            return {
                "status": "installed",
                **self.identity,
                "installed_packages": [{"runtime_id": self.identity["runtime_id"], "version": self.identity["version"]}],
                "download_started": True,
                "installation_enabled": True,
                "generation_enabled": False,
            }

        created = self.manager.start(**self.identity, runner=runner)
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["stage"], "complete")
        self.assertEqual(final["result"]["status"], "installed")

    async def test_cancel_is_independent_of_original_request_and_terminal_state(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def runner(_operation_id, cancel_event, _report_progress):
            started.set()
            await release.wait()
            if cancel_event.is_set():
                raise RuntimeError("runtime_install_cancelled")
            return {"status": "installed_and_activated"}

        created = self.manager.start(**self.identity, runner=runner)
        await started.wait()
        cancel_result = self.manager.request_cancel(created["operation_id"])
        self.assertTrue(cancel_result["cancellation_requested"])
        release.set()
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "cancelled")
        self.assertEqual(final["error_code"], "RUNTIME_INSTALL_CANCELLED")
        terminal_cancel = self.manager.request_cancel(created["operation_id"])
        self.assertEqual(terminal_cancel["status"], "cancelled")

    async def test_activation_result_wins_if_cancel_races_after_commit(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def runner(_operation_id, _cancel_event, _report_progress):
            started.set()
            await release.wait()
            return {"status": "installed_and_activated", "runtime_selected_for_inference": True}

        created = self.manager.start(**self.identity, runner=runner)
        await started.wait()
        self.manager.request_cancel(created["operation_id"])
        release.set()
        await self._task(created["operation_id"])
        self.assertEqual(self.manager.get(created["operation_id"])["status"], "completed")

    async def test_only_one_nonterminal_install_can_run(self):
        release = asyncio.Event()

        async def runner(_operation_id, _cancel_event, _report_progress):
            await release.wait()
            return {"status": "installed_and_activated"}

        first = self.manager.start(**self.identity, runner=runner)
        with self.assertRaisesRegex(RuntimeError, "runtime_install_already_in_progress"):
            self.manager.start(**self.identity, runner=runner)
        release.set()
        await self._task(first["operation_id"])

    async def test_progress_payload_is_validated_and_failure_is_sanitized(self):
        async def runner(_operation_id, _cancel_event, report_progress):
            report_progress({"stage": "downloaded-from-secret-path", "completed": 0, "total": 1})
            return {"status": "installed_and_activated"}

        created = self.manager.start(**self.identity, runner=runner)
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "failed")
        self.assertEqual(final["error_code"], "RUNTIME_INSTALL_FAILED")
        self.assertNotIn("secret-path", str(final))

    async def test_installed_inactive_result_is_a_successful_terminal_operation(self):
        async def runner(_operation_id, _cancel_event, report_progress):
            report_progress({"stage": "downloading", "completed": 1, "total": 2})
            report_progress({"stage": "staging", "completed": 2, "total": 2})
            report_progress({"stage": "installing", "completed": 2, "total": 2})
            return {
                "status": "installed",
                **self.identity,
                "installed_packages": [{"runtime_id": self.identity["runtime_id"], "version": self.identity["version"]}],
                "download_started": True,
                "installation_enabled": True,
                "generation_enabled": False,
            }

        created = self.manager.start(**self.identity, runner=runner)
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["stage"], "complete")
        self.assertEqual(final["result"]["status"], "installed")
        self.assertFalse(final["result"]["generation_enabled"])

    async def test_terminal_operation_survives_manager_recreation(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "operations.sqlite3"
            first_manager = RuntimeInstallOperationManager(state_path)

            async def runner(_operation_id, _cancel_event, _report_progress):
                return {"status": "installed_and_activated", **self.identity}

            created = first_manager.start(**self.identity, runner=runner)
            await self._task_for(first_manager, created["operation_id"])
            second_manager = RuntimeInstallOperationManager(state_path)
            recovered = second_manager.get(created["operation_id"])
            self.assertEqual(recovered["status"], "completed")
            self.assertEqual(recovered["stage"], "complete")
            self.assertEqual(recovered["runtime_id"], self.identity["runtime_id"])

    async def test_nonterminal_operation_is_marked_interrupted_after_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "operations.sqlite3"
            first_manager = RuntimeInstallOperationManager(state_path)

            async def runner(_operation_id, _cancel_event, _report_progress):
                return {"status": "installed_and_activated", **self.identity}

            created = first_manager.start(**self.identity, runner=runner)
            await self._task_for(first_manager, created["operation_id"])
            with closing(sqlite3.connect(state_path)) as connection, connection:
                connection.execute(
                        "UPDATE runtime_install_operations SET status=?, stage=?, error_code=NULL WHERE operation_id=?",
                        ("running", "downloading", created["operation_id"]),
                    )

            restarted_manager = RuntimeInstallOperationManager(state_path)
            recovered = restarted_manager.get(created["operation_id"])
            self.assertEqual(recovered["status"], "failed")
            self.assertEqual(recovered["stage"], "failed")
            self.assertEqual(recovered["error_code"], "RUNTIME_INSTALL_INTERRUPTED_BY_RESTART")

    async def test_cancel_from_second_manager_is_observed_by_active_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / "operations.sqlite3"
            active_manager = RuntimeInstallOperationManager(state_path)
            cancel_manager = RuntimeInstallOperationManager(state_path)
            started = asyncio.Event()

            async def runner(_operation_id, cancel_event, _report_progress):
                started.set()
                while not cancel_event.is_set():
                    await asyncio.sleep(0.01)
                raise RuntimeError("runtime_install_cancelled")

            created = active_manager.start(**self.identity, runner=runner)
            await started.wait()

            cancel_result = cancel_manager.request_cancel(created["operation_id"])
            self.assertTrue(cancel_result["cancellation_requested"])
            await self._task_for(active_manager, created["operation_id"])

            final = active_manager.get(created["operation_id"])
            self.assertEqual(final["status"], "cancelled")
            self.assertEqual(final["stage"], "cancelled")
            self.assertEqual(final["error_code"], "RUNTIME_INSTALL_CANCELLED")

    async def test_operation_preserves_validated_installer_error_code(self):
        async def runner(_operation_id, _cancel_event, _report_progress):
            error = RuntimeError("private diagnostic detail")
            error.operation_error_code = "LLAMA_CPP_ARCHIVE_VALIDATION_FAILED"
            raise error

        created = self.manager.start(**self.identity, runner=runner)
        await self._task(created["operation_id"])
        final = self.manager.get(created["operation_id"])
        self.assertEqual(final["status"], "failed")
        self.assertEqual(final["error_code"], "LLAMA_CPP_ARCHIVE_VALIDATION_FAILED")
        self.assertNotIn("private diagnostic detail", str(final))

    async def test_durable_manager_fails_closed_when_state_directory_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "not-created" / "operations.sqlite3"
            manager = RuntimeInstallOperationManager(missing_path, require_persistence=True)

            async def runner(_operation_id, _cancel_event, _report_progress):
                return {"status": "installed_and_activated"}

            with self.assertRaisesRegex(RuntimeError, "runtime_operation_state_unavailable"):
                manager.start(**self.identity, runner=runner)

    async def _task_for(self, manager, operation_id):
        operation = manager._operations[operation_id]
        if operation.task is not None:
            await operation.task

    async def _task(self, operation_id):
        operation = self.manager._operations[operation_id]
        if operation.task is not None:
            await operation.task


if __name__ == "__main__":
    unittest.main()
