"""Production composition for the universal ComfyUI video Driver.

This binds the reusable Driver to the same process supervisor used by the
workflow execution HTTP client. It never creates a subprocess or invents
Runtime, package, model, or workflow trust records.
"""
from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from agent.inference.comfyui_process_supervisor import (
    ComfyUIProcessLaunchSpec,
    ComfyUIProcessSupervisor,
)
from agent.inference.comfyui_video_driver import (
    ComfyUIVideoDriver,
    ComfyUIVideoDriverError,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceHostTarget
from agent.inference.video_generation_execution_contract import VideoExecutionRequest


class ComfyUIVideoDriverCompositionError(RuntimeError):
    """Stable failure while binding ComfyUI execution authorities."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class ComfyUIVideoDriverComposition:
    """Bind Driver, exact Runtime launch plan, supervisor and workflow clients."""

    def __init__(
        self,
        *,
        runtime_id: str,
        host_targets: tuple[RuntimeInferenceHostTarget, ...],
        workflow_execution_service: Any,
        process_supervisor: ComfyUIProcessSupervisor,
        launch_spec_factory: Callable[[VideoExecutionRequest], Any],
        artifact_records_factory: Callable[[VideoExecutionRequest], Any],
        execution_mode: str,
        driver_id: str = "comfyui-universal-video",
    ) -> None:
        if (
            not isinstance(runtime_id, str)
            or not runtime_id
            or not isinstance(host_targets, tuple)
            or not host_targets
            or any(
                not isinstance(item, RuntimeInferenceHostTarget)
                for item in host_targets
            )
            or not callable(
                getattr(workflow_execution_service, "execute_compatible", None)
            )
            or not isinstance(process_supervisor, ComfyUIProcessSupervisor)
            or not callable(launch_spec_factory)
            or not callable(artifact_records_factory)
            or execution_mode not in {"sandboxed", "trusted_local"}
        ):
            raise ComfyUIVideoDriverCompositionError(
                "COMFYUI_VIDEO_COMPOSITION_CONFIGURATION_INVALID"
            )

        execution_client = getattr(
            workflow_execution_service, "_execution_client", None
        )
        discovery_client = getattr(
            workflow_execution_service, "_discovery_client", None
        )
        ownership_check = getattr(execution_client, "_owned_process_check", None)
        if (
            not isinstance(getattr(execution_client, "base_url", None), str)
            or not isinstance(getattr(discovery_client, "base_url", None), str)
            or execution_client.base_url != discovery_client.base_url
            or getattr(ownership_check, "__self__", None)
            is not process_supervisor
            or getattr(ownership_check, "__name__", None) != "is_owned_process"
        ):
            raise ComfyUIVideoDriverCompositionError(
                "COMFYUI_VIDEO_PROCESS_SUPERVISOR_BINDING_INVALID"
            )

        try:
            capabilities = process_supervisor.host_capabilities()
        except Exception as exc:
            raise ComfyUIVideoDriverCompositionError(
                "COMFYUI_VIDEO_PROCESS_HOST_UNAVAILABLE"
            ) from exc
        if not capabilities.supports(
            custom_nodes=False,
            execution_mode=execution_mode,
        ):
            raise ComfyUIVideoDriverCompositionError(
                "COMFYUI_VIDEO_PROCESS_EXECUTION_MODE_UNAVAILABLE"
            )

        self.runtime_id = runtime_id
        self._process_supervisor = process_supervisor
        self._launch_spec_factory = launch_spec_factory
        self._execution_endpoint = execution_client.base_url
        self._execution_mode = execution_mode
        self.driver = ComfyUIVideoDriver(
            runtime_id=runtime_id,
            host_targets=host_targets,
            workflow_execution_service=workflow_execution_service,
            ensure_process_ready=self.ensure_process_ready,
            artifact_records_factory=artifact_records_factory,
            driver_id=driver_id,
        )

    async def _build_launch_spec(
        self, request: VideoExecutionRequest,
    ) -> ComfyUIProcessLaunchSpec:
        identity = request.runtime_identity
        if identity is None or identity.runtime_id != self.runtime_id:
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_RUNTIME_IDENTITY_UNAVAILABLE"
            )
        try:
            value = self._launch_spec_factory(request)
            spec = await value if inspect.isawaitable(value) else value
        except Exception as exc:
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_PROCESS_LAUNCH_PLAN_UNAVAILABLE"
            ) from exc
        if (
            not isinstance(spec, ComfyUIProcessLaunchSpec)
            or spec.runtime_version != identity.version
            or spec.runtime_fingerprint != identity.candidate_fingerprint
            or spec.execution_mode != self._execution_mode
        ):
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_PROCESS_RUNTIME_IDENTITY_MISMATCH"
            )
        return spec

    async def ensure_process_ready(self, request: VideoExecutionRequest) -> None:
        """Start/reuse only the exact Runtime-bound process owned by this supervisor."""
        spec = await self._build_launch_spec(request)
        capabilities = self._process_supervisor.host_capabilities()
        if not capabilities.supports(
            custom_nodes=spec.enable_custom_nodes,
            execution_mode=spec.execution_mode,
        ):
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_PROCESS_EXECUTION_MODE_UNAVAILABLE"
            )
        try:
            attestation = await self._process_supervisor.ensure_started(spec)
        except Exception as exc:
            code = getattr(exc, "code", None)
            if isinstance(code, str) and code.startswith("COMFYUI_"):
                raise ComfyUIVideoDriverError(code) from exc
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_PROCESS_READINESS_FAILED"
            ) from exc

        if (
            attestation.runtime_version != request.runtime_identity.version
            or attestation.runtime_fingerprint
            != request.runtime_identity.candidate_fingerprint
            or attestation.endpoint != self._execution_endpoint
        ):
            try:
                await self._process_supervisor.stop()
            except Exception as exc:
                raise ComfyUIVideoDriverError(
                    "COMFYUI_VIDEO_PROCESS_ATTESTATION_CLEANUP_FAILED"
                ) from exc
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_PROCESS_ATTESTATION_MISMATCH"
            )

    async def close(self) -> None:
        """Release HTTP clients and stop the app-owned process during shutdown."""
        service = self.driver._workflow_execution_service
        clients = (
            getattr(service, "_execution_client", None),
            getattr(service, "_discovery_client", None),
        )
        try:
            for client in clients:
                close = getattr(client, "close", None)
                if callable(close):
                    value = close()
                    if inspect.isawaitable(value):
                        await value
        finally:
            await self._process_supervisor.close()
