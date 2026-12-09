"""Regression tests for fail-closed video per-stage resource planning."""
from __future__ import annotations

import unittest

from agent.inference.video_resource_planner import (
    VideoBackendCapability,
    VideoComputeBackend,
    VideoPipelineStage,
    VideoResourceSnapshot,
    VideoStagePlan,
    VideoStageRequirement,
    plan_video_stages,
)


class VideoResourcePlannerTests(unittest.TestCase):
    def setUp(self):
        self.resources = VideoResourceSnapshot(
            total_ram_bytes=16 * 1024**3,
            available_ram_bytes=10 * 1024**3,
            cpu_thread_budget=7,
            capabilities=(
                VideoBackendCapability(VideoComputeBackend.CPU, True, "CPU_READY"),
                VideoBackendCapability(
                    VideoComputeBackend.METAL, False, "METAL_RUNTIME_UNQUALIFIED"
                ),
                VideoBackendCapability(
                    VideoComputeBackend.ANE, False, "ANE_NOT_IMPLEMENTED"
                ),
            ),
        )

    def test_stage_plan_rejects_invalid_cpu_thread_contracts(self):
        invalid_plans = (
            (VideoComputeBackend.CPU, 0, "cpu_video_stage_requires_threads"),
            (VideoComputeBackend.METAL, 1, "accelerator_video_stage_cannot_claim_cpu_threads"),
            (None, 1, "unavailable_video_stage_has_cpu_threads"),
            (VideoComputeBackend.CPU, True, "invalid_video_stage_plan_cpu_threads"),
        )
        for backend, cpu_threads, reason in invalid_plans:
            with (
                self.subTest(backend=backend, cpu_threads=cpu_threads),
                self.assertRaisesRegex(ValueError, reason),
            ):
                VideoStagePlan(
                        VideoPipelineStage.DENOISING,
                        backend,
                        cpu_threads,
                        1024,
                        "TEST_PLAN",
                    )

    def test_stage_plan_rejects_invalid_identity_memory_and_reason(self):
        invalid_values = (
            {"stage": "denoising"},
            {"backend": "cpu"},
            {"estimated_working_memory_bytes": True},
            {"estimated_working_memory_bytes": -1},
            {"reason_code": ""},
            {"reason_code": " INVALID"},
        )
        for override in invalid_values:
            values = {
                "stage": VideoPipelineStage.DENOISING,
                "backend": VideoComputeBackend.CPU,
                "cpu_threads": 1,
                "estimated_working_memory_bytes": 1024,
                "reason_code": "TEST_PLAN",
            }
            values.update(override)
            with self.subTest(override=override), self.assertRaises((TypeError, ValueError)):
                VideoStagePlan(**values)

    def test_stage_plan_accepts_unavailable_and_accelerator_contracts(self):
        unavailable = VideoStagePlan(
            VideoPipelineStage.DENOISING, None, 0, None, "NO_QUALIFIED_BACKEND"
        )
        accelerator = VideoStagePlan(
            VideoPipelineStage.DENOISING,
            VideoComputeBackend.METAL,
            0,
            1024,
            "QUALIFIED_BACKEND_SELECTED",
        )
        self.assertIsNone(unavailable.backend)
        self.assertIs(accelerator.backend, VideoComputeBackend.METAL)

    def test_unqualified_accelerators_fall_back_to_declared_cpu(self):
        stages = (
            VideoStageRequirement(
                VideoPipelineStage.TEXT_ENCODING,
                (VideoComputeBackend.ANE, VideoComputeBackend.CPU),
                512 * 1024**2,
                3,
            ),
            VideoStageRequirement(
                VideoPipelineStage.DENOISING,
                (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
                2 * 1024**3,
                12,
            ),
        )
        plans = plan_video_stages(stages, self.resources, ram_reserve_bytes=2 * 1024**3)
        self.assertEqual(
            [item.backend for item in plans], [VideoComputeBackend.CPU] * 2
        )
        self.assertEqual([item.cpu_threads for item in plans], [3, 7])
        self.assertEqual(plans[0].reason_code, "QUALIFIED_BACKEND_SELECTED")

    def test_qualified_metal_selected_only_when_memory_fits(self):
        resources = VideoResourceSnapshot(
            total_ram_bytes=self.resources.total_ram_bytes,
            available_ram_bytes=self.resources.available_ram_bytes,
            cpu_thread_budget=self.resources.cpu_thread_budget,
            capabilities=(
                VideoBackendCapability(VideoComputeBackend.CPU, True, "CPU_READY"),
                VideoBackendCapability(
                    VideoComputeBackend.METAL, True, "METAL_MODEL_SMOKE_QUALIFIED",
                    available_memory_bytes=3 * 1024**3,
                ),
            ),
        )
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
            2 * 1024**3,
            8,
        )
        plan = plan_video_stages((stage,), resources, ram_reserve_bytes=2 * 1024**3)[0]
        self.assertIs(plan.backend, VideoComputeBackend.METAL)
        self.assertEqual(plan.cpu_threads, 0)

    def test_memory_pressure_blocks_stage_without_fitting_backend(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
            9 * 1024**3,
            4,
        )
        plan = plan_video_stages(
            (stage,), self.resources, ram_reserve_bytes=2 * 1024**3
        )[0]
        self.assertIsNone(plan.backend)
        self.assertEqual(plan.reason_code, "HOST_MEMORY_BUDGET_EXCEEDED")

    def test_unknown_backend_is_not_assumed_available(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.UPSCALE,
            (VideoComputeBackend.ANE,),
            256 * 1024**2,
        )
        plan = plan_video_stages((stage,), self.resources, ram_reserve_bytes=1)[0]
        self.assertIsNone(plan.backend)
        self.assertEqual(plan.reason_code, "ANE_NOT_IMPLEMENTED")

    def test_rejects_empty_stage_plan(self):
        with self.assertRaisesRegex(ValueError, "empty_video_stage_requirements"):
            plan_video_stages((), self.resources, ram_reserve_bytes=0)

    def test_rejects_duplicate_pipeline_stage(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.CPU,),
            1,
        )
        with self.assertRaisesRegex(ValueError, "duplicate_video_pipeline_stage"):
            plan_video_stages((stage, stage), self.resources, ram_reserve_bytes=0)

    def test_rejects_noncanonical_stage_order(self):
        later = VideoStageRequirement(
            VideoPipelineStage.VIDEO_ENCODING,
            (VideoComputeBackend.CPU,),
            1,
        )
        earlier = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.CPU,),
            1,
        )
        with self.assertRaisesRegex(ValueError, "video_pipeline_stage_order_invalid"):
            plan_video_stages((later, earlier), self.resources, ram_reserve_bytes=0)

    def test_rejects_invalid_resource_snapshot_type(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.CPU,),
            1,
        )
        with self.assertRaisesRegex(TypeError, "invalid_video_resource_snapshot"):
            plan_video_stages((stage,), object(), ram_reserve_bytes=0)

    def test_rejects_duplicate_backend_capability(self):
        with self.assertRaises(ValueError):
            VideoResourceSnapshot(
                total_ram_bytes=100,
                available_ram_bytes=50,
                cpu_thread_budget=1,
                capabilities=(
                    VideoBackendCapability(VideoComputeBackend.CPU, True, "CPU_READY"),
                    VideoBackendCapability(VideoComputeBackend.CPU, True, "CPU_READY"),
                ),
            )

    def test_unknown_stage_memory_estimate_is_cpu_only_under_scheduler_guard(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.METAL, VideoComputeBackend.CPU),
            None,
            cpu_thread_demand=8,
        )
        plan = plan_video_stages((stage,), self.resources, ram_reserve_bytes=0)
        self.assertEqual(plan[0].backend, VideoComputeBackend.CPU)
        self.assertEqual(plan[0].cpu_threads, 7)
        self.assertIsNone(plan[0].estimated_working_memory_bytes)
        self.assertEqual(
            plan[0].reason_code,
            "CPU_SELECTED_WITH_SCHEDULER_MEMORY_GUARD",
        )

    def test_unknown_cpu_stage_estimate_requires_host_reserve(self):
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.CPU,),
            None,
        )
        plan = plan_video_stages(
            (stage,),
            self.resources,
            ram_reserve_bytes=self.resources.available_ram_bytes + 1,
        )
        self.assertIsNone(plan[0].backend)
        self.assertEqual(plan[0].reason_code, "HOST_MEMORY_RESERVE_NOT_MET")

    def test_unknown_stage_memory_estimate_never_qualifies_accelerator(self):
        resources = VideoResourceSnapshot(
            total_ram_bytes=self.resources.total_ram_bytes,
            available_ram_bytes=self.resources.available_ram_bytes,
            cpu_thread_budget=self.resources.cpu_thread_budget,
            capabilities=(
                VideoBackendCapability(
                    VideoComputeBackend.METAL,
                    True,
                    "METAL_RUNTIME_QUALIFIED",
                ),
            ),
        )
        stage = VideoStageRequirement(
            VideoPipelineStage.DENOISING,
            (VideoComputeBackend.METAL,),
            None,
        )
        plan = plan_video_stages((stage,), resources, ram_reserve_bytes=0)
        self.assertIsNone(plan[0].backend)
        self.assertEqual(plan[0].cpu_threads, 0)
        self.assertEqual(plan[0].reason_code, "STAGE_MEMORY_ESTIMATE_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
