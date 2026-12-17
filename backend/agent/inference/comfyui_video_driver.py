"""Universal ComfyUI video-family adapter for the existing video Driver registry.

Model-family compatibility is resolved by the managed model inventory and the
versioned ComfyUI workflow catalog. This adapter deliberately has no compiled
architecture/format allowlist and never accepts caller-authored workflow JSON.
"""
from __future__ import annotations

import inspect
import re
from collections.abc import Callable, Mapping
from typing import Any

from agent.inference.comfyui_artifact_resolver import ComfyUIManagedArtifactRecord
from agent.inference.comfyui_video_api import GenerateComfyUIVideoPayload
from agent.inference.comfyui_workflow_execution import (
    ComfyUIVideoOutputInspection,
    ComfyUIWorkflowExecutionResult,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_generation_execution_contract import (
    VideoExecutionRequest,
    VideoExecutionResult,
    VideoGenerationDriverDescriptor,
    VideoGenerationProductResult,
)

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


class ComfyUIVideoDriverError(RuntimeError):
    """Stable failure at the ComfyUI-to-video-Driver composition boundary."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class ComfyUIVideoDriver:
    """One universal video Driver backed by catalogued ComfyUI workflows.

    The two injected callbacks are app-owned composition points:
    * ensure_process_ready must use ComfyUIProcessSupervisor and its native Host.
    * artifact_records_factory must resolve exact managed records from MYAGENT's
      trusted inventory; it must not trust model/provider supplied filesystem paths.

    A concrete architecture/format/mode is selected later by
    ComfyUIWorkflowExecutionService.execute_compatible().
    """

    runtime_capabilities = (
        "comfyui.catalogued_workflows",
        "comfyui.managed_artifacts",
        "comfyui.video_output_inspection",
        "video_generation",
    )

    def __init__(
        self,
        *,
        runtime_id: str,
        host_targets: tuple[RuntimeInferenceHostTarget, ...],
        workflow_execution_service: Any,
        ensure_process_ready: Callable[[VideoExecutionRequest], Any],
        artifact_records_factory: Callable[[VideoExecutionRequest], Any],
        driver_id: str = "comfyui-universal-video",
    ) -> None:
        if (
            not isinstance(runtime_id, str) or _TOKEN.fullmatch(runtime_id) is None
            or not isinstance(driver_id, str) or _TOKEN.fullmatch(driver_id) is None
            or not isinstance(host_targets, tuple) or not host_targets
            or any(not isinstance(item, RuntimeInferenceHostTarget) for item in host_targets)
            or len(set(host_targets)) != len(host_targets)
            or not callable(getattr(workflow_execution_service, "execute_compatible", None))
            or not callable(ensure_process_ready)
            or not callable(artifact_records_factory)
        ):
            raise ValueError("comfyui_video_driver_configuration_invalid")

        self.runtime_id = runtime_id
        self._workflow_execution_service = workflow_execution_service
        self._ensure_process_ready = ensure_process_ready
        self._artifact_records_factory = artifact_records_factory
        self.descriptor = VideoGenerationDriverDescriptor(
            driver_id=driver_id,
            runtime_id=runtime_id,
            architectures=("*",),
            tasks=("video_generation",),
            modes=("*",),
            artifact_formats=("*",),
            artifact_roles=("*",),
            host_targets=host_targets,
            parameter_names=("*",),
        )

    def supports(self, request: VideoExecutionRequest) -> bool:
        """Match any family identity; catalog templates decide real compatibility."""
        return (
            isinstance(request, VideoExecutionRequest)
            and request.runtime_identity is not None
            and request.runtime_identity.runtime_id == self.runtime_id
            and self.descriptor.matches(request)
        )

    async def _await_if_needed(self, value: Any) -> Any:
        return await value if inspect.isawaitable(value) else value

    async def _resolve_artifact_records(
        self, request: VideoExecutionRequest,
    ) -> tuple[str, Mapping[str, ComfyUIManagedArtifactRecord]]:
        try:
            resolved = await self._await_if_needed(
                self._artifact_records_factory(request)
            )
        except Exception as exc:
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_ARTIFACT_RESOLUTION_FAILED"
            ) from exc
        if (
            not isinstance(resolved, tuple) or len(resolved) != 2
            or not isinstance(resolved[0], str)
            or _TOKEN.fullmatch(resolved[0]) is None
            or not isinstance(resolved[1], Mapping)
        ):
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_ARTIFACT_RESOLUTION_INVALID"
            )

        primary_model_reference_id, records = resolved
        expected_key = f"model:{primary_model_reference_id}"
        primary_record = records.get(expected_key)
        primary_artifacts = [
            item for item in request.artifacts if item.role == "primary_model"
        ]
        if (
            len(primary_artifacts) != 1
            or not isinstance(primary_record, ComfyUIManagedArtifactRecord)
            or primary_record.reference.kind != "model"
            or primary_record.reference.reference_id != primary_model_reference_id
            or primary_record.model_architecture != request.model.architecture
            or primary_record.artifact_format != request.model.artifact_format
            or primary_record.size_bytes != primary_artifacts[0].size_bytes
            or primary_record.sha256 != primary_artifacts[0].sha256
            or any(
                not isinstance(key, str)
                or not isinstance(record, ComfyUIManagedArtifactRecord)
                or key != f"{record.reference.kind}:{record.reference.reference_id}"
                for key, record in records.items()
            )
        ):
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_ARTIFACT_IDENTITY_MISMATCH"
            )
        return primary_model_reference_id, records

    async def execute(self, request: VideoExecutionRequest) -> VideoExecutionResult:
        if not self.supports(request):
            raise ComfyUIVideoDriverError("COMFYUI_VIDEO_REQUEST_UNSUPPORTED")

        await self._await_if_needed(self._ensure_process_ready(request))
        primary_model_reference_id, artifact_records = await self._resolve_artifact_records(
            request
        )

        parameters = dict(request.parameters)
        if "prompt" in parameters and parameters["prompt"] != request.prompt:
            raise ComfyUIVideoDriverError("COMFYUI_VIDEO_PROMPT_CONFLICT")
        parameters["prompt"] = request.prompt

        workflow_result = await self._workflow_execution_service.execute_compatible(
            task="video",
            mode=request.mode,
            primary_model_reference_id=primary_model_reference_id,
            parameters=parameters,
            artifact_records=artifact_records,
            timeout_seconds=request.timeout_seconds,
        )
        if (
            not isinstance(workflow_result, ComfyUIWorkflowExecutionResult)
            or workflow_result.task != "video"
            or len(workflow_result.artifacts) != 1
            or len(workflow_result.video_output_inspections) != 1
        ):
            raise ComfyUIVideoDriverError(
                "COMFYUI_VIDEO_OUTPUT_CARDINALITY_INVALID"
            )

        artifact = workflow_result.artifacts[0]
        inspection = workflow_result.video_output_inspections[0]
        if (
            not isinstance(inspection, ComfyUIVideoOutputInspection)
            or artifact.kind != "video"
            or artifact.media_type != inspection.media_type
        ):
            raise ComfyUIVideoDriverError("COMFYUI_VIDEO_OUTPUT_EVIDENCE_INVALID")

        return VideoExecutionResult(
            runtime_id=request.runtime_id,
            model=request.model,
            media_type=inspection.media_type,
            data=artifact.data,
            width=inspection.width,
            height=inspection.height,
            frame_count=inspection.frame_count,
            fps=inspection.fps,
            driver_id=self.descriptor.driver_id,
            host_target=request.host_target,
            artifact_fingerprint=request.artifact_fingerprint,
            diagnostics={
                "workflow_id": workflow_result.workflow_id,
                "workflow_fingerprint": workflow_result.workflow_fingerprint,
                "catalog_fingerprint": workflow_result.catalog_fingerprint,
                "package_fingerprints": list(workflow_result.package_fingerprints),
                "output_filename": artifact.filename,
                "output_sha256": artifact.sha256,
                "video_container": inspection.container,
                "video_codec": inspection.codec,
                "inspection_level": inspection.inspection_level,
                "frame_decode_status": inspection.frame_decode_status,
                "decoded_frame_count": (
                    inspection.frame_count
                    if inspection.inspection_level == "decoded_frames"
                    else None
                ),
            },
            runtime_identity=request.runtime_identity,
        )

    def finalize_product_result(
        self,
        request: VideoExecutionRequest,
        result: VideoExecutionResult,
        generation_profile: Mapping[str, Any],
    ) -> VideoGenerationProductResult:
        """Validate and project inspected ComfyUI output into the Product contract."""
        if (
            not self.supports(request)
            or not isinstance(result, VideoExecutionResult)
            or result.driver_id != self.descriptor.driver_id
            or result.runtime_id != request.runtime_id
            or result.model != request.model
            or result.host_target != request.host_target
            or result.artifact_fingerprint != request.artifact_fingerprint
            or result.runtime_identity != request.runtime_identity
            or not isinstance(generation_profile, Mapping)
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID",
            )
        if (
            result.media_type not in {"video/mp4", "video/x-msvideo"}
            or result.width > 1280
            or result.height > 1280
            or result.frame_count > 121
            or not 1 <= result.fps <= 24
            or not float(result.fps).is_integer()
        ):
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID",
            )
        runtime_identity = request.runtime_identity
        if runtime_identity is None:
            raise RuntimeInferenceError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID,
                reason_code="COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID",
            )

        diagnostics = dict(result.diagnostics or {})
        output_fps = int(result.fps)
        duration_seconds = result.frame_count / output_fps
        profile = dict(generation_profile)
        profile.update({
            "schema_version": 1,
            "architecture": request.model.architecture,
            "task": request.model.task,
            "model_fingerprint": request.model.fingerprint,
            "runtime_id": request.runtime_id,
            "runtime_fingerprint": runtime_identity.candidate_fingerprint,
            "mode": request.mode,
            "native_width": result.width,
            "native_height": result.height,
            "fps": output_fps,
            "frame_count": result.frame_count,
            "duration_seconds": duration_seconds,
            "parameters": dict(request.parameters),
            "workflow_id": diagnostics.get("workflow_id"),
            "workflow_fingerprint": diagnostics.get("workflow_fingerprint"),
            "catalog_fingerprint": diagnostics.get("catalog_fingerprint"),
        })
        return VideoGenerationProductResult(
            data=result.data,
            media_type=result.media_type,
            width=result.width,
            height=result.height,
            frame_count=result.frame_count,
            fps=result.fps,
            duration_seconds=duration_seconds,
            generation_profile=profile,
            diagnostics=diagnostics,
        )

    def normalize_product_parameters(
        self, parameters: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        """Bound catalog parameters; the selected workflow template validates them."""
        if (
            not isinstance(parameters, Mapping)
            or len(parameters) > 128
            or any(
                not isinstance(key, str) or not key.strip() or len(key) > 128
                or (value is not None and type(value) not in (str, int, float, bool))
                or (isinstance(value, str) and len(value) > 4096)
                for key, value in parameters.items()
            )
        ):
            raise ValueError("comfyui_video_product_parameters_invalid")
        return dict(parameters)

    def build_product_payload(
        self, common: Mapping[str, Any], parameters: Mapping[str, Any],
    ) -> GenerateComfyUIVideoPayload:
        if not isinstance(common, Mapping) or not isinstance(parameters, Mapping):
            raise TypeError("comfyui_video_product_request_context_invalid")
        return GenerateComfyUIVideoPayload.model_validate(
            {**common, "parameters": dict(parameters)}
        )

    async def execute_product(
        self, payload: GenerateComfyUIVideoPayload, request_context: Any,
    ) -> Mapping[str, Any]:
        """Run the Managed ComfyUI Product lifecycle for this Driver."""
        from agent.inference.comfyui_video_product import (
            execute_comfyui_product_generation,
        )
        from agent.inference.video_generation_product_orchestration import (
            VideoGenerationProductRequestContext,
        )

        if not isinstance(request_context, VideoGenerationProductRequestContext):
            raise TypeError("comfyui_video_product_request_context_invalid")
        return await execute_comfyui_product_generation(
            payload,
            request_context,
            dependencies=request_context.product_dependencies,
        )
