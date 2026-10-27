import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.native_inference import router
from agent.inference.official_runtime_catalog import OfficialRuntimeDiscoveryError


class OfficialRuntimeDiscoveryEndpointTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def test_endpoint_returns_discovery_only_candidates_for_detected_target(self):
        expected = {
            "catalog_id": "myagent.official-runtime-sources",
            "runtime_id": "llama.cpp-cli",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal", "abi": "macos-arm64"},
            "status": "discovered",
            "install_authorized": False,
            "candidates": [{"asset_name": "example.zip", "installable": False}],
        }
        profile = SimpleNamespace(os_name="darwin", architecture="arm64")
        with patch("api.native_inference.SystemProfiler.profile_system", return_value=profile), patch(
            "api.native_inference.SystemProfiler._metal_support", return_value=True
        ), patch(
            "agent.inference.official_runtime_catalog.OfficialLlamaCppReleaseCatalog.candidates",
            new=AsyncMock(return_value=expected),
        ) as candidates:
            response = self.client.get("/api/v1/native-inference/runtime-catalog/official-sources")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        self.assertFalse(response.json()["install_authorized"])
        self.assertFalse(response.json()["candidates"][0]["installable"])
        candidates.assert_awaited_once_with({
            "os": "darwin", "architecture": "arm64", "backend": "metal", "abi": "macos-arm64",
        })

    def test_endpoint_maps_official_source_failure_to_gateway_error(self):
        profile = SimpleNamespace(os_name="darwin", architecture="arm64")
        with patch("api.native_inference.SystemProfiler.profile_system", return_value=profile), patch(
            "api.native_inference.SystemProfiler._metal_support", return_value=True
        ), patch(
            "agent.inference.official_runtime_catalog.OfficialLlamaCppReleaseCatalog.candidates",
            new=AsyncMock(side_effect=OfficialRuntimeDiscoveryError("official_runtime_source_unavailable")),
        ):
            response = self.client.get("/api/v1/native-inference/runtime-catalog/official-sources")

        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"]["code"], "OFFICIAL_RUNTIME_SOURCE_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
