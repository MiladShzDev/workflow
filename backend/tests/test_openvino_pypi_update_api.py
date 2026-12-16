from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.local_client_auth import require_local_desktop_client
from api.runtime_discovery import router


class OpenVinoPyPiUpdateApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.state_root = Path(self.temporary.name)
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(app)

    def test_returns_registry_backed_update_check_for_supported_host(self):
        storage = SimpleNamespace(app_state_root=self.state_root)
        target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="cpu"
        )
        result = {
            "schema": "myagent.openvino-pypi-update-check.v1",
            "update_available": None,
            "packages": [],
        }
        with (
            patch(
                "api.runtime_discovery.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler.profile_system",
                return_value=SimpleNamespace(os_name="macos", architecture="arm64"),
            ),
            patch(
                "api.runtime_discovery.PlatformCapabilityDetector.detect",
                return_value=target,
            ),
            patch(
                "api.runtime_discovery.OpenVinoPyPiUpdateChecker.check",
                new=AsyncMock(return_value=result),
            ) as check,
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/openvino/pypi/updates"
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(
            body["installed_version_source"], "managed_runtime_registry"
        )
        self.assertEqual(body["installed_version_resolution"]["openvino"], "not_registered")
        self.assertEqual(body["target"]["architecture"], "arm64")
        check.assert_awaited_once_with(installed_versions={
            "openvino": None,
            "openvino-genai": None,
            "openvino-tokenizers": None,
        })

    def test_rejects_unsupported_host(self):
        storage = SimpleNamespace(app_state_root=self.state_root)
        target = SimpleNamespace(
            os_name="linux", architecture="x86_64", backend="cpu"
        )
        with (
            patch(
                "api.runtime_discovery.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler.profile_system",
                return_value=SimpleNamespace(os_name="linux", architecture="x86_64"),
            ),
            patch(
                "api.runtime_discovery.PlatformCapabilityDetector.detect",
                return_value=target,
            ),
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/openvino/pypi/updates"
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "OPENVINO_PYPI_UPDATE_TARGET_UNSUPPORTED",
        )


    def test_reads_all_installed_versions_from_one_openvino_runtime_record(self):
        storage = SimpleNamespace(app_state_root=self.state_root)
        target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="cpu"
        )
        packages = (
            ("openvino", "2026.4.1"),
            ("openvino-genai", "2026.4.1.0"),
            ("openvino-tokenizers", "2026.4.1.0"),
        )
        record = SimpleNamespace(
            runtime_id="openvino",
            target=target,
            active=True,
            installed_packages=packages,
        )
        result = {
            "schema": "myagent.openvino-pypi-update-check.v1",
            "update_available": False,
            "packages": [],
        }
        with (
            patch(
                "api.runtime_discovery.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler.profile_system",
                return_value=SimpleNamespace(os_name="macos", architecture="arm64"),
            ),
            patch(
                "api.runtime_discovery.PlatformCapabilityDetector.detect",
                return_value=target,
            ),
            patch(
                "api.runtime_discovery.ManagedRuntimeRegistry.list",
                return_value=[record],
            ),
            patch(
                "api.runtime_discovery.OpenVinoPyPiUpdateChecker.check",
                new=AsyncMock(return_value=result),
            ) as check,
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/openvino/pypi/updates"
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(
            body["installed_version_resolution"],
            {project: "active_runtime_record" for project, _version in packages},
        )
        check.assert_awaited_once_with(installed_versions=dict(packages))

    def test_multiple_openvino_runtime_records_remain_ambiguous(self):
        storage = SimpleNamespace(app_state_root=self.state_root)
        target = SimpleNamespace(
            os_name="darwin", architecture="arm64", backend="cpu"
        )
        record = SimpleNamespace(
            runtime_id="openvino",
            target=target,
            active=False,
            installed_packages=(
                ("openvino", "2026.4.1"),
                ("openvino-genai", "2026.4.1.0"),
                ("openvino-tokenizers", "2026.4.1.0"),
            ),
        )
        result = {
            "schema": "myagent.openvino-pypi-update-check.v1",
            "update_available": None,
            "packages": [],
        }
        with (
            patch(
                "api.runtime_discovery.ManagedInferenceStorage.from_environment",
                return_value=storage,
            ),
            patch(
                "api.runtime_discovery.SystemProfiler.profile_system",
                return_value=SimpleNamespace(os_name="macos", architecture="arm64"),
            ),
            patch(
                "api.runtime_discovery.PlatformCapabilityDetector.detect",
                return_value=target,
            ),
            patch(
                "api.runtime_discovery.ManagedRuntimeRegistry.list",
                return_value=[record, record],
            ),
            patch(
                "api.runtime_discovery.OpenVinoPyPiUpdateChecker.check",
                new=AsyncMock(return_value=result),
            ) as check,
        ):
            response = self.client.get(
                "/api/v1/native-inference/runtime-discovery/openvino/pypi/updates"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["installed_version_resolution"],
            {project: "ambiguous_runtime_records" for project in (
                "openvino", "openvino-genai", "openvino-tokenizers"
            )},
        )
        check.assert_awaited_once_with(installed_versions={
            "openvino": None,
            "openvino-genai": None,
            "openvino-tokenizers": None,
        })


if __name__ == "__main__":
    unittest.main()
