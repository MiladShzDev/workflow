"""Read-only detection and health probing of system-managed (Homebrew) engines.

This module never installs, starts, activates or registers anything. It answers
one question after (or without) an installation: is the exact allowlisted
engine present at a trusted location and does it answer ``--version``?

Only binaries that resolve into the Homebrew Cellar for the exact formula are
considered. A same-named executable elsewhere on ``PATH`` is ignored.
"""
from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from agent.inference.ollama_discovery import validate_ollama_base_url

_PROBE_TIMEOUT_SECONDS = 10.0
_SERVICE_TIMEOUT_SECONDS = 2.0
_MAX_PROBE_OUTPUT = 64 * 1024
_VERSION_PATTERN = re.compile(
    r"version(?:\s+is|:)?\s+v?([0-9][0-9A-Za-z.+_-]{0,63})", re.IGNORECASE
)
_DEFAULT_PREFIXES = (Path("/opt/homebrew"), Path("/usr/local"))


@dataclass(frozen=True)
class SystemEngineSpec:
    runtime_id: str
    name: str
    formula: str
    binary: str
    has_service: bool
    # True only when the backend owns an execution path for this engine.
    inference_adapter_available: bool


SYSTEM_ENGINES: dict[str, SystemEngineSpec] = {
    "homebrew:llama.cpp": SystemEngineSpec(
        runtime_id="homebrew:llama.cpp",
        name="llama.cpp",
        formula="llama.cpp",
        binary="llama-cli",
        has_service=False,
        inference_adapter_available=False,
    ),
    "homebrew:ollama": SystemEngineSpec(
        runtime_id="homebrew:ollama",
        name="Ollama",
        formula="ollama",
        binary="ollama",
        has_service=True,
        inference_adapter_available=True,
    ),
}


def _resolve_cellar_binary(spec: SystemEngineSpec, prefixes: tuple[Path, ...]) -> tuple[Path, str] | None:
    """Return (real binary, cellar version) only for the exact Homebrew formula."""
    for prefix in prefixes:
        link = prefix / "bin" / spec.binary
        try:
            real = link.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        # <prefix>/Cellar/<formula>/<version>/bin/<binary>
        try:
            relative = real.relative_to((prefix / "Cellar").resolve())
        except (OSError, RuntimeError, ValueError):
            continue
        parts = relative.parts
        if len(parts) != 4 or parts[0] != spec.formula or parts[2] != "bin":
            continue
        if not real.is_file() or not os.access(real, os.X_OK):
            continue
        return real, parts[1]
    return None


async def _probe_version(executable: Path) -> tuple[str, str | None]:
    """Run ``<binary> --version`` through argv (no shell) with hard bounds."""
    try:
        process = await asyncio.create_subprocess_exec(
            str(executable),
            "--version",
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env={
                "PATH": "/usr/bin:/bin",
                "HOME": os.environ.get("HOME", ""),
                "NO_COLOR": "1",
            },
        )
    except (OSError, ValueError):
        return "failed", None
    try:
        output, _ = await asyncio.wait_for(
            process.communicate(), timeout=_PROBE_TIMEOUT_SECONDS
        )
    except (asyncio.TimeoutError, TimeoutError):
        process.kill()
        await process.wait()
        return "timeout", None
    if process.returncode != 0:
        return "failed", None
    text = output[:_MAX_PROBE_OUTPUT].decode("utf-8", errors="replace")
    match = _VERSION_PATTERN.search(text)
    return "passed", match.group(1) if match else None


async def _service_reachable(base_url: str | None) -> bool:
    try:
        url = validate_ollama_base_url(
            base_url
            if base_url is not None
            else os.environ.get("MYAGENT_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        )
        async with httpx.AsyncClient(
            timeout=_SERVICE_TIMEOUT_SECONDS, trust_env=False
        ) as client:
            response = await client.get(f"{url}/api/version")
            return response.status_code == 200
    except (httpx.HTTPError, ValueError, OSError):
        # ModelSourceValidationError subclasses ValueError (non-loopback URL).
        return False


async def detect_system_engine(
    runtime_id: str,
    *,
    prefixes: tuple[Path, ...] = _DEFAULT_PREFIXES,
    ollama_base_url: str | None = None,
) -> dict[str, Any]:
    spec = SYSTEM_ENGINES.get(runtime_id)
    if spec is None:
        raise ValueError("system_engine_not_supported")

    result: dict[str, Any] = {
        "runtime_id": spec.runtime_id,
        "name": spec.name,
        "source": "homebrew",
        "installation_scope": "system_managed",
        "installed": False,
        "binary_verified": False,
        "probe_status": "not_installed",
        "version": None,
        "service_reachable": None,
        "inference_adapter_available": spec.inference_adapter_available,
        "ready": False,
        "ready_reason": "not_installed",
    }
    located = _resolve_cellar_binary(spec, prefixes)
    if located is not None:
        executable, cellar_version = located
        status, probed_version = await _probe_version(executable)
        result.update(
            installed=True,
            binary_verified=True,
            probe_status=status,
            version=probed_version or cellar_version,
        )
        if status != "passed":
            result["ready_reason"] = f"probe_{status}"
        elif spec.has_service:
            reachable = await _service_reachable(ollama_base_url)
            result["service_reachable"] = reachable
            result["ready"] = reachable
            result["ready_reason"] = "ready" if reachable else "service_not_running"
        elif not spec.inference_adapter_available:
            # Healthy binary, but the backend has no inference path that may
            # execute a system-managed engine yet.
            result["ready_reason"] = "inference_adapter_not_available"
        else:
            result["ready"] = True
            result["ready_reason"] = "ready"
    elif spec.has_service:
        result["service_reachable"] = await _service_reachable(ollama_base_url)
    return result


async def detect_system_engines(
    *,
    prefixes: tuple[Path, ...] = _DEFAULT_PREFIXES,
    ollama_base_url: str | None = None,
) -> list[dict[str, Any]]:
    return list(
        await asyncio.gather(
            *(
                detect_system_engine(
                    runtime_id, prefixes=prefixes, ollama_base_url=ollama_base_url
                )
                for runtime_id in SYSTEM_ENGINES
            )
        )
    )
