from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.runtime_activation_startup import (
    reconcile_stable_diffusion_cpp_at_startup,
    recover_runtime_activation_at_startup,
    recover_runtime_installations_at_startup,
)


class RuntimeActivationStartupRecoveryTests(unittest.IsolatedAsyncioTestCase):
    def _app(self, controller=None):
        return SimpleNamespace(
            state=SimpleNamespace(
                runtime_activation_controller=controller,
                runtime_activation_recovery_error="stale_error",
                runtime_activation_recovery_status="stale_status",
            )
        )

    async def test_unconfigured_controller_is_explicitly_reported(self):
        app = self._app()

        result = await recover_runtime_activation_at_startup(app)

        self.assertEqual(result, "not_configured")
        self.assertEqual(app.state.runtime_activation_recovery_status, "not_configured")
        self.assertIsNone(app.state.runtime_activation_recovery_error)

    async def test_controller_without_recovery_method_fails_closed(self):
        app = self._app(SimpleNamespace())

        result = await recover_runtime_activation_at_startup(app)

        self.assertEqual(result, "failed")
        self.assertEqual(app.state.runtime_activation_recovery_status, "failed")
        self.assertEqual(app.state.runtime_activation_recovery_error, "recovery_unavailable")

    async def test_recovery_runs_off_event_loop_and_records_valid_results(self):
        event_loop_thread = threading.get_ident()
        for expected in ("active", "rolled_back", "deactivated"):
            with self.subTest(expected=expected):
                worker_threads = []
                controller = SimpleNamespace(
                    recover=lambda expected=expected, worker_threads=worker_threads: (
                        worker_threads.append(threading.get_ident()) or expected
                    )
                )
                app = self._app(controller)

                result = await recover_runtime_activation_at_startup(app)

                self.assertEqual(result, expected)
                self.assertEqual(len(worker_threads), 1)
                self.assertNotEqual(worker_threads[0], event_loop_thread)
                self.assertEqual(app.state.runtime_activation_recovery_status, expected)
                self.assertIsNone(app.state.runtime_activation_recovery_error)

    async def test_recovery_exception_sets_fail_closed_error(self):
        def fail():
            raise OSError("simulated recovery failure")

        app = self._app(SimpleNamespace(recover=fail))

        with self.assertLogs(
            "agent.inference.runtime_activation_startup",
            level="ERROR",
        ):
            result = await recover_runtime_activation_at_startup(app)

        self.assertEqual(result, "failed")
        self.assertEqual(app.state.runtime_activation_recovery_status, "failed")
        self.assertEqual(app.state.runtime_activation_recovery_error, "recovery_failed")

    async def test_unrecognized_recovery_result_fails_closed(self):
        app = self._app(SimpleNamespace(recover=lambda: "success"))

        with self.assertLogs(
            "agent.inference.runtime_activation_startup",
            level="ERROR",
        ):
            result = await recover_runtime_activation_at_startup(app)

        self.assertEqual(result, "failed")
        self.assertEqual(app.state.runtime_activation_recovery_status, "failed")
        self.assertEqual(
            app.state.runtime_activation_recovery_error,
            "recovery_result_invalid",
        )

    async def test_installation_recovery_is_noop_when_storage_is_not_provisioned(self):
        app = self._app()
        storage = SimpleNamespace(
            app_state_root=Path("/missing/myagent-state"),
            runtime_root=Path("/missing/myagent-state/runtimes"),
        )
        with patch(
            "agent.inference.runtime_activation_startup.ManagedInferenceStorage.from_environment",
            return_value=storage,
        ), patch(
            "agent.inference.runtime_activation_startup.RuntimeManifestV2Installer.recover_abandoned_installations"
        ) as recover:
            result = await recover_runtime_installations_at_startup(app)

        self.assertEqual(result, "not_configured")
        self.assertEqual(app.state.runtime_install_recovery_status, "not_configured")
        recover.assert_not_called()

    async def test_installation_recovery_runs_off_event_loop_for_existing_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            state_root = Path(directory)
            runtime_root = state_root / "runtimes"
            runtime_root.mkdir(mode=0o700)
            storage = SimpleNamespace(
                app_state_root=state_root,
                runtime_root=runtime_root,
            )
            app = self._app()
            loop_thread = threading.get_ident()
            worker_threads = []

            def recover(**_kwargs):
                worker_threads.append(threading.get_ident())

            with patch(
                "agent.inference.runtime_activation_startup.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ), patch(
                "agent.inference.runtime_activation_startup.RuntimeManifestV2Installer.recover_abandoned_installations",
                side_effect=recover,
            ) as recovery:
                result = await recover_runtime_installations_at_startup(app)

            self.assertEqual(result, "recovered")
            self.assertEqual(app.state.runtime_install_recovery_status, "recovered")
            self.assertEqual(len(worker_threads), 1)
            self.assertNotEqual(worker_threads[0], loop_thread)
            recovery.assert_called_once_with(
                app_state_root=state_root,
                runtime_root=runtime_root,
            )

    async def test_installation_recovery_fails_closed_for_runtime_root_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            state_root = Path(directory)
            target_root = state_root / "target"
            target_root.mkdir()
            runtime_root = state_root / "runtimes"
            try:
                runtime_root.symlink_to(target_root, target_is_directory=True)
            except OSError:
                self.skipTest("directory symlinks are unavailable on this host")
            storage = SimpleNamespace(
                app_state_root=state_root,
                runtime_root=runtime_root,
            )
            app = self._app()
            with patch(
                "agent.inference.runtime_activation_startup.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ):
                result = await recover_runtime_installations_at_startup(app)

        self.assertEqual(result, "failed")
        self.assertEqual(app.state.runtime_install_recovery_status, "failed")


    async def test_stable_diffusion_startup_reconciliation_runs_off_event_loop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            storage = SimpleNamespace(
                app_state_root=root,
                runtime_root=root / "runtimes",
            )
            storage.runtime_root.mkdir()
            app = self._app()
            app.state.runtime_install_recovery_status = "recovered"
            loop_thread = threading.get_ident()
            worker_threads = []

            def reconcile(**_kwargs):
                worker_threads.append(threading.get_ident())
                return "active"

            with (
                patch(
                    "agent.inference.runtime_activation_startup.ManagedInferenceStorage.from_environment",
                    return_value=storage,
                ),
                patch(
                    "agent.inference.runtime_activation_startup.RuntimeManifestV2Installer.reconcile_stable_diffusion_cpp_at_startup",
                    side_effect=reconcile,
                ) as reconciliation,
            ):
                result = await reconcile_stable_diffusion_cpp_at_startup(app)

            self.assertEqual(result, "active")
            self.assertEqual(app.state.stable_diffusion_cpp_startup_status, "active")
            self.assertEqual(len(worker_threads), 1)
            self.assertNotEqual(worker_threads[0], loop_thread)
            reconciliation.assert_called_once_with(
                app_state_root=root,
                runtime_root=storage.runtime_root,
            )

    async def test_stable_diffusion_startup_reconciliation_is_blocked_after_install_recovery_failure(self):
        app = self._app()
        app.state.runtime_install_recovery_status = "failed"
        with patch(
            "agent.inference.runtime_activation_startup.ManagedInferenceStorage.from_environment"
        ) as storage:
            result = await reconcile_stable_diffusion_cpp_at_startup(app)

        self.assertEqual(result, "blocked")
        self.assertEqual(app.state.stable_diffusion_cpp_startup_status, "blocked")
        storage.assert_not_called()

    async def test_missing_application_state_is_rejected(self):
        with self.assertRaisesRegex(TypeError, "fastapi_application_state_required"):
            await recover_runtime_activation_at_startup(SimpleNamespace())


if __name__ == "__main__":
    unittest.main()
