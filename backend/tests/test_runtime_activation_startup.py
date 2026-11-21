from __future__ import annotations

import threading
import unittest
from types import SimpleNamespace

from agent.inference.runtime_activation_startup import (
    recover_runtime_activation_at_startup,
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

    async def test_missing_application_state_is_rejected(self):
        with self.assertRaisesRegex(TypeError, "fastapi_application_state_required"):
            await recover_runtime_activation_at_startup(SimpleNamespace())


if __name__ == "__main__":
    unittest.main()
