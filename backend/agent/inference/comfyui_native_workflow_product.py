"""Catalog-neutral Product execution for user-selected ComfyUI workflows.

This service deliberately accepts native ComfyUI API graphs and delegates process
ownership, endpoint binding, transport bounds and cancellation to the supplied
execution client. It does not select models, templates, or custom nodes.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from agent.inference.comfyui_execution_api import (
    ComfyUIExecutionApiClient,
    ComfyUIExecutionArtifact,
    ComfyUIExecutionError,
)
from agent.inference.comfyui_workflow_execution import (
    ComfyUIVideoOutputInspection,
)
from agent.inference.video_output_inspector import (
    VideoOutputInspectionError,
    inspect_video_output,
)


class ComfyUINativeWorkflowProductError(RuntimeError):
    """Stable error at the catalog-neutral Product execution boundary."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUINativeWorkflowProductResult:
    """Verified native graph execution result with task-specific output evidence."""

    task: str
    graph_fingerprint: str
    artifacts: tuple[ComfyUIExecutionArtifact, ...]
    video_output_inspections: tuple[ComfyUIVideoOutputInspection, ...]

    def __post_init__(self) -> None:
        if (
            self.task not in {"image", "video"}
            or not isinstance(self.graph_fingerprint, str)
            or len(self.graph_fingerprint) != 64
            or any(char not in "0123456789abcdef" for char in self.graph_fingerprint)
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
            raise ComfyUINativeWorkflowProductError(
                "COMFYUI_NATIVE_WORKFLOW_RESULT_INVALID"
            )


class ComfyUINativeWorkflowProductService:
    """Execute user-owned native graphs without MYAGENT template/node catalogs."""

    def __init__(self, *, execution_client: ComfyUIExecutionApiClient) -> None:
        if (
            not callable(getattr(execution_client, "execute_prompt_graph", None))
            or not callable(getattr(execution_client, "close", None))
        ):
            raise TypeError("comfyui_native_execution_client_required")
        self._execution_client = execution_client

    async def execute(
        self,
        *,
        graph: Mapping[str, Any],
        task: str,
        output_node_ids: tuple[str, ...],
        timeout_seconds: int,
        poll_interval_seconds: float = 0.5,
    ) -> ComfyUINativeWorkflowProductResult:
        if (
            not isinstance(graph, Mapping)
            or not isinstance(output_node_ids, tuple)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= ComfyUIExecutionApiClient.MAX_TIMEOUT_SECONDS
            or isinstance(poll_interval_seconds, bool)
            or not isinstance(poll_interval_seconds, (int, float))
            or not 0.1 <= poll_interval_seconds <= 5
        ):
            raise ComfyUINativeWorkflowProductError(
                "COMFYUI_NATIVE_WORKFLOW_INPUT_INVALID"
            )
        try:
            normalized = ComfyUIExecutionApiClient._validate_prompt_graph(
                graph, output_node_ids, task
            )
            encoded = json.dumps(
                normalized,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
            graph_fingerprint = hashlib.sha256(encoded).hexdigest()
            artifacts = await self._execution_client.execute_prompt_graph(
                normalized,
                task=task,
                output_node_ids=output_node_ids,
                timeout_seconds=timeout_seconds,
                poll_interval_seconds=poll_interval_seconds,
            )
        except ComfyUIExecutionError as exc:
            raise ComfyUINativeWorkflowProductError(exc.code) from exc
        except (TypeError, ValueError, RecursionError) as exc:
            raise ComfyUINativeWorkflowProductError(
                "COMFYUI_NATIVE_WORKFLOW_INPUT_INVALID"
            ) from exc

        if (
            not isinstance(artifacts, tuple)
            or not artifacts
            or len(artifacts) > 64
            or any(
                not isinstance(item, ComfyUIExecutionArtifact)
                or item.node_id not in output_node_ids
                or item.kind != task
                or (task == "image" and not item.media_type.startswith("image/"))
                or (task == "video" and not item.media_type.startswith("video/"))
                for item in artifacts
            )
        ):
            raise ComfyUINativeWorkflowProductError(
                "COMFYUI_NATIVE_WORKFLOW_OUTPUT_INVALID"
            )

        if sum(len(item.data) for item in artifacts) > 512 * 1024 * 1024:
            raise ComfyUINativeWorkflowProductError(
                "COMFYUI_NATIVE_WORKFLOW_OUTPUT_BATCH_TOO_LARGE"
            )

        inspections: tuple[ComfyUIVideoOutputInspection, ...] = ()
        if task == "video":
            inspected = []
            for artifact in artifacts:
                try:
                    metadata = await asyncio.to_thread(
                        inspect_video_output,
                        artifact.data,
                        media_type=artifact.media_type,
                    )
                    inspected.append(
                        ComfyUIVideoOutputInspection.from_metadata(metadata)
                    )
                except (VideoOutputInspectionError, ValueError, TypeError, RuntimeError) as exc:
                    raise ComfyUINativeWorkflowProductError(
                        "COMFYUI_NATIVE_WORKFLOW_VIDEO_OUTPUT_INVALID"
                    ) from exc
            inspections = tuple(inspected)

        return ComfyUINativeWorkflowProductResult(
            task=task,
            graph_fingerprint=graph_fingerprint,
            artifacts=artifacts,
            video_output_inspections=inspections,
        )

    async def close(self) -> None:
        await self._execution_client.close()
