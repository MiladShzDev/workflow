"""Compose ComfyUI package, workflow, artifact and execution authorities.

The service is model-family neutral: image/video support is supplied only by
versioned application-owned templates and admitted node-package closures.
"""
from __future__ import annotations

import asyncio
import math
import re
from collections.abc import Mapping
from dataclasses import dataclass

from agent.inference.comfyui_api_client import ComfyUIReadOnlyApiClient
from agent.inference.comfyui_artifact_resolver import (
    ComfyUIManagedArtifactRecord,
    ComfyUIManagedArtifactResolver,
    ComfyUIManagedReference,
)
from agent.inference.comfyui_catalog import ComfyUIWorkflowCatalog
from agent.inference.comfyui_execution_api import (
    ComfyUIExecutionApiClient,
    ComfyUIExecutionArtifact,
)
from agent.inference.comfyui_package_verifier import ComfyUINodePackageVerifier
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIWorkflowCompiler,
    CompiledComfyUIWorkflow,
)
from agent.inference.video_output_inspector import (
    VideoOutputInspectionError,
    inspect_video_output,
)

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAX_TIMEOUT_SECONDS = 6 * 60 * 60


class ComfyUIWorkflowExecutionError(RuntimeError):
    """Stable error raised while composing one approved workflow execution."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)



@dataclass(frozen=True, slots=True)
class ComfyUIVideoOutputInspection:
    """Immutable common-inspector evidence for one ComfyUI video artifact."""

    container: str
    media_type: str
    extension: str
    codec: str
    width: int
    height: int
    frame_count: int
    fps: float
    duration_seconds: float
    inspection_level: str
    frame_decode_status: str

    def __post_init__(self) -> None:
        if (
            self.container not in {"mp4", "avi"}
            or self.media_type not in {"video/mp4", "video/x-msvideo"}
            or self.extension not in {".mp4", ".avi"}
            or not isinstance(self.codec, str)
            or not self.codec
            or type(self.width) is not int
            or not 1 <= self.width <= 16_384
            or type(self.height) is not int
            or not 1 <= self.height <= 16_384
            or type(self.frame_count) is not int
            or not 1 <= self.frame_count <= 1_000_000
            or isinstance(self.fps, bool)
            or not isinstance(self.fps, (int, float))
            or not math.isfinite(float(self.fps))
            or not 0 < self.fps <= 240
            or isinstance(self.duration_seconds, bool)
            or not isinstance(self.duration_seconds, (int, float))
            or not math.isfinite(float(self.duration_seconds))
            or not 0 < self.duration_seconds <= 6 * 60 * 60
            or self.inspection_level not in {"container_and_timing", "decoded_frames"}
            or not isinstance(self.frame_decode_status, str)
            or not self.frame_decode_status
        ):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID"
            )

    @classmethod
    def from_metadata(cls, metadata: Mapping[str, object]):
        try:
            return cls(
                container=metadata["container"],
                media_type=metadata["media_type"],
                extension=metadata["extension"],
                codec=metadata["codec"],
                width=metadata["width"],
                height=metadata["height"],
                frame_count=metadata["frame_count"],
                fps=metadata["fps"],
                duration_seconds=metadata["duration_seconds"],
                inspection_level=metadata["inspection_level"],
                frame_decode_status=metadata["frame_decode_status"],
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_VIDEO_INSPECTION_INVALID"
            ) from exc


@dataclass(frozen=True, slots=True)
class ComfyUIWorkflowExecutionResult:
    """Execution outputs bound to the exact template, catalog and compiled graph."""

    task: str
    workflow_id: str
    workflow_fingerprint: str
    catalog_fingerprint: str
    package_fingerprints: tuple[str, ...]
    artifacts: tuple[ComfyUIExecutionArtifact, ...]
    video_output_inspections: tuple[ComfyUIVideoOutputInspection, ...]

    def __post_init__(self) -> None:
        if (
            self.task not in {"image", "video"}
            or not isinstance(self.workflow_id, str)
            or not self.workflow_id
            or not isinstance(self.workflow_fingerprint, str)
            or _SHA256.fullmatch(self.workflow_fingerprint) is None
            or not isinstance(self.catalog_fingerprint, str)
            or _SHA256.fullmatch(self.catalog_fingerprint) is None
            or not isinstance(self.package_fingerprints, tuple)
            or any(
                not isinstance(item, str) or _SHA256.fullmatch(item) is None
                for item in self.package_fingerprints
            )
            or not isinstance(self.artifacts, tuple)
            or not 1 <= len(self.artifacts) <= 64
            or any(
                not isinstance(item, ComfyUIExecutionArtifact)
                or item.kind != self.task
                for item in self.artifacts
            )
            or not isinstance(self.video_output_inspections, tuple)
            or (
                self.task == "video"
                and (
                    len(self.video_output_inspections) != len(self.artifacts)
                    or any(
                        not isinstance(item, ComfyUIVideoOutputInspection)
                        for item in self.video_output_inspections
                    )
                )
            )
            or (self.task == "image" and self.video_output_inspections)
        ):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_RESULT_INVALID"
            )


class ComfyUIWorkflowExecutionService:
    """Run only a catalogued template against verified packages and artifacts."""

    def __init__(
        self,
        *,
        catalog: ComfyUIWorkflowCatalog,
        package_verifier: ComfyUINodePackageVerifier,
        discovery_client: ComfyUIReadOnlyApiClient,
        artifact_resolver: ComfyUIManagedArtifactResolver,
        compiler: ComfyUIWorkflowCompiler,
        execution_client: ComfyUIExecutionApiClient,
    ) -> None:
        required = (
            (catalog, "resolve"),
            (package_verifier, "verify_closure"),
            (discovery_client, "get_node_inventory"),
            (artifact_resolver, "resolve"),
            (compiler, "compile"),
            (execution_client, "execute"),
        )
        if any(not callable(getattr(owner, method, None)) for owner, method in required):
            raise ValueError("comfyui_workflow_execution_composition_invalid")
        if not callable(getattr(getattr(catalog, "template_catalog", None), "get", None)):
            raise TypeError("comfyui_workflow_template_catalog_required")
        if getattr(catalog, "node_admission_catalog", None) is None:
            raise ValueError("comfyui_node_admission_catalog_required")
        self._catalog = catalog
        self._package_verifier = package_verifier
        self._discovery_client = discovery_client
        self._artifact_resolver = artifact_resolver
        self._compiler = compiler
        self._execution_client = execution_client

    @staticmethod
    def _managed_references(spec) -> tuple[ComfyUIManagedReference, ...]:
        references: dict[str, ComfyUIManagedReference] = {}
        nodes = getattr(spec, "nodes", None)
        if not isinstance(nodes, tuple):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_SPEC_INVALID"
            )
        for node in nodes:
            inputs = getattr(node, "inputs", None)
            if not isinstance(inputs, Mapping):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_SPEC_INVALID"
                )
            for value in inputs.values():
                if isinstance(value, ComfyUIManagedReference):
                    key = f"{value.kind}:{value.reference_id}"
                    references[key] = value
        return tuple(references[key] for key in sorted(references))

    async def execute(
        self,
        *,
        template_id: str,
        template_version: str,
        parameters: Mapping[str, object],
        artifact_records: Mapping[str, ComfyUIManagedArtifactRecord],
        timeout_seconds: int,
        expected_task: str | None = None,
    ) -> ComfyUIWorkflowExecutionResult:
        """Resolve, verify, compile and execute one exact image or video template."""
        if (
            not isinstance(template_id, str)
            or not template_id
            or len(template_id) > 128
            or not isinstance(template_version, str)
            or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", template_version)
            or not isinstance(parameters, Mapping)
            or not isinstance(artifact_records, Mapping)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= _MAX_TIMEOUT_SECONDS
            or expected_task not in {None, "image", "video"}
        ):
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_INPUT_INVALID"
            )
        try:
            template = self._catalog.template_catalog.get(
                template_id, template_version
            )
            if expected_task is not None and template.task != expected_task:
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_TASK_MISMATCH"
                )
            installed = await asyncio.to_thread(
                self._package_verifier.verify_closure,
                self._catalog.node_admission_catalog,
                template.required_node_package_ids,
            )
            inventory = await self._discovery_client.get_node_inventory()
            resolution = self._catalog.resolve(
                template_id,
                template_version,
                parameters,
                inventory=inventory,
                installed_packages=installed,
            )
            references = self._managed_references(resolution.spec)
            resolved_references = await asyncio.to_thread(
                self._artifact_resolver.resolve,
                references=references,
                records=artifact_records,
            )
            compiled = self._compiler.compile(
                resolution.spec,
                inventory=inventory,
                admissions=resolution.admissions,
                managed_references=resolved_references,
            )
            if (
                not isinstance(compiled, CompiledComfyUIWorkflow)
                or compiled.task != template.task
                or compiled.workflow_id != template.workflow_id
            ):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_COMPILATION_INVALID"
                )
            artifacts = await self._execution_client.execute(
                compiled,
                timeout_seconds=timeout_seconds,
            )
            if (
                not isinstance(artifacts, tuple)
                or not artifacts
                or any(
                    not isinstance(item, ComfyUIExecutionArtifact)
                    or item.node_id not in compiled.output_node_ids
                    or item.kind != template.task
                    for item in artifacts
                )
            ):
                raise ComfyUIWorkflowExecutionError(
                    "COMFYUI_WORKFLOW_OUTPUT_CONTRACT_INVALID"
                )
            video_inspections: tuple[ComfyUIVideoOutputInspection, ...] = ()
            if template.task == "video":
                if sum(len(item.data) for item in artifacts) > 512 * 1024 * 1024:
                    raise ComfyUIWorkflowExecutionError(
                        "COMFYUI_WORKFLOW_VIDEO_OUTPUT_BATCH_TOO_LARGE"
                    )
                inspected: list[ComfyUIVideoOutputInspection] = []
                for artifact in artifacts:
                    try:
                        metadata = await asyncio.to_thread(
                            inspect_video_output,
                            artifact.data,
                            media_type=artifact.media_type,
                        )
                    except VideoOutputInspectionError as exc:
                        raise ComfyUIWorkflowExecutionError(
                            "COMFYUI_WORKFLOW_VIDEO_OUTPUT_INVALID"
                        ) from exc
                    inspected.append(
                        ComfyUIVideoOutputInspection.from_metadata(metadata)
                    )
                video_inspections = tuple(inspected)
            return ComfyUIWorkflowExecutionResult(
                task=template.task,
                workflow_id=compiled.workflow_id,
                workflow_fingerprint=compiled.fingerprint,
                catalog_fingerprint=resolution.catalog_fingerprint,
                package_fingerprints=compiled.package_fingerprints,
                artifacts=artifacts,
                video_output_inspections=video_inspections,
            )
        except ComfyUIWorkflowExecutionError:
            raise
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            code = getattr(exc, "code", None)
            if isinstance(code, str) and re.fullmatch(r"[A-Z0-9_]{1,96}", code):
                raise ComfyUIWorkflowExecutionError(code) from exc
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_FAILED"
            ) from exc
        except Exception as exc:
            raise ComfyUIWorkflowExecutionError(
                "COMFYUI_WORKFLOW_EXECUTION_FAILED"
            ) from exc

    async def close(self) -> None:
        """Close only the HTTP clients owned by this execution composition."""
        await self._discovery_client.close()
        await self._execution_client.close()
