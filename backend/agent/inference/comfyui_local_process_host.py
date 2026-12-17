"""Direct local ComfyUI process host for the Trusted Local execution mode.

This host intentionally runs ComfyUI as the current user without an OS sandbox.
It is intended for developer/local deployments where the user explicitly
chooses local execution. It does not claim network or filesystem isolation.
"""
from __future__ import annotations

import asyncio
import os
import socket
import uuid
from dataclasses import dataclass

import httpx

from agent.inference.comfyui_process_config import materialize_extra_model_paths_config
from agent.inference.comfyui_process_launch_plan import (
    build_comfyui_process_launch_plan,
)
from agent.inference.video_process_group import terminate_process_group
from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessAttestation,
    ComfyUIProcessError,
    ComfyUIProcessHostCapabilities,
    ComfyUIProcessLaunchSpec,
)


@dataclass(slots=True)
class _LocalProcess:
    process: asyncio.subprocess.Process
    attestation: ComfyUIProcessAttestation


class ComfyUILocalProcessHost:
    """Own a single ordinary user process and wait for its local HTTP API."""

    def __init__(
        self,
        *,
        port: int | None = None,
        startup_timeout_seconds: float = 180.0,
        readiness_interval_seconds: float = 0.5,
    ) -> None:
        if (
            port is not None
            and (
                isinstance(port, bool)
                or not isinstance(port, int)
                or not 1024 <= port <= 65535
            )
        ):
            raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_CONFIGURATION_INVALID")
        if not 1 <= startup_timeout_seconds <= 600:
            raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_CONFIGURATION_INVALID")
        if not 0.05 <= readiness_interval_seconds <= 5:
            raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_CONFIGURATION_INVALID")
        self._port = port
        self._startup_timeout = float(startup_timeout_seconds)
        self._readiness_interval = float(readiness_interval_seconds)
        self._processes: dict[str, _LocalProcess] = {}

    @property
    def endpoint(self) -> str | None:
        """Return the stable endpoint when a fixed port was configured."""
        return f"http://127.0.0.1:{self._port}" if self._port is not None else None

    def capabilities(self) -> ComfyUIProcessHostCapabilities:
        return ComfyUIProcessHostCapabilities(
            helper_verified=True,
            process_sandboxed=False,
            network_egress_denied=False,
            filesystem_scope_enforced=False,
            custom_node_execution_supported=True,
            trusted_local_execution_supported=True,
        )

    @staticmethod
    def _allocate_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    async def launch(
        self, spec: ComfyUIProcessLaunchSpec
    ) -> ComfyUIProcessAttestation:
        if not isinstance(spec, ComfyUIProcessLaunchSpec):
            raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_SPEC_INVALID")
        if spec.execution_mode != "trusted_local":
            raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_MODE_UNSUPPORTED")
        port = self._port if self._port is not None else self._allocate_port()
        plan = build_comfyui_process_launch_plan(spec, port=port)
        materialize_extra_model_paths_config(plan)
        process: asyncio.subprocess.Process | None = None
        process_identity = uuid.uuid4().hex
        try:
            process = await asyncio.create_subprocess_exec(
                str(plan.executable),
                *plan.arguments,
                cwd=str(plan.working_directory),
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
                **({"start_new_session": True} if os.name == "posix" else {}),
            )
            if process.pid is None:
                raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_START_FAILED")
            attestation = ComfyUIProcessAttestation(
                process_id=process.pid,
                process_start_identity=process_identity,
                endpoint=plan.endpoint,
                runtime_version=spec.runtime_version,
                runtime_fingerprint=spec.runtime_fingerprint,
                package_set_fingerprint=spec.package_set_fingerprint,
                filesystem_scope_fingerprint=spec.filesystem_scope_fingerprint,
                helper_identity="myagent-python-local-process-host",
                sandbox_profile_id="trusted-local-no-sandbox",
                network_egress_denied=False,
                filesystem_scope_enforced=False,
                custom_nodes_enabled=spec.enable_custom_nodes,
                execution_mode="trusted_local",
            )
            await self._wait_until_ready(process, plan.endpoint)
            self._processes[process_identity] = _LocalProcess(process, attestation)
            return attestation
        except BaseException:
            if process is not None:
                await self._terminate_process(process, timeout_seconds=5.0)
            raise

    @staticmethod
    async def _terminate_process(
        process: asyncio.subprocess.Process, *, timeout_seconds: float
    ) -> None:
        """Reap the request-owned process tree where the platform supports groups."""
        if os.name == "posix":
            await terminate_process_group(
                process,
                grace_seconds=max(0.1, min(float(timeout_seconds) / 2, 5.0)),
            )
            return

        # Windows currently has no Job Object host in this trusted-local adapter.
        # Preserve bounded leader cleanup without claiming descendant termination.
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=timeout_seconds)
            except TimeoutError:
                process.kill()
                await asyncio.wait_for(process.wait(), timeout=timeout_seconds)

    async def _wait_until_ready(
        self, process: asyncio.subprocess.Process, endpoint: str
    ) -> None:
        deadline = asyncio.get_running_loop().time() + self._startup_timeout
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(2.0), trust_env=False, follow_redirects=False
        ) as client:
            while asyncio.get_running_loop().time() < deadline:
                if process.returncode is not None:
                    raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_EXITED_DURING_START")
                try:
                    response = await client.get(endpoint + "/system_stats")
                    if response.status_code == 200:
                        return
                except httpx.HTTPError:
                    pass
                await asyncio.sleep(self._readiness_interval)
        raise ComfyUIProcessError("COMFYUI_LOCAL_HOST_READINESS_TIMEOUT")

    def verify_ownership(self, attestation: ComfyUIProcessAttestation) -> bool:
        if not isinstance(attestation, ComfyUIProcessAttestation):
            return False
        current = self._processes.get(attestation.process_start_identity)
        return bool(
            current is not None
            and current.attestation == attestation
            and current.process.pid == attestation.process_id
            and current.process.returncode is None
        )

    async def terminate(
        self,
        attestation: ComfyUIProcessAttestation,
        *,
        timeout_seconds: float,
    ) -> None:
        current = self._processes.get(attestation.process_start_identity)
        if current is None or current.attestation != attestation:
            return
        process = current.process
        await self._terminate_process(process, timeout_seconds=timeout_seconds)
        self._processes.pop(attestation.process_start_identity, None)
