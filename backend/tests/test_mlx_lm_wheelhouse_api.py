from __future__ import annotations

import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.local_client_auth import require_local_desktop_client
from agent.inference.mlx_lm_wheelhouse_acquisition import (
    MlxLmWheelhouseAcquisitionError,
)
from api.runtime_discovery import router


class MlxLmWheelhouseApiTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(app)
        self.storage = SimpleNamespace(app_state_root=Path("/tmp/myagent-mlx-lm-test"))
        self.profile = SimpleNamespace(os_name="darwin", architecture="arm64")
        self.target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="metal", abi="macos-arm64"
        )
        self.release_set = SimpleNamespace(
            wheelhouse_fingerprint="a" * 64,
            to_dict=lambda: {"wheelhouse_fingerprint": "a" * 64},
        )

    def _host_patches(self):
        return (
            patch(
                "api.runtime_discovery.ManagedInferenceStorage.from_environment",
                return_value=self.storage,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler.profile_system",
                return_value=self.profile,
            ),
            patch(
                "api.runtime_discovery.PlatformCapabilityDetector.detect_profile",
                return_value=self.target,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler._metal_support",
                return_value=True,
            ),
        )

    def test_review_resolves_exact_release_set_for_metal_target(self):
        with ExitStack() as stack:
            for host_patch in self._host_patches():
                stack.enter_context(host_patch)
            resolver = stack.enter_context(patch(
                "api.runtime_discovery.MlxLmPyPiReleaseResolver.resolve",
                new=AsyncMock(return_value=self.release_set),
            ))
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/mlx-lm/pypi/review"
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "review_required")
        self.assertEqual(
            response.json()["release_set"]["wheelhouse_fingerprint"],
            "a" * 64,
        )
        resolver.assert_awaited_once()

    def test_acquisition_requires_consent(self):
        response = self.client.post(
            "/api/v1/native-inference/runtime-discovery/mlx-lm/pypi/acquire",
            json={"consent": False, "review_fingerprint": "a" * 64},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MLX_LM_PYPI_EXPLICIT_CONSENT_REQUIRED",
        )

    def test_acquisition_rejects_stale_review_before_downloading(self):
        with ExitStack() as stack:
            for host_patch in self._host_patches():
                stack.enter_context(host_patch)
            stack.enter_context(patch(
                "api.runtime_discovery.MlxLmPyPiReleaseResolver.resolve",
                new=AsyncMock(return_value=self.release_set),
            ))
            acquire = stack.enter_context(patch(
                "api.runtime_discovery.MlxLmWheelhouseAcquirer.acquire",
                new=AsyncMock(),
            ))
            response = self.client.post(
                "/api/v1/native-inference/runtime-discovery/mlx-lm/pypi/acquire",
                json={"consent": True, "review_fingerprint": "b" * 64},
            )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"], "MLX_LM_PYPI_REVIEW_STALE"
        )
        acquire.assert_not_awaited()


    def test_acquisition_timeout_returns_safe_progress_diagnostics(self):
        diagnostics = {
            "current_project": "mlx-lm",
            "current_expected_bytes": 100,
            "current_received_bytes": 40,
            "completed_packages": 1,
            "downloaded_bytes": 80,
            "package_count": 3,
            "total_expected_bytes": 300,
            "elapsed_seconds": 300.0,
            "deadline_seconds": 300,
        }
        with ExitStack() as stack:
            for host_patch in self._host_patches():
                stack.enter_context(host_patch)
            stack.enter_context(patch(
                "api.runtime_discovery.MlxLmPyPiReleaseResolver.resolve",
                new=AsyncMock(return_value=self.release_set),
            ))
            stack.enter_context(patch(
                "api.runtime_discovery.MlxLmWheelhouseAcquirer.acquire",
                new=AsyncMock(side_effect=MlxLmWheelhouseAcquisitionError(
                    "mlx_lm_wheelhouse_acquisition_timeout",
                    diagnostics=diagnostics,
                )),
            ))
            response = self.client.post(
                "/api/v1/native-inference/runtime-discovery/mlx-lm/pypi/acquire",
                json={"consent": True, "review_fingerprint": "a" * 64},
            )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json()["detail"]["code"],
            "MLX_LM_WHEELHOUSE_ACQUISITION_TIMEOUT",
        )
        self.assertEqual(response.json()["detail"]["diagnostics"], diagnostics)

    def test_acquisition_passes_exact_reviewed_wheelhouse_and_consent(self):
        acquired = {
            "wheelhouse_id": "a" * 64,
            "byte_verification_status": "verified_against_pypi_release_metadata",
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
        }
        with ExitStack() as stack:
            for host_patch in self._host_patches():
                stack.enter_context(host_patch)
            stack.enter_context(patch(
                "api.runtime_discovery.MlxLmPyPiReleaseResolver.resolve",
                new=AsyncMock(return_value=self.release_set),
            ))
            acquire = stack.enter_context(patch(
                "api.runtime_discovery.MlxLmWheelhouseAcquirer.acquire",
                new=AsyncMock(return_value=acquired),
            ))
            response = self.client.post(
                "/api/v1/native-inference/runtime-discovery/mlx-lm/pypi/acquire",
                json={"consent": True, "review_fingerprint": "a" * 64},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "downloaded_and_verified")
        self.assertEqual(response.json()["installation_status"], "not_installed")
        self.assertFalse(response.json()["wheelhouse"]["installable"])
        acquire.assert_awaited_once()
        self.assertEqual(
            acquire.await_args.kwargs["destination_root"],
            self.storage.app_state_root / "mlx-lm-wheelhouses",
        )
        self.assertIs(acquire.await_args.args[0], self.release_set)
        self.assertIs(acquire.await_args.kwargs["consent"], True)


if __name__ == "__main__":
    unittest.main()
