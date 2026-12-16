"""Offline Wan 2.2 TI2V text-to-video through a managed stable-diffusion.cpp CLI.

The argument list is fixed by this driver. Callers supply three verified local
model files and bounded numeric options; no shell, extra flags, remote model
identifiers or downloads are accepted.
"""
from __future__ import annotations

import asyncio
import logging
import os
import re
import signal
import stat
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)
from agent.inference.video_output_inspector import (
    VideoOutputInspectionError,
    inspect_video_output,
)
from agent.inference.video_resource_planner import (
    VideoComputeBackend,
    VideoPipelineStage,
    VideoStagePlan,
)

logger = logging.getLogger(__name__)


class StableDiffusionCppVideoError(RuntimeInferenceError):
    """Stable failure raised by the stable-diffusion.cpp video driver."""


def _fail(code: RuntimeInferenceFailureCode) -> StableDiffusionCppVideoError:
    return StableDiffusionCppVideoError(code)


_STEP_PROGRESS_PATTERN = re.compile(
    rb"(?:step|sampling(?:\s+step)?)\s*[:#]?\s*(\d{1,3})\s*(?:/|of)\s*(\d{1,3})",
    re.IGNORECASE,
)


async def _drain_bounded(
    stream: asyncio.StreamReader,
    limit: int = 64 * 1024,
    progress_callback: Callable[[int, str], None] | None = None,
) -> bytes:
    """Drain bounded CLI output and report only explicitly emitted denoising steps."""
    chunks: list[bytes] = []
    captured = 0
    pending = b""
    while chunk := await stream.read(8192):
        if captured < limit:
            kept = chunk[: limit - captured]
            chunks.append(kept)
            captured += len(kept)
        if progress_callback is not None:
            pending = (pending + chunk)[-4096:]
            while b"\n" in pending or b"\r" in pending:
                split_at = min(
                    (index for index in (pending.find(b"\n"), pending.find(b"\r")) if index >= 0),
                    default=-1,
                )
                if split_at < 0:
                    break
                line, pending = pending[:split_at], pending[split_at + 1:]
                match = _STEP_PROGRESS_PATTERN.search(line)
                if match is None:
                    continue
                step, total = (int(value) for value in match.groups())
                if 1 <= total <= 1000 and 0 <= step <= total:
                    progress_callback(
                        5 + ((step * 85 + total // 2) // total),
                        "denoising",
                    )
    if progress_callback is not None:
        match = _STEP_PROGRESS_PATTERN.search(pending)
        if match is not None:
            step, total = (int(value) for value in match.groups())
            if 1 <= total <= 1000 and 0 <= step <= total:
                progress_callback(
                    5 + ((step * 85 + total // 2) // total),
                    "denoising",
                )
    return b"".join(chunks)


_WAN_NEGATIVE_PROMPT = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，"
    "整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，"
    "画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，"
    "静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走； "
    "overexposed, static, blurry, low detail, watermark, gray overall, low quality, "
    "jpeg artifacts, deformed anatomy, extra limbs, fused fingers, distorted face"
)


class StableDiffusionCppVideoAdapter:
    """Text-to-video driver; one generation at a time per instance."""

    runtime_id = "stable-diffusion.cpp"
    source_repository = "leejet/stable-diffusion.cpp"
    supported_formats = ("gguf",)
    supported_tasks = ("video_generation",)
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )

    MAX_PROMPT_CHARS = 4_000
    MAX_OUTPUT_BYTES = 256 * 1024 * 1024
    # CPU video generation can take hours.
    MAX_TIMEOUT_SECONDS = 6 * 60 * 60

    def __init__(self) -> None:
        self._lock = asyncio.Lock()

    @staticmethod
    def _validate_weights(path: Path, suffixes: tuple[str, ...]) -> Path:
        unavailable = RuntimeInferenceFailureCode.MODEL_UNAVAILABLE
        if (
            not isinstance(path, Path)
            or path.is_symlink()
            or path.suffix.lower() not in suffixes
        ):
            raise _fail(unavailable)
        try:
            resolved = path.resolve(strict=True)
            if not resolved.is_file() or resolved.stat().st_size < 16:
                raise _fail(unavailable)
            if resolved.suffix.lower() == ".gguf":
                with resolved.open("rb") as stream:
                    if stream.read(4) != b"GGUF":
                        raise _fail(unavailable)
        except OSError as exc:
            raise _fail(unavailable) from exc
        return resolved

    @classmethod
    def _validate_options(cls, prompt: str, options: dict[str, Any]) -> dict[str, Any]:
        invalid = RuntimeInferenceFailureCode.RESPONSE_INVALID
        defaults: dict[str, Any] = {
            "width": 480, "height": 832, "num_frames": 33,
            "steps": 20, "cfg_scale": 6.0, "fps": 16, "seed": 42,
            "negative_prompt": "",
        }
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or "\x00" in prompt
            or len(prompt) > cls.MAX_PROMPT_CHARS
            or not isinstance(options, dict)
            or set(options) - set(defaults)
        ):
            raise _fail(invalid)
        value = {**defaults, **options}
        cfg = value["cfg_scale"]
        negative_prompt = value["negative_prompt"]
        if (
            not isinstance(negative_prompt, str)
            or "\x00" in negative_prompt
            or len(negative_prompt) > 1000
        ):
            raise _fail(invalid)
        integers = ("width", "height", "num_frames", "steps", "fps", "seed")
        if (
            any(type(value[name]) is not int for name in integers)
            or any(
                not 256 <= value[name] <= 1280 or value[name] % 32
                for name in ("width", "height")
            )
            or not 5 <= value["num_frames"] <= 121
            or (value["num_frames"] - 1) % 4
            or not 1 <= value["steps"] <= 50
            or not 1 <= value["fps"] <= 24
            or not 0 <= value["seed"] <= 2**31 - 1
            or type(cfg) not in (int, float)
            or not 1.0 <= cfg <= 10.0
        ):
            raise _fail(invalid)
        value["prompt"] = prompt.strip()
        value["negative_prompt"] = negative_prompt.strip()
        return value

    async def generate(self, **_: Any) -> dict[str, Any]:
        """Video-only driver: the generic text interface fails closed."""
        raise _fail(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)

    @staticmethod
    async def _stop(process: asyncio.subprocess.Process) -> None:
        for signum in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(process.pid, signum)
            except ProcessLookupError:
                break
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
                return
            except TimeoutError:
                continue
        await process.wait()

    def _read_video_sync(
        self, output: Path, request: dict[str, Any]
    ) -> tuple[bytes, dict[str, int | float | str | bool]]:
        invalid = RuntimeInferenceFailureCode.RESPONSE_INVALID
        try:
            info = output.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or not 16 <= info.st_size <= self.MAX_OUTPUT_BYTES
            ):
                raise _fail(invalid)
            data = output.read_bytes()
        except OSError as exc:
            raise _fail(invalid) from exc
        try:
            metadata = inspect_video_output(data, media_type="video/x-msvideo")
        except VideoOutputInspectionError as exc:
            raise _fail(invalid) from exc
        if (
            metadata["width"] != request["width"]
            or metadata["height"] != request["height"]
            or metadata["frame_count"] != request["num_frames"]
            or metadata["fps_numerator"] != request["fps"] * metadata["fps_denominator"]
        ):
            raise _fail(invalid)
        return data, metadata

    async def _read_video(
        self, output: Path, request: dict[str, Any]
    ) -> tuple[bytes, dict[str, int | float | str | bool]]:
        inspection_task = asyncio.create_task(
            asyncio.to_thread(self._read_video_sync, output, request)
        )
        try:
            return await asyncio.shield(inspection_task)
        except asyncio.CancelledError:
            while not inspection_task.done():
                try:
                    await asyncio.shield(inspection_task)
                except asyncio.CancelledError:
                    continue
                except StableDiffusionCppVideoError:
                    break
            if inspection_task.done() and not inspection_task.cancelled():
                inspection_task.exception()
            raise

    @staticmethod
    def _stage_backend_assignments(
        stage_plan: tuple[VideoStagePlan, ...],
    ) -> tuple[str, str, tuple[VideoStagePlan, ...]]:
        """Translate the scheduler-qualified stage plan to CLI modules."""
        required_stages = {
            VideoPipelineStage.MODEL_LOAD,
            VideoPipelineStage.TEXT_ENCODING,
            VideoPipelineStage.LATENT_INITIALIZATION,
            VideoPipelineStage.DENOISING,
            VideoPipelineStage.FRAME_DECODE,
            VideoPipelineStage.VIDEO_ENCODING,
        }
        if (
            not isinstance(stage_plan, tuple)
            or any(not isinstance(item, VideoStagePlan) for item in stage_plan)
            or {item.stage for item in stage_plan} != required_stages
            or len(stage_plan) != len(required_stages)
            or tuple(item.stage for item in stage_plan) != (
                VideoPipelineStage.MODEL_LOAD,
                VideoPipelineStage.TEXT_ENCODING,
                VideoPipelineStage.LATENT_INITIALIZATION,
                VideoPipelineStage.DENOISING,
                VideoPipelineStage.FRAME_DECODE,
                VideoPipelineStage.VIDEO_ENCODING,
            )
            or any(
                type(item.cpu_threads) is not int or item.cpu_threads < 0
                for item in stage_plan
            )
        ):
            raise _fail(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        by_stage = {item.stage: item for item in stage_plan}
        if any(item.backend is None for item in stage_plan):
            raise _fail(RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE)

        def backend_name(stage: VideoPipelineStage) -> str:
            backend = by_stage[stage].backend
            # This managed executable is registered and qualified for CPU only.
            # Do not trust a caller-supplied plan to authorize Metal/ANE placement.
            if backend is not VideoComputeBackend.CPU:
                raise _fail(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
            return backend.value

        assignments = {
            "te": backend_name(VideoPipelineStage.TEXT_ENCODING),
            "diffusion": backend_name(VideoPipelineStage.DENOISING),
            "vae": backend_name(VideoPipelineStage.FRAME_DECODE),
        }
        if (
            backend_name(VideoPipelineStage.LATENT_INITIALIZATION)
            != assignments["diffusion"]
            or backend_name(VideoPipelineStage.VIDEO_ENCODING) != "cpu"
        ):
            raise _fail(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        params_backend = backend_name(VideoPipelineStage.MODEL_LOAD)
        assignment = ",".join(
            f"{module}={assignments[module]}"
            for module in ("diffusion", "te", "vae")
        )
        params_assignment = ",".join(
            f"{module}={params_backend}" for module in ("diffusion", "te", "vae")
        )
        return assignment, params_assignment, stage_plan

    async def generate_video(
        self,
        *,
        executable: Path,
        diffusion_model: Path,
        vae: Path,
        text_encoder: Path,
        prompt: str,
        options: dict[str, Any] | None = None,
        timeout_seconds: int = MAX_TIMEOUT_SECONDS,
        process_priority: str = "normal",
        cpu_threads: int = 1,
        resource_profile: str = "balanced",
        stage_plan: tuple[VideoStagePlan, ...],
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> dict[str, Any]:
        """Generate one AVI video; the caller owns asset storage."""
        if (
            not isinstance(executable, Path)
            or executable.is_symlink()
            or not executable.is_file()
            or not os.access(executable, os.X_OK)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS
            or not isinstance(process_priority, str)
            or process_priority not in {"normal", "low"}
            or not isinstance(resource_profile, str)
            or resource_profile not in {"balanced", "performance", "quiet"}
            or type(cpu_threads) is not int
            or not 1 <= cpu_threads <= 4096
        ):
            raise _fail(RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE)
        model = self._validate_weights(diffusion_model, (".gguf",))
        vae_path = self._validate_weights(vae, (".safetensors", ".gguf"))
        encoder = self._validate_weights(text_encoder, (".safetensors", ".gguf"))
        request = self._validate_options(prompt, {} if options is None else options)
        backend_assignment, params_assignment, resolved_stage_plan = (
            self._stage_backend_assignments(stage_plan)
        )
        planned_cpu_threads = [
            item.cpu_threads
            for item in resolved_stage_plan
            if item.backend is VideoComputeBackend.CPU and item.cpu_threads > 0
        ]
        if planned_cpu_threads:
            cpu_threads = min(cpu_threads, *planned_cpu_threads)
        logger.info(
            "Wan video stage plan: %s",
            "; ".join(
                f"{item.stage.value}={item.backend.value}"
                f"(threads={item.cpu_threads},"
                f"estimate={item.estimated_working_memory_bytes},"
                f"reason={item.reason_code})"
                for item in resolved_stage_plan
            ),
        )
        logger.info(
            "Wan video module placement: backend=%s params_backend=%s",
            backend_assignment,
            params_assignment,
        )
        async with self._lock:
            with tempfile.TemporaryDirectory(prefix="myagent-sdcpp-video-") as temp:
                output = Path(temp) / "generated.avi"
                library_path = str(executable.parent)
                env = {
                    "HOME": temp,
                    "TMPDIR": temp,
                    "PATH": "/usr/bin:/bin",
                    "LANG": "en_US.UTF-8",
                    "DYLD_LIBRARY_PATH": library_path,
                    "LD_LIBRARY_PATH": library_path,
                }
                command = (
                    ["/usr/bin/nice", "-n", "10", str(executable)]
                    if process_priority == "low" else [str(executable)]
                )
                arguments = [
                    *command,
                    "--threads", str(cpu_threads),
                    "--backend", backend_assignment,
                    "--params-backend", params_assignment,
                    "-M", "vid_gen",
                    "--diffusion-model", str(model),
                    "--vae", str(vae_path),
                    "--t5xxl", str(encoder),
                    "-p", request["prompt"],
                    "-W", str(request["width"]),
                    "-H", str(request["height"]),
                    "--video-frames", str(request["num_frames"]),
                    "--steps", str(request["steps"]),
                    "--cfg-scale", str(float(request["cfg_scale"])),
                    "--sampling-method", "euler",
                    "--flow-shift", "3.0",
                    "--fps", str(request["fps"]),
                    "--seed", str(request["seed"]),
                    "-n", request["negative_prompt"] or _WAN_NEGATIVE_PROMPT,
                    "-v",
                    "-o", str(output),
                ]
                try:
                    process = await asyncio.create_subprocess_exec(
                        *arguments,
                        stdin=asyncio.subprocess.DEVNULL,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE,
                        cwd=temp,
                        env=env,
                        start_new_session=True,
                    )
                except OSError as exc:
                    raise _fail(RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE) from exc
                assert process.stdout is not None and process.stderr is not None
                stream_tasks = (
                    asyncio.create_task(_drain_bounded(process.stdout, progress_callback=progress_callback)),
                    asyncio.create_task(_drain_bounded(process.stderr, progress_callback=progress_callback)),
                )
                started_at = time.monotonic()
                try:
                    await asyncio.wait_for(process.wait(), timeout=timeout_seconds)
                except TimeoutError as exc:
                    await self._stop(process)
                    await asyncio.gather(*stream_tasks, return_exceptions=True)
                    logger.warning("Wan video generation exceeded its %ss deadline", timeout_seconds)
                    raise _fail(RuntimeInferenceFailureCode.DEADLINE_EXCEEDED) from exc
                except asyncio.CancelledError:
                    await self._stop(process)
                    await asyncio.gather(*stream_tasks, return_exceptions=True)
                    raise
                stdout_data, stderr_data = await asyncio.gather(*stream_tasks)
                elapsed = time.monotonic() - started_at
                diagnostic_text = (stderr_data + b"\n" + stdout_data).decode(
                    "utf-8", errors="replace"
                )
                diagnostic_categories = tuple(
                    category for category, tokens in {
                        "backend": ("backend",),
                        "device": ("device",),
                        "memory": ("memory", "alloc"),
                        "offload": ("offload", "auto-fit"),
                        "warning": ("warning",),
                        "error": ("error",),
                        "progress": ("step",),
                    }.items()
                    if any(token in diagnostic_text.casefold() for token in tokens)
                )
                logger.info(
                    "Wan video CLI completed elapsed_seconds=%.3f exit_code=%s "
                    "diagnostic_categories=%s",
                    elapsed,
                    process.returncode,
                    ",".join(diagnostic_categories) or "none",
                )
                if process.returncode != 0:
                    raise _fail(RuntimeInferenceFailureCode.EXECUTION_FAILED)
                if progress_callback is not None:
                    progress_callback(95, "output_inspection")
                inspection_started = time.monotonic()
                video, actual = await self._read_video(output, request)
                inspection_elapsed = time.monotonic() - inspection_started
                stage_timings = {
                    stage.value: None for stage in (
                        VideoPipelineStage.MODEL_LOAD,
                        VideoPipelineStage.TEXT_ENCODING,
                        VideoPipelineStage.LATENT_INITIALIZATION,
                        VideoPipelineStage.DENOISING,
                        VideoPipelineStage.FRAME_DECODE,
                        VideoPipelineStage.VIDEO_ENCODING,
                    )
                }
                warnings = [
                    "ACTUAL_BACKEND_UNVERIFIED",
                    "DEVICE_SELECTION_UNVERIFIED",
                    "STAGE_TIMINGS_UNAVAILABLE_MONOLITHIC_CLI",
                    "PEAK_MEMORY_UNAVAILABLE",
                ]
                if actual["visual_content_signal"] != "varied":
                    warnings.append("OUTPUT_NEAR_UNIFORM_VISUAL_SIGNAL")
                diagnostics = {
                    "schema_version": 1,
                    "effective_settings": {
                        "width": request["width"],
                        "height": request["height"],
                        "frame_count": request["num_frames"],
                        "fps": request["fps"],
                        "steps": request["steps"],
                        "cfg_scale": float(request["cfg_scale"]),
                        "seed": request["seed"],
                        "resource_profile": resource_profile,
                        "process_priority": process_priority,
                        "cpu_threads": cpu_threads,
                        "negative_prompt_source": (
                            "adapter_default" if not request["negative_prompt"] else "user"
                        ),
                    },
                    "execution_mode": "single_process_serial_cli",
                    "planned_backend": "cpu",
                    "actual_backend_status": "unverified",
                    "actual_backend": None,
                    "device_selection_status": "unverified",
                    "selected_device": None,
                    "generation_elapsed_seconds": round(elapsed, 6),
                    "output_inspection_elapsed_seconds": round(inspection_elapsed, 6),
                    "stage_timing_status": "unavailable_monolithic_cli",
                    "stage_timings_seconds": stage_timings,
                    "peak_memory_bytes": None,
                    "peak_memory_status": "unavailable",
                    "fallback_reason": None,
                    "post_processing": "none",
                    "output_inspection": {
                        "container": actual["container"],
                        "inspection_level": actual["inspection_level"],
                        "frame_decode_status": actual["frame_decode_status"],
                        "codec": actual["codec"],
                        "decoded_frame_count": actual["decoded_frame_count"],
                        "timestamp_start_seconds": actual["timestamp_start_seconds"],
                        "timestamp_end_seconds": actual["timestamp_end_seconds"],
                        "timestamp_interval_seconds": actual["timestamp_interval_seconds"],
                        "timestamp_monotonic": actual["timestamp_monotonic"],
                        "mean_luma": actual["mean_luma"],
                        "mean_luma_variance": actual["mean_luma_variance"],
                        "mean_red": actual["mean_red"],
                        "mean_green": actual["mean_green"],
                        "mean_blue": actual["mean_blue"],
                        "mean_red_variance": actual["mean_red_variance"],
                        "mean_green_variance": actual["mean_green_variance"],
                        "mean_blue_variance": actual["mean_blue_variance"],
                        "near_uniform_frame_count": actual["near_uniform_frame_count"],
                        "near_uniform_ratio": actual["near_uniform_ratio"],
                        "blank_frame_count": actual["blank_frame_count"],
                        "visual_content_signal": actual["visual_content_signal"],
                    },
                    "warnings": warnings,
                }
                logger.info(
                    "Wan video output inspected frames=%s visual_signal=%s "
                    "near_uniform_ratio=%.3f",
                    actual["decoded_frame_count"],
                    actual["visual_content_signal"],
                    actual["near_uniform_ratio"],
                )
                return {
                    "media_type": "video/x-msvideo",
                    "extension": ".avi",
                    "width": actual["width"],
                    "height": actual["height"],
                    "duration_seconds": (
                        actual["duration_numerator"] / actual["duration_denominator"]
                    ),
                    "fps": actual["fps_numerator"] // actual["fps_denominator"],
                    "frame_count": actual["frame_count"],
                    "diagnostics": diagnostics,
                    "bytes": video,
                }
