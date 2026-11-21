import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.local_client_auth import require_local_desktop_client
from api.runtime_activation import router


class FakeActivationController:
    def __init__(self):
        self.activate_calls = []
        self.rollback_calls = 0

    def status(self):
        return {
            "active_runtime": {"runtime_id": "runtime.test", "version": "1.2.3"},
            "installed_runtimes": [
                {"runtime_id": "runtime.test", "version": "1.2.3"},
                {"runtime_id": "runtime.test", "version": "1.0.0"},
            ],
            "rollback_available": True,
            "recovery_status": "active",
        }

    def activate(self, *, runtime_id, version):
        self.activate_calls.append((runtime_id, version))
        return {"status": "active", "runtime_id": runtime_id, "version": version}

    def rollback(self):
        self.rollback_calls += 1
        return {
            "status": "rolled_back",
            "active_runtime": {"runtime_id": "runtime.test", "version": "1.0.0"},
        }


class RuntimeActivationApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.controller = FakeActivationController()
        self.app.state.runtime_activation_controller = self.controller
        self.app.state.runtime_activation_recovery_error = None
        self.app.state.runtime_activation_recovery_status = "active"
        self.client = TestClient(self.app)

    def test_main_app_registers_activation_lifecycle_routes(self):
        from main import app

        paths = set(app.openapi()["paths"])
        self.assertIn(
            "/api/v1/native-inference/runtime-activation/status",
            paths,
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-activation/activate",
            paths,
        )
        self.assertIn(
            "/api/v1/native-inference/runtime-activation/rollback",
            paths,
        )

    def test_blank_runtime_identity_is_rejected(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-activation/activate",
            json={"runtime_id": " ", "version": "1.2.3"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.controller.activate_calls, [])

    def test_status_exposes_only_public_runtime_identity(self):
        response = self.client.get("/api/v1/native-inference/runtime-activation/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "active_runtime": {"runtime_id": "runtime.test", "version": "1.2.3"},
            "installed_runtimes": [
                {"runtime_id": "runtime.test", "version": "1.2.3"},
                {"runtime_id": "runtime.test", "version": "1.0.0"},
            ],
            "rollback_available": True,
            "recovery_status": "active",
        })

    def test_activation_accepts_identity_only_and_returns_exact_result(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-activation/activate",
            json={"runtime_id": "runtime.test", "version": "1.2.3"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "active",
            "runtime_id": "runtime.test",
            "version": "1.2.3",
            "activation_started": True,
        })
        self.assertEqual(self.controller.activate_calls, [("runtime.test", "1.2.3")])

    def test_client_cannot_supply_probe_or_path_policy(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-activation/activate",
            json={
                "runtime_id": "runtime.test",
                "version": "1.2.3",
                "executable_path": "/tmp/untrusted",
                "required_capabilities": ["anything"],
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.controller.activate_calls, [])

    def test_rollback_returns_only_active_identity(self):
        response = self.client.post("/api/v1/native-inference/runtime-activation/rollback")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "rolled_back",
            "active_runtime": {"runtime_id": "runtime.test", "version": "1.0.0"},
        })
        self.assertEqual(self.controller.rollback_calls, 1)

    def test_missing_controller_fails_closed(self):
        self.app.state.runtime_activation_controller = None
        response = self.client.post(
            "/api/v1/native-inference/runtime-activation/activate",
            json={"runtime_id": "runtime.test", "version": "1.2.3"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_UNAVAILABLE",
        )

    def test_failed_startup_recovery_blocks_lifecycle_operations(self):
        self.app.state.runtime_activation_recovery_error = "recovery_failed"
        response = self.client.get("/api/v1/native-inference/runtime-activation/status")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE",
        )

    def test_invalid_startup_recovery_result_blocks_lifecycle_operations(self):
        self.app.state.runtime_activation_recovery_error = "recovery_result_invalid"
        self.app.state.runtime_activation_recovery_status = "failed"
        response = self.client.get("/api/v1/native-inference/runtime-activation/status")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE",
        )

    def test_uncompleted_startup_recovery_blocks_all_lifecycle_operations(self):
        for recovery_status in (None, "not_configured", "not_run", "failed"):
            with self.subTest(recovery_status=recovery_status):
                self.app.state.runtime_activation_recovery_error = None
                self.app.state.runtime_activation_recovery_status = recovery_status

                responses = (
                    self.client.get("/api/v1/native-inference/runtime-activation/status"),
                    self.client.post(
                        "/api/v1/native-inference/runtime-activation/activate",
                        json={"runtime_id": "runtime.test", "version": "1.2.3"},
                    ),
                    self.client.post("/api/v1/native-inference/runtime-activation/rollback"),
                )

                for response in responses:
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(
                        response.json()["detail"]["code"],
                        "RUNTIME_ACTIVATION_RECOVERY_UNAVAILABLE",
                    )
                self.assertEqual(self.controller.activate_calls, [])
                self.assertEqual(self.controller.rollback_calls, 0)

    def test_controller_status_cannot_report_recovery_not_run_after_api_gate(self):
        self.controller.status = lambda: {
            "active_runtime": None,
            "installed_runtimes": [],
            "rollback_available": False,
            "recovery_status": "not_run",
        }
        response = self.client.get("/api/v1/native-inference/runtime-activation/status")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_RESPONSE_INVALID",
        )

    def test_controller_response_with_private_paths_is_rejected(self):
        self.controller.status = lambda: {
            "active_runtime": None,
            "installed_runtimes": [],
            "rollback_available": False,
            "recovery_status": "not_run",
            "entrypoint": "/private/runtime/bin/engine",
        }
        response = self.client.get("/api/v1/native-inference/runtime-activation/status")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_ACTIVATION_RESPONSE_INVALID",
        )


if __name__ == "__main__":
    unittest.main()
