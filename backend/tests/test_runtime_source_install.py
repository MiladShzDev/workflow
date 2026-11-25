from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

from agent.inference.runtime_source_install import (
    OfficialRuntimeSourceInstaller,
    OfficialRuntimeSourceInstallError,
)


class OfficialRuntimeSourceInstallerTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejects_any_runtime_id_outside_app_allowlist(self):
        installer = OfficialRuntimeSourceInstaller()
        with self.assertRaises(OfficialRuntimeSourceInstallError):
            await installer.install("github:community/unknown")

    async def test_rejects_non_macos_before_invoking_homebrew(self):
        installer = OfficialRuntimeSourceInstaller()
        with (
            patch("agent.inference.runtime_source_install.platform.system", return_value="Linux"),
            self.assertRaisesRegex(OfficialRuntimeSourceInstallError, "platform_unsupported"),
        ):
            await installer.install("homebrew:llama.cpp")

    async def test_installs_only_fixed_formula_after_official_metadata_check(self):
        def handler(request: httpx.Request):
            self.assertEqual(request.url.host, "formulae.brew.sh")
            self.assertEqual(request.url.path, "/api/formula/llama.cpp.json")
            return httpx.Response(200, json={
                "name": "llama.cpp",
                "tap": "homebrew/core",
                "versions": {"stable": "1.2.3"},
                "deprecated": False,
                "disabled": False,
            })

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        self.addAsyncCleanup(client.aclose)
        installer = OfficialRuntimeSourceInstaller(client=client)
        with (
            patch("agent.inference.runtime_source_install.platform.system", return_value="Darwin"),
            patch("agent.inference.runtime_source_install.shutil.which", return_value="/opt/homebrew/bin/brew"),
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "resolve", return_value=Path("/opt/homebrew/bin/brew")),
            patch.object(installer, "_run_brew", new=AsyncMock(side_effect=[
                "",
                json.dumps({"formulae": [{"installed": [{"version": "1.2.3"}]}]}),
            ])),
        ):
            result = await installer.install("homebrew:llama.cpp")
        self.assertEqual(result["status"], "installed")
        self.assertEqual(result["version"], "1.2.3")
        self.assertFalse(result["managed_runtime_registered"])
        self.assertFalse(result["ready"])

    async def test_rejects_formula_metadata_from_non_core_tap(self):
        client = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={
                "name": "ollama", "tap": "attacker/tap",
                "versions": {"stable": "1.0"}, "deprecated": False, "disabled": False,
            })
        ))
        self.addAsyncCleanup(client.aclose)
        installer = OfficialRuntimeSourceInstaller(client=client)
        with (
            patch("agent.inference.runtime_source_install.platform.system", return_value="Darwin"),
            patch("agent.inference.runtime_source_install.shutil.which", return_value="/opt/homebrew/bin/brew"),
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "resolve", return_value=Path("/opt/homebrew/bin/brew")),
            self.assertRaisesRegex(OfficialRuntimeSourceInstallError, "identity_unverified"),
        ):
            await installer.install("homebrew:ollama")

    async def _install_with_brew_link(self, link: str, resolved: str):
        client = httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={
                "name": "ollama", "tap": "homebrew/core",
                "versions": {"stable": "1.0"}, "deprecated": False, "disabled": False,
            })
        ))
        self.addAsyncCleanup(client.aclose)
        installer = OfficialRuntimeSourceInstaller(client=client)
        with (
            patch("agent.inference.runtime_source_install.platform.system", return_value="Darwin"),
            patch("agent.inference.runtime_source_install.shutil.which", return_value=link),
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "resolve", return_value=Path(resolved)),
            patch.object(installer, "_run_brew", new=AsyncMock(side_effect=[
                "", json.dumps({"formulae": [{"installed": [{"version": "1.0"}]}]}),
            ])),
        ):
            return await installer.install("homebrew:ollama")

    async def test_accepts_intel_homebrew_symlink_into_known_repository(self):
        result = await self._install_with_brew_link(
            "/usr/local/bin/brew", "/usr/local/Homebrew/bin/brew"
        )
        self.assertEqual(result["status"], "installed")

    async def test_rejects_brew_symlink_resolving_outside_homebrew(self):
        with self.assertRaisesRegex(OfficialRuntimeSourceInstallError, "path_rejected"):
            await self._install_with_brew_link("/opt/homebrew/bin/brew", "/tmp/evil/brew")

    async def test_rejects_brew_outside_known_directories(self):
        with self.assertRaisesRegex(OfficialRuntimeSourceInstallError, "path_rejected"):
            await self._install_with_brew_link("/tmp/brew", "/opt/homebrew/bin/brew")

    async def test_requires_explicit_consent(self):
        installer = OfficialRuntimeSourceInstaller()
        with self.assertRaisesRegex(OfficialRuntimeSourceInstallError, "consent_required"):
            await installer.install("homebrew:ollama", consent_granted=False)


if __name__ == "__main__":
    unittest.main()
