"""Explicit installation adapter for exact official Homebrew-core runtimes.

Homebrew owns dependency resolution, package integrity checks and formula installation.
MYAGENT invokes only a fixed allowlisted formula through argv (never a shell), after
revalidating the formula identity against the official Homebrew Formula API.
"""
from __future__ import annotations

import asyncio
import json
import platform
import re
import shutil
from pathlib import Path
from typing import Any

import httpx

_FORMULAE: dict[str, str] = {
    "homebrew:llama.cpp": "llama.cpp",
    "homebrew:ollama": "ollama",
    "homebrew:whisper-cpp": "whisper-cpp",
    "homebrew:openvino": "openvino",
}
_FORMULA_PATTERN = re.compile(r"^[a-z0-9][a-z0-9+_.-]{0,63}$")
_BREW_LINK_DIRECTORIES = {Path("/opt/homebrew/bin"), Path("/usr/local/bin")}
_BREW_REAL_PATHS = {
    Path("/opt/homebrew/bin/brew"),
    Path("/opt/homebrew/Homebrew/bin/brew"),
    Path("/usr/local/Homebrew/bin/brew"),
}
_MAX_OUTPUT = 1024 * 1024


class OfficialRuntimeSourceInstallError(RuntimeError):
    """Stable, safe error codes for official-source installation."""


class OfficialRuntimeSourceInstaller:
    """Install an exact allowlisted Homebrew formula on macOS."""

    def __init__(
        self,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 900.0,
    ) -> None:
        if not 1 <= timeout_seconds <= 1800:
            raise ValueError("runtime_source_install_timeout_invalid")
        self._client = client
        self._timeout = timeout_seconds

    @staticmethod
    def _resolve_formula(runtime_id: str) -> str:
        if not isinstance(runtime_id, str) or runtime_id not in _FORMULAE:
            raise OfficialRuntimeSourceInstallError("runtime_source_not_allowlisted")
        return _FORMULAE[runtime_id]

    async def _verify_formula(self, formula: str) -> dict[str, Any]:
        owns_client = self._client is None
        client = self._client or httpx.AsyncClient(
            timeout=httpx.Timeout(10.0),
            follow_redirects=False,
            headers={"Accept": "application/json", "User-Agent": "MYAGENT-Runtime-Installer"},
        )
        try:
            response = await client.get(
                f"https://formulae.brew.sh/api/formula/{formula}.json"
            )
            if response.status_code != 200 or len(response.content) > _MAX_OUTPUT:
                raise OfficialRuntimeSourceInstallError("runtime_source_metadata_unavailable")
            try:
                payload = response.json()
            except (ValueError, json.JSONDecodeError) as exc:
                raise OfficialRuntimeSourceInstallError("runtime_source_metadata_invalid") from exc
            if (
                not isinstance(payload, dict)
                or payload.get("name") != formula
                or payload.get("tap") != "homebrew/core"
                or payload.get("deprecated") is True
                or payload.get("disabled") is True
            ):
                raise OfficialRuntimeSourceInstallError("runtime_source_identity_unverified")
            versions = payload.get("versions")
            version = versions.get("stable") if isinstance(versions, dict) else None
            if not isinstance(version, str) or not version or len(version) > 128:
                raise OfficialRuntimeSourceInstallError("runtime_source_version_unavailable")
            return {"formula": formula, "version": version}
        except httpx.HTTPError as exc:
            raise OfficialRuntimeSourceInstallError("runtime_source_metadata_unavailable") from exc
        finally:
            if owns_client:
                await client.aclose()

    @staticmethod
    async def _run_brew(brew: str, *arguments: str, timeout: float) -> str:
        try:
            process = await asyncio.create_subprocess_exec(
                brew,
                *arguments,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except OSError as exc:
            raise OfficialRuntimeSourceInstallError("homebrew_process_unavailable") from exc
        try:
            output, _ = await asyncio.wait_for(process.communicate(), timeout=timeout)
        except TimeoutError as exc:
            process.kill()
            await process.wait()
            raise OfficialRuntimeSourceInstallError("runtime_source_install_timeout") from exc
        if len(output) > _MAX_OUTPUT:
            raise OfficialRuntimeSourceInstallError("runtime_source_install_output_too_large")
        text = output.decode("utf-8", errors="replace")
        if process.returncode != 0:
            raise OfficialRuntimeSourceInstallError("runtime_source_install_failed")
        return text

    async def install(
        self,
        runtime_id: str,
        *,
        consent_granted: bool = True,
    ) -> dict[str, Any]:
        if consent_granted is not True:
            raise OfficialRuntimeSourceInstallError("runtime_source_install_consent_required")
        formula = self._resolve_formula(runtime_id)
        if platform.system() != "Darwin":
            raise OfficialRuntimeSourceInstallError("runtime_source_platform_unsupported")
        discovered_brew = shutil.which("brew")
        if not discovered_brew:
            raise OfficialRuntimeSourceInstallError("homebrew_not_installed")
        brew_path = Path(discovered_brew)
        if not brew_path.is_absolute() or brew_path.parent not in _BREW_LINK_DIRECTORIES:
            raise OfficialRuntimeSourceInstallError("homebrew_executable_path_rejected")
        # On Intel Macs /usr/local/bin/brew is a symlink into the Homebrew
        # repository, so a symlink is acceptable only when it resolves to one
        # of the exact known Homebrew entry points.
        try:
            real_brew = brew_path.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise OfficialRuntimeSourceInstallError("homebrew_executable_path_rejected") from exc
        if real_brew not in _BREW_REAL_PATHS or not real_brew.is_file():
            raise OfficialRuntimeSourceInstallError("homebrew_executable_path_rejected")
        brew = str(brew_path)
        reviewed = await self._verify_formula(formula)

        # The exact formula is app-allowlisted and revalidated as Homebrew core.
        # Homebrew performs its own bottle checksum/signature and dependency handling.
        await self._run_brew(
            brew, "install", "--formula", formula, timeout=self._timeout
        )
        info_text = await self._run_brew(
            brew, "info", "--json=v2", "--formula", formula, timeout=30.0
        )
        try:
            info = json.loads(info_text)
            formulae = info.get("formulae") if isinstance(info, dict) else None
            installed = formulae[0].get("installed") if isinstance(formulae, list) and formulae else None
            installed_version = installed[0].get("version") if isinstance(installed, list) and installed else None
        except (ValueError, TypeError, IndexError, AttributeError):
            installed_version = None
        if not isinstance(installed_version, str) or not installed_version:
            raise OfficialRuntimeSourceInstallError("runtime_source_install_verification_failed")
        return {
            "status": "installed",
            "runtime_id": runtime_id,
            "source": "homebrew/core",
            "formula": formula,
            "version": installed_version,
            "source_version": reviewed["version"],
            "package_manager": "homebrew",
            "installation_scope": "system_managed",
            "managed_runtime_registered": False,
            "active": False,
            "ready": False,
            "next_step": "runtime_adapter_and_model_readiness_review",
        }
