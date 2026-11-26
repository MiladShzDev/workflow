"""MYAGENT-owned local process lifecycle and inference driver for Ollama.

The adapter starts only the exact executable supplied by the trusted active
Runtime controller. It binds a private loopback port, never invokes a shell,
never pulls models, and reaps the owned process tree on shutdown.
"""
from __future__ import annotations

import asyncio
import os
import signal
import socket
import subprocess
from pathlib import Path
from typing import Any

import httpx

from agent.inference.model_sources import (
    ModelSourceValidationError,
    validate_ollama_model_name,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class OllamaManagedRuntimeError(RuntimeError):
    """Stable failure raised by the app-owned Ollama process/driver."""

    code = "OLLAMA_MANAGED_RUNTIME_UNAVAILABLE"


class OllamaManagedRuntimeProcess:
    """Own one Ollama serve process for the Backend lifetime."""

    def __init__(
        self,
        *,
        startup_timeout_seconds: float = 20.0,
        shutdown_timeout_seconds: float = 5.0,
    ) -> None:
        if not 1 <= startup_timeout_seconds <= 60:
            raise ValueError("invalid_ollama_startup_timeout")
        if not 1 <= shutdown_timeout_seconds <= 20:
            raise ValueError("invalid_ollama_shutdown_timeout")
        self.startup_timeout_seconds = startup_timeout_seconds
        self.shutdown_timeout_seconds = shutdown_timeout_seconds
        self._process: asyncio.subprocess.Process | None = None
        self._executable: Path | None = None
        self._base_url: str | None = None
        self._version: str | None = None
        self._lock = asyncio.Lock()

    @staticmethod
    def _resolve_executable(value: Path) -> Path:
        if not isinstance(value, Path) or not value.is_absolute() or value.is_symlink():
            raise OllamaManagedRuntimeError("ollama_executable_identity_invalid")
        try:
            resolved = value.resolve(strict=True)
            if (
                not resolved.is_file()
                or (
                    os.name == "nt"
                    and resolved.suffix.lower() != ".exe"
                )
                or (
                    os.name != "nt"
                    and not os.access(resolved, os.X_OK)
                )
            ):
                raise OllamaManagedRuntimeError("ollama_executable_identity_invalid")
        except (OSError, RuntimeError, ValueError) as exc:
            raise OllamaManagedRuntimeError(
                "ollama_executable_identity_invalid"
            ) from exc
        return resolved

    @staticmethod
    def _environment() -> dict[str, str]:
        # Preserve only OS/runtime essentials. In particular, do not pass API
        # credentials, proxy settings or arbitrary application secrets.
        allowed = {
            "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR",
            "TEMP", "TMP", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA",
            "OLLAMA_MODELS", "CUDA_VISIBLE_DEVICES", "HIP_VISIBLE_DEVICES",
        }
        env = {
            key: value for key, value in os.environ.items()
            if key.upper() in allowed and isinstance(value, str)
        }
        return env

    @staticmethod
    def _reserve_loopback_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    @property
    def base_url(self) -> str:
        if self._base_url is None:
            raise OllamaManagedRuntimeError("ollama_service_not_started")
        return self._base_url

    @property
    def process_id(self) -> int | None:
        return self._process.pid if self._process is not None else None

    async def ensure_started(
        self, executable: Path, *, expected_version: str | None = None
    ) -> str:
        resolved = self._resolve_executable(executable)
        if expected_version is not None and (
            not isinstance(expected_version, str)
            or not expected_version.strip()
            or len(expected_version) > 64
        ):
            raise OllamaManagedRuntimeError("ollama_expected_version_invalid")
        normalized_expected = (
            expected_version.removeprefix("v") if expected_version is not None else None
        )
        async with self._lock:
            if (
                self._process is not None
                and self._process.returncode is None
                and self._executable == resolved
                and self._base_url is not None
            ):
                if (
                    normalized_expected is not None
                    and self._version != normalized_expected
                ):
                    await self._stop_locked()
                    raise OllamaManagedRuntimeError("ollama_runtime_version_mismatch")
                return self._base_url
            if self._process is not None:
                await self._stop_locked()

            port = self._reserve_loopback_port()
            base_url = f"http://127.0.0.1:{port}"
            env = self._environment()
            env["OLLAMA_HOST"] = f"127.0.0.1:{port}"
            env["OLLAMA_MAX_QUEUE"] = "2"
            env["OLLAMA_NUM_PARALLEL"] = "2"
            creation_options: dict[str, Any] = {}
            if os.name == "nt":
                creation_options["creationflags"] = (
                    subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
                )
            else:
                creation_options["start_new_session"] = True
            try:
                process = await asyncio.create_subprocess_exec(
                    str(resolved),
                    "serve",
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=str(resolved.parent),
                    env=env,
                    **creation_options,
                )
            except (OSError, ValueError) as exc:
                raise OllamaManagedRuntimeError("ollama_process_start_failed") from exc

            self._process = process
            self._executable = resolved
            self._base_url = base_url
            try:
                self._version = await self._wait_until_ready(
                    process, base_url, expected_version=normalized_expected
                )
            except BaseException:
                await self._stop_locked()
                raise
            return base_url

    async def _wait_until_ready(
        self,
        process: asyncio.subprocess.Process,
        base_url: str,
        *,
        expected_version: str | None = None,
    ) -> str:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.startup_timeout_seconds
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(1.0), trust_env=False
        ) as client:
            while loop.time() < deadline:
                if process.returncode is not None:
                    raise OllamaManagedRuntimeError(
                        "ollama_process_exited_before_ready"
                    )
                try:
                    response = await client.get(f"{base_url}/api/version")
                    if response.status_code == 200:
                        payload = response.json()
                        if (
                            isinstance(payload, dict)
                            and isinstance(payload.get("version"), str)
                        ):
                            version = payload["version"].strip()
                            if (
                                expected_version is not None
                                and version != expected_version
                            ):
                                raise OllamaManagedRuntimeError(
                                    "ollama_runtime_version_mismatch"
                                )
                            if not version.strip() or len(version) > 64:
                                raise OllamaManagedRuntimeError(
                                    "ollama_runtime_version_invalid"
                                )
                            return version
                except (httpx.HTTPError, ValueError):
                    pass
                await asyncio.sleep(0.1)
        raise OllamaManagedRuntimeError("ollama_health_check_timeout")

    async def close(self) -> None:
        async with self._lock:
            await self._stop_locked()

    async def _stop_locked(self) -> None:
        process = self._process
        self._process = None
        self._executable = None
        self._base_url = None
        self._version = None
        if process is None:
            return

        try:
            if os.name == "nt":
                system_root = os.environ.get("SYSTEMROOT", r"C:\Windows")
                taskkill = Path(system_root) / "System32" / "taskkill.exe"
                killer = await asyncio.create_subprocess_exec(
                    str(taskkill), "/PID", str(process.pid), "/T", "/F",
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                try:
                    killer_status = await asyncio.wait_for(
                        killer.wait(), timeout=self.shutdown_timeout_seconds
                    )
                    if killer_status != 0:
                        raise OSError("ollama_process_tree_cleanup_failed")
                except TimeoutError:
                    killer.kill()
                    await killer.wait()
                    raise
            else:
                os.killpg(process.pid, signal.SIGTERM)
        except (OSError, TimeoutError):
            try:
                process.terminate()
            except ProcessLookupError:
                pass

        try:
            await asyncio.wait_for(
                process.wait(), timeout=self.shutdown_timeout_seconds
            )
        except TimeoutError:
            try:
                if os.name != "nt":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except (OSError, ProcessLookupError):
                pass
            try:
                await asyncio.wait_for(
                    process.wait(), timeout=self.shutdown_timeout_seconds
                )
            except TimeoutError as exc:
                raise OllamaManagedRuntimeError("ollama_process_reap_timeout") from exc

        if os.name != "nt":
            try:
                os.killpg(process.pid, 0)
            except ProcessLookupError:
                pass
            except PermissionError:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


class OllamaManagedRuntimeInferenceAdapter:
    """Source-specific Ollama text-generation driver for trusted installed payloads."""

    runtime_id = "ollama"
    source_repository = "ollama/ollama"
    runtime_capabilities = ("ollama-text-generation",)
    supported_formats = ("ollama",)
    supported_tasks = ("text_generation",)
    declared_formats = ("ollama",)
    declared_tasks = ("text_generation",)
    execution_ready = True
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "generic", "cpu"),
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "metal"),
        RuntimeInferenceHostTarget("darwin", "x86_64", "generic", "cpu"),
        RuntimeInferenceHostTarget("windows", "x86_64", "generic", "cpu"),
    )

    def __init__(self, process: OllamaManagedRuntimeProcess | None = None) -> None:
        self.process = process or OllamaManagedRuntimeProcess()
        self._generation_semaphore = asyncio.Semaphore(2)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "ollama" and task == "text_generation"

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise OllamaManagedRuntimeError("ollama_model_identifier_required")

    async def generate_model(
        self,
        *,
        executable: Path,
        model_id: str,
        prompt: str,
        options: dict[str, Any] | None = None,
        expected_version: str | None = None,
    ) -> dict[str, Any]:
        try:
            model_id = validate_ollama_model_name(model_id)
        except ModelSourceValidationError as exc:
            raise OllamaManagedRuntimeError("ollama_model_identifier_invalid") from exc
        if model_id.endswith(":cloud"):
            raise OllamaManagedRuntimeError("ollama_cloud_model_not_supported")
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or len(prompt) > 100_000
            or "\x00" in prompt
        ):
            raise OllamaManagedRuntimeError("ollama_prompt_invalid")
        if options is None:
            options = {}
        if (
            not isinstance(options, dict)
            or set(options) - {"max_tokens", "context_size"}
        ):
            raise OllamaManagedRuntimeError("ollama_generation_options_invalid")
        generation_options: dict[str, int] = {}
        max_tokens = options.get("max_tokens", 512)
        context_size = options.get("context_size", 4096)
        if type(max_tokens) is not int or not 1 <= max_tokens <= 8192:
            raise OllamaManagedRuntimeError("ollama_max_tokens_invalid")
        if type(context_size) is not int or not 128 <= context_size <= 131072:
            raise OllamaManagedRuntimeError("ollama_context_size_invalid")
        generation_options["num_predict"] = max_tokens
        generation_options["num_ctx"] = context_size

        base_url = await self.process.ensure_started(
            executable, expected_version=expected_version
        )
        from agent.inference.ollama_discovery import (
            OllamaDiscoveryError,
            OllamaDiscoveryService,
        )
        from agent.inference.ollama_inference import (
            OllamaInferenceError,
            OllamaInferenceService,
        )
        try:
            await asyncio.wait_for(
                self._generation_semaphore.acquire(), timeout=0.1
            )
        except TimeoutError as exc:
            raise OllamaManagedRuntimeError(
                "ollama_generation_capacity_exceeded"
            ) from exc
        try:
            try:
                installed_models = await OllamaDiscoveryService(
                    base_url=base_url,
                ).list_models()
                if not any(
                    item.get("model_id") == model_id for item in installed_models
                ):
                    raise OllamaManagedRuntimeError("ollama_model_not_installed")
                return await OllamaInferenceService(
                    base_url=base_url,
                    timeout_seconds=600.0,
                ).generate(
                    model=model_id,
                    prompt=prompt,
                    options=generation_options,
                )
            except OllamaManagedRuntimeError:
                raise
            except OllamaDiscoveryError as exc:
                raise OllamaManagedRuntimeError(
                    "ollama_local_model_inventory_failed"
                ) from exc
            except OllamaInferenceError as exc:
                raise OllamaManagedRuntimeError(str(exc)) from exc
        finally:
            self._generation_semaphore.release()

    async def health_check(
        self, *, executable: Path | None = None
    ) -> RuntimeInferenceHealth:
        """Probe the already-owned local service without starting a new process."""
        del executable
        process = self.process._process
        base_url = self.process._base_url
        version = self.process._version
        if (
            process is None
            or process.returncode is not None
            or base_url is None
            or version is None
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_PROCESS_NOT_STARTED"
            )
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(1.0), trust_env=False
            ) as client:
                response = await client.get(f"{base_url}/api/version")
                payload = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_HEALTH_PROBE_FAILED"
            )
        healthy = isinstance(payload, dict) and payload.get("version") == version
        return RuntimeInferenceHealth(
            self.runtime_id, healthy, healthy,
            "RUNTIME_HEALTHY" if healthy else "RUNTIME_VERSION_MISMATCH",
        )

    async def close(self) -> None:
        await self.process.close()
