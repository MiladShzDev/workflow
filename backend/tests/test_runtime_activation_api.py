import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.managed_storage import ManagedInferenceStorage
from agent.inference.runtime_packages import PlatformTarget
from agent.inference.runtime_registry import ManagedRuntimeRegistry, RuntimeRecord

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
            "/api/v1/native-inference/runtime-activation/inventory",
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

    def test_inventory_reads_persisted_records_without_activation_controller(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = PlatformTarget("darwin", "arm64", "metal", "macos-arm64")
            record = RuntimeRecord(
                runtime_id="llama.cpp-cli",
                version="b12846",
                target=target,
                package_sha256=None,
                manifest_sequence=None,
                manifest_sha256=None,
                candidate_fingerprint="c" * 64,
                package_directory="llama.cpp-cli/b12846",
                entrypoint="bin/llama-cli",
                installed_at="2026-11-29T10:00:00+00:00",
                active=True,
                source_kind="direct_upstream_release",
                upstream_source="https://github.com/ggml-org/llama.cpp",
                release_repository="ggml-org/llama.cpp",
                release_tag="b12846",
                asset_name="llama-b12846-bin-macos-arm64.tar.gz",
                asset_url=(
                    "https://github.com/ggml-org/llama.cpp/releases/download/"
                    "b12846/llama-b12846-bin-macos-arm64.tar.gz"
                ),
                asset_size_bytes=1024,
                asset_sha256="a" * 64,
                publisher_sha256=None,
                publisher_digest_status="not_provided",
            )
            ManagedRuntimeRegistry(root).register(record)
            self.app.state.runtime_activation_controller = None
            self.app.state.runtime_activation_recovery_status = "not_configured"
            storage = ManagedInferenceStorage(
                app_state_root=root,
                runtime_root=root / "runtimes",
                model_root=root / "models",
            )
            with patch(
                "api.runtime_activation.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ):
                response = self.client.get(
                    "/api/v1/native-inference/runtime-activation/inventory"
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "installed_runtimes": [
                {"runtime_id": "llama.cpp-cli", "version": "b12846", "active": True}
            ]
        })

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
