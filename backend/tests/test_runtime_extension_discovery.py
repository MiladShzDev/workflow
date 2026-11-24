from __future__ import annotations

import json
import unittest
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference.runtime_extension_discovery import RuntimeExtensionDiscoveryService
from agent.inference.runtime_extension_resolution import RuntimeSourceConnectorRegistry
from api.local_client_auth import require_local_desktop_client
from api.runtime_extensions import router


def descriptor_payload():
    return {
        "schema_version": 1,
        "descriptor_id": "acme-runtime.descriptor",
        "publisher": {
            "publisher_id": "acme",
            "display_name": "Acme",
            "homepage": "https://acme.example",
        },
        "runtime": {
            "runtime_id": "acme-runtime",
            "display_name": "Acme Runtime",
            "version": "1.2.3",
        },
        "source": {
            "kind": "github_release",
            "origin": "https://github.com",
            "repository": "acme/runtime",
        },
        "targets": [{
            "target_id": "darwin-arm64",
            "operating_system": "darwin",
            "architecture": "arm64",
            "abi": "generic",
        }],
        "artifacts": [{
            "artifact_id": "runtime",
            "target_id": "darwin-arm64",
            "source_ref": "release:runtime.zip",
            "media_type": "application/zip",
            "size_bytes": 128,
            "sha256": "a" * 64,
        }],
        "requirements": [{
            "requirement_id": "ram",
            "kind": "memory",
            "name": "ram_gib",
            "constraint": ">=8",
            "required": True,
        }],
        "dependencies": [],
        "installation": {
            "adapter_id": "archive.v1",
            "operations": ["download_artifact", "verify_sha256", "extract_archive", "register_runtime"],
        },
        "inference": {
            "protocol": "openai_http",
            "formats": ["gguf"],
            "tasks": ["text_generation"],
        },
        "probes": [{
            "probe_id": "health",
            "kind": "http_health",
            "timeout_seconds": 5,
        }],
    }


class FakeConnector:
    source_kind = "github_release"
    allowed_origins = ("https://github.com",)

    def discover(self, query, limit):
        return (json.dumps(descriptor_payload()),)


class FakeProfiler:
    def profile_system(self, storage_path=None):
        return SimpleNamespace(
            os_name="Darwin",
            architecture="arm64",
            total_ram_bytes=16 * 1024**3,
            available_ram_bytes=8 * 1024**3,
            available_storage_bytes=100 * 1024**3,
            accelerator="Apple GPU",
            accelerator_memory_bytes=None,
            available_device_memory_bytes=None,
        )


class RuntimeExtensionDiscoveryTests(unittest.TestCase):
    def _service(self):
        connectors = RuntimeSourceConnectorRegistry()
        connectors.register(FakeConnector())
        return RuntimeExtensionDiscoveryService(
            connectors,
            profiler_factory=FakeProfiler,
            metal_probe=lambda: None,
        )

    def test_measured_host_facts_feed_descriptor_requirement_resolution(self):
        result = self._service().discover(query="acme")
        self.assertEqual(result["host"]["operating_system"], "darwin")
        self.assertEqual(result["host"]["architecture"], "arm64")
        self.assertEqual(result["host"]["abi"], "generic")
        self.assertEqual(result["host"]["accelerator"], "cpu")
        candidate = result["candidates"][0]
        self.assertEqual(candidate["compatibility_state"], "compatible")
        self.assertEqual(candidate["trust_state"], "unverified")
        self.assertFalse(candidate["installable"])
        self.assertEqual(
            candidate["installability_reason_code"],
            "DESCRIPTOR_SIGNATURE_AND_UMRMP_CANDIDATE_REQUIRED",
        )
        self.assertTrue(result["discovery_is_read_only"])
        self.assertFalse(result["installation_authorized"])

    def test_api_exposes_host_backed_discovery(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        app.state.runtime_extension_discovery_service = self._service()
        response = TestClient(app).get(
            "/api/v1/runtime-extensions/discovery",
            params={"q": "acme", "limit_per_source": 5},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["candidates"][0]["runtime_id"], "acme-runtime")

    def test_main_app_registers_runtime_extension_discovery_route(self):
        from main import app

        self.assertIn("/api/v1/runtime-extensions/discovery", app.openapi()["paths"])
        self.assertEqual(
            app.state.runtime_extension_source_connectors.discover(
                query="no-matching-runtime",
                source_kinds=("github_release",),
            ),
            (),
        )

    def test_api_fails_closed_without_composed_discovery_service(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        response = TestClient(app).get("/api/v1/runtime-extensions/discovery")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "RUNTIME_EXTENSION_DISCOVERY_UNAVAILABLE",
        )


if __name__ == "__main__":
    unittest.main()
