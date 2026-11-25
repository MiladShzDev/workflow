from __future__ import annotations

import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.inference import system_engines
from agent.inference.runtime import RuntimeRegistry
from agent.inference.system_engines import detect_system_engine, detect_system_engines
from api.local_client_auth import require_local_desktop_client
from api.native_inference_dependencies import get_native_runtime_registry
from api.runtime_discovery import router


def _make_cellar_binary(prefix: Path, formula: str, binary: str, script_body: str,
                        version: str = "1.2.3", link: bool = True) -> Path:
    real_dir = prefix / "Cellar" / formula / version / "bin"
    real_dir.mkdir(parents=True)
    real = real_dir / binary
    real.write_text(f"#!/bin/sh\n{script_body}\n", encoding="utf-8")
    real.chmod(real.stat().st_mode | stat.S_IXUSR)
    (prefix / "bin").mkdir(exist_ok=True)
    if link:
        (prefix / "bin" / binary).symlink_to(real)
    return real


class SystemEngineDetectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.prefix = Path(self._tmp.name).resolve()

    async def test_reports_not_installed_when_nothing_is_present(self):
        result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertFalse(result["installed"])
        self.assertEqual(result["probe_status"], "not_installed")
        self.assertFalse(result["ready"])

    async def test_probes_llama_cpp_but_is_not_ready_without_an_adapter(self):
        _make_cellar_binary(self.prefix, "llama.cpp", "llama-cli", 'echo "version: 6123 (abc1234)"')
        result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertTrue(result["installed"])
        self.assertTrue(result["binary_verified"])
        self.assertEqual(result["probe_status"], "passed")
        self.assertEqual(result["version"], "6123")
        self.assertFalse(result["inference_adapter_available"])
        self.assertFalse(result["ready"])
        self.assertEqual(result["ready_reason"], "inference_adapter_not_available")

    async def test_ignores_same_named_binary_outside_the_formula_cellar(self):
        (self.prefix / "bin").mkdir()
        rogue = self.prefix / "bin" / "llama-cli"
        rogue.write_text("#!/bin/sh\necho version: 1\n", encoding="utf-8")
        rogue.chmod(0o755)
        result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertFalse(result["installed"])

    async def test_ignores_binary_from_a_different_formula(self):
        _make_cellar_binary(self.prefix, "something-else", "llama-cli", 'echo "version: 9"')
        result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertFalse(result["installed"])

    async def test_failed_probe_is_reported_and_never_ready(self):
        _make_cellar_binary(self.prefix, "llama.cpp", "llama-cli", "exit 3")
        result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertTrue(result["installed"])
        self.assertEqual(result["probe_status"], "failed")
        self.assertEqual(result["ready_reason"], "probe_failed")
        self.assertFalse(result["ready"])

    async def test_probe_timeout_is_bounded(self):
        _make_cellar_binary(self.prefix, "llama.cpp", "llama-cli", "exec sleep 5")
        with patch.object(system_engines, "_PROBE_TIMEOUT_SECONDS", 0.3):
            result = await detect_system_engine("homebrew:llama.cpp", prefixes=(self.prefix,))
        self.assertEqual(result["probe_status"], "timeout")
        self.assertFalse(result["ready"])

    async def test_ollama_requires_a_running_service(self):
        _make_cellar_binary(self.prefix, "ollama", "ollama", 'echo "ollama version is 0.5.1"')
        with patch.object(system_engines, "_service_reachable", new=AsyncMock(return_value=False)):
            stopped = await detect_system_engine("homebrew:ollama", prefixes=(self.prefix,))
        self.assertEqual(stopped["version"], "0.5.1")
        self.assertFalse(stopped["ready"])
        self.assertEqual(stopped["ready_reason"], "service_not_running")
        with patch.object(system_engines, "_service_reachable", new=AsyncMock(return_value=True)):
            running = await detect_system_engine("homebrew:ollama", prefixes=(self.prefix,))
        self.assertTrue(running["ready"])
        self.assertEqual(running["ready_reason"], "ready")

    async def test_unknown_runtime_is_rejected(self):
        with self.assertRaises(ValueError):
            await detect_system_engine("homebrew:not-allowlisted", prefixes=(self.prefix,))

    async def test_detects_every_supported_engine(self):
        with patch.object(system_engines, "_service_reachable", new=AsyncMock(return_value=False)):
            results = await detect_system_engines(prefixes=(self.prefix,))
        self.assertEqual(
            {item["runtime_id"] for item in results},
            {"homebrew:llama.cpp", "homebrew:ollama"},
        )


class EngineApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.app.dependency_overrides[get_native_runtime_registry] = lambda: RuntimeRegistry()
        self.client = TestClient(self.app)

    def test_engines_endpoint_reports_bundled_and_system_engines(self):
        system = [{"runtime_id": "homebrew:llama.cpp", "installed": False}]
        with patch(
            "agent.inference.system_engines.detect_system_engines",
            new=AsyncMock(return_value=system),
        ):
            response = self.client.get("/api/v1/native-inference/runtime-discovery/engines")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["engines"][0]["runtime_id"], "bundled:llama.cpp-cli")
        self.assertFalse(body["engines"][0]["installed"])
        self.assertEqual(body["engines"][1]["runtime_id"], "homebrew:llama.cpp")
        self.assertIn("homebrew:llama.cpp", body["format_engines"]["gguf"])
        self.assertEqual(body["format_engines"]["ollama"], ["homebrew:ollama"])

    def test_engines_endpoint_fails_closed_when_detection_breaks(self):
        with patch(
            "agent.inference.system_engines.detect_system_engines",
            new=AsyncMock(side_effect=RuntimeError("boom")),
        ):
            response = self.client.get("/api/v1/native-inference/runtime-discovery/engines")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "ENGINE_DETECTION_UNAVAILABLE")

    def test_install_response_carries_post_install_detection(self):
        installed = {
            "status": "installed", "runtime_id": "homebrew:llama.cpp",
            "managed_runtime_registered": False, "active": False, "ready": False,
        }
        detection = {"runtime_id": "homebrew:llama.cpp", "installed": True, "probe_status": "passed"}
        with (
            patch(
                "agent.inference.runtime_source_install.OfficialRuntimeSourceInstaller.install",
                new=AsyncMock(return_value=installed),
            ),
            patch(
                "agent.inference.system_engines.detect_system_engine",
                new=AsyncMock(return_value=detection),
            ),
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-discovery/install",
                json={"runtime_id": "homebrew:llama.cpp", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["detection"], detection)
        # Installation must still never claim registration, activation or readiness.
        self.assertFalse(body["managed_runtime_registered"])
        self.assertFalse(body["active"])
        self.assertFalse(body["ready"])

    def test_install_survives_a_detection_failure(self):
        installed = {
            "status": "installed", "runtime_id": "homebrew:ollama",
            "managed_runtime_registered": False, "active": False, "ready": False,
        }
        with (
            patch(
                "agent.inference.runtime_source_install.OfficialRuntimeSourceInstaller.install",
                new=AsyncMock(return_value=installed),
            ),
            patch(
                "agent.inference.system_engines.detect_system_engine",
                new=AsyncMock(side_effect=RuntimeError("boom")),
            ),
        ):
            response = self.client.post(
                "/api/v1/native-inference/runtime-discovery/install",
                json={"runtime_id": "homebrew:ollama", "consent_granted": True},
            )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["detection"])


if __name__ == "__main__":
    unittest.main()
