"""Fail-closed per-stage resource planning for local video inference.

This planner models CPU, Metal GPU and ANE eligibility independently. It does
not execute or activate an accelerator; the managed adapter must provide exact
runtime/model qualification before a non-CPU route can be selected.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class VideoComputeBackend(str, Enum):
    CPU = "cpu"
    METAL = "metal"
    ANE = "ane"


class VideoPipelineStage(str, Enum):
    MODEL_LOAD = "model_load"
    TEXT_ENCODING = "text_encoding"
    LATENT_INITIALIZATION = "latent_initialization"
    DENOISING = "denoising"
    FRAME_DECODE = "frame_decode"
    UPSCALE = "upscale"
    VIDEO_ENCODING = "video_encoding"


@dataclass(frozen=True, slots=True)
class VideoBackendCapability:
    backend: VideoComputeBackend
    qualified: bool
    reason_code: str
    available_memory_bytes: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.backend, VideoComputeBackend):
            raise TypeError("invalid_video_compute_backend")
        if not isinstance(self.qualified, bool):
            raise TypeError("invalid_video_backend_qualification")
        if (
            not isinstance(self.reason_code, str)
            or not self.reason_code
            or self.reason_code != self.reason_code.strip()
            or len(self.reason_code) > 128
        ):
            raise ValueError("invalid_video_backend_reason")
        if self.available_memory_bytes is not None and (
            isinstance(self.available_memory_bytes, bool)
            or not isinstance(self.available_memory_bytes, int)
            or self.available_memory_bytes < 0
        ):
            raise ValueError("invalid_video_backend_memory")


@dataclass(frozen=True, slots=True)
class VideoResourceSnapshot:
    total_ram_bytes: int
    available_ram_bytes: int
    cpu_thread_budget: int
    capabilities: tuple[VideoBackendCapability, ...]

    def __post_init__(self) -> None:
        for name in ("total_ram_bytes", "available_ram_bytes", "cpu_thread_budget"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"invalid_video_resource_{name}")
        if self.total_ram_bytes <= 0 or self.available_ram_bytes > self.total_ram_bytes:
            raise ValueError("invalid_video_resource_memory_snapshot")
        if self.cpu_thread_budget < 1:
            raise ValueError("invalid_video_cpu_thread_budget")
        if not isinstance(self.capabilities, tuple) or any(
            not isinstance(item, VideoBackendCapability) for item in self.capabilities
        ):
            raise ValueError("invalid_video_backend_capabilities")
        if len({item.backend for item in self.capabilities}) != len(self.capabilities):
            raise ValueError("duplicate_video_backend_capability")


@dataclass(frozen=True, slots=True)
class VideoStageRequirement:
    stage: VideoPipelineStage
    preferred_backends: tuple[VideoComputeBackend, ...]
    estimated_working_memory_bytes: int | None
    cpu_thread_demand: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.stage, VideoPipelineStage):
            raise TypeError("invalid_video_pipeline_stage")
        if (
            not isinstance(self.preferred_backends, tuple)
            or not self.preferred_backends
            or any(
                not isinstance(item, VideoComputeBackend)
                for item in self.preferred_backends
            )
            or len(set(self.preferred_backends)) != len(self.preferred_backends)
        ):
            raise ValueError("invalid_video_stage_backend_preferences")
        if self.estimated_working_memory_bytes is not None and (
            isinstance(self.estimated_working_memory_bytes, bool)
            or not isinstance(self.estimated_working_memory_bytes, int)
            or self.estimated_working_memory_bytes < 0
        ):
            raise ValueError("invalid_video_stage_estimated_working_memory_bytes")
        value = self.cpu_thread_demand
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or not 1 <= value <= 512
        ):
            raise ValueError("invalid_video_stage_cpu_thread_demand")


@dataclass(frozen=True, slots=True)
class VideoStagePlan:
    stage: VideoPipelineStage
    backend: VideoComputeBackend | None
    cpu_threads: int
    estimated_working_memory_bytes: int | None
    reason_code: str

    def __post_init__(self) -> None:
        if not isinstance(self.stage, VideoPipelineStage):
            raise TypeError("invalid_video_stage_plan_stage")
        if self.backend is not None and not isinstance(
            self.backend, VideoComputeBackend
        ):
            raise TypeError("invalid_video_stage_plan_backend")
        if type(self.cpu_threads) is not int or self.cpu_threads < 0:
            raise ValueError("invalid_video_stage_plan_cpu_threads")
        if self.estimated_working_memory_bytes is not None and (
            type(self.estimated_working_memory_bytes) is not int
            or self.estimated_working_memory_bytes < 0
        ):
            raise ValueError("invalid_video_stage_plan_memory_estimate")
        if (
            not isinstance(self.reason_code, str)
            or not self.reason_code
            or self.reason_code != self.reason_code.strip()
            or len(self.reason_code) > 128
        ):
            raise ValueError("invalid_video_stage_plan_reason")
        if self.backend is None and self.cpu_threads != 0:
            raise ValueError("unavailable_video_stage_has_cpu_threads")
        if self.backend is VideoComputeBackend.CPU and self.cpu_threads < 1:
            raise ValueError("cpu_video_stage_requires_threads")
        if (
            self.backend in {VideoComputeBackend.METAL, VideoComputeBackend.ANE}
            and self.cpu_threads != 0
        ):
            raise ValueError("accelerator_video_stage_cannot_claim_cpu_threads")


def plan_video_stages(
    stages: tuple[VideoStageRequirement, ...],
    resources: VideoResourceSnapshot,
    *,
    ram_reserve_bytes: int,
) -> tuple[VideoStagePlan, ...]:
    """Plan each stage against qualified backends and conservative memory limits.

    CPU is not implicitly inserted into a stage's preferences. The caller must
    declare CPU support for that stage. A missing stage-memory estimate may use
    the CPU route only because the scheduler separately enforces host headroom;
    accelerator routes always require an explicit working-set estimate.
    Unknown capability never means available.
    """
    if not isinstance(stages, tuple) or any(
        not isinstance(stage, VideoStageRequirement) for stage in stages
    ):
        raise ValueError("invalid_video_stage_requirements")
    if (
        isinstance(ram_reserve_bytes, bool)
        or not isinstance(ram_reserve_bytes, int)
        or ram_reserve_bytes < 0
    ):
        raise ValueError("invalid_video_ram_reserve")
    if not isinstance(resources, VideoResourceSnapshot):
        raise TypeError("invalid_video_resource_snapshot")
    if not stages:
        raise ValueError("empty_video_stage_requirements")
    stage_order = tuple(VideoPipelineStage)
    stage_indices = tuple(stage_order.index(item.stage) for item in stages)
    if len(set(stage_indices)) != len(stage_indices):
        raise ValueError("duplicate_video_pipeline_stage")
    if stage_indices != tuple(sorted(stage_indices)):
        raise ValueError("video_pipeline_stage_order_invalid")
    capabilities = {item.backend: item for item in resources.capabilities}
    host_budget = max(0, resources.available_ram_bytes - ram_reserve_bytes)
    host_reserve_met = resources.available_ram_bytes >= ram_reserve_bytes
    plans: list[VideoStagePlan] = []
    for requirement in stages:
        selected: VideoComputeBackend | None = None
        reason = "NO_QUALIFIED_BACKEND"
        if not host_reserve_met:
            plans.append(
                VideoStagePlan(
                    stage=requirement.stage,
                    backend=None,
                    cpu_threads=0,
                    estimated_working_memory_bytes=(
                        requirement.estimated_working_memory_bytes
                    ),
                    reason_code="HOST_MEMORY_RESERVE_NOT_MET",
                )
            )
            continue
        for backend in requirement.preferred_backends:
            capability = capabilities.get(backend)
            if capability is None or not capability.qualified:
                reason = (
                    capability.reason_code if capability is not None
                    else "BACKEND_CAPABILITY_UNKNOWN"
                )
                continue
            estimate = requirement.estimated_working_memory_bytes
            if estimate is None:
                if backend is not VideoComputeBackend.CPU:
                    reason = "STAGE_MEMORY_ESTIMATE_UNAVAILABLE"
                    continue
                reason = "CPU_SELECTED_WITH_SCHEDULER_MEMORY_GUARD"
            else:
                if estimate > host_budget:
                    reason = "HOST_MEMORY_BUDGET_EXCEEDED"
                    continue
                if (
                    capability.available_memory_bytes is not None
                    and estimate > capability.available_memory_bytes
                ):
                    reason = "BACKEND_MEMORY_BUDGET_EXCEEDED"
                    continue
                reason = "QUALIFIED_BACKEND_SELECTED"
            selected = backend
            break
        plans.append(
            VideoStagePlan(
                stage=requirement.stage,
                backend=selected,
                cpu_threads=(
                    min(resources.cpu_thread_budget, requirement.cpu_thread_demand)
                    if selected is VideoComputeBackend.CPU
                    else 0
                ),
                estimated_working_memory_bytes=(
                    requirement.estimated_working_memory_bytes
                ),
                reason_code=reason,
            )
        )
    return tuple(plans)
