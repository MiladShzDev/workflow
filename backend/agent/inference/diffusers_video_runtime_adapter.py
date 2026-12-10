"""Offline CogVideoX video generation through an existing Diffusers environment.

This driver deliberately exposes one fixed pipeline family and one local model
directory. It never resolves a Hub identifier, executes custom pipeline code,
downloads artifacts, or accepts a caller-selected Python module.
"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import stat
import tempfile
from pathlib import Path
from typing import Any

from agent.inference.video_output_inspector import (
    VideoOutputInspectionError,
    inspect_video_output,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)


class DiffusersVideoRuntimeError(RuntimeInferenceError):
    """Stable failure raised by the narrow Diffusers video driver."""


class DiffusersVideoGenerationAdapter:
    """CogVideoX text-to-video adapter for a pre-provisioned local CUDA Runtime."""

    runtime_id = "diffusers"
    source_repository = "huggingface/diffusers"
    runtime_capabilities = ("video_generation",)
    declared_formats = ("safetensors", "diffusers")
    declared_tasks = ("video_generation",)
    supported_formats = ("diffusers",)
    supported_tasks = ("video_generation",)
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
    )
    execution_ready = True
    deferred_reason = None

    MAX_PROMPT_CHARS = 12_000
    MAX_MODEL_FILES = 20_000
    MAX_MODEL_BYTES = 80 * 1024 * 1024 * 1024
    MAX_OUTPUT_BYTES = 256 * 1024 * 1024
    MAX_TIMEOUT_SECONDS = 1800
    _SCRIPT = r"""
import json, os, sys
from pathlib import Path
import torch
from diffusers import CogVideoXPipeline
from diffusers.utils import export_to_video

model_path = Path(sys.argv[1])
output_path = Path(sys.argv[2])
request = json.loads(sys.argv[3])
torch.set_grad_enabled(False)
pipe = CogVideoXPipeline.from_pretrained(
    str(model_path),
    torch_dtype=torch.float16,
    local_files_only=True,
    use_safetensors=True,
)
pipe.to("cuda")
frames = pipe(
    prompt=request["prompt"],
    num_frames=request["num_frames"],
    num_inference_steps=request["num_inference_steps"],
    guidance_scale=request["guidance_scale"],
    num_videos_per_prompt=1,
    generator=torch.Generator(device="cuda").manual_seed(request["seed"]),
).frames[0]
export_to_video(frames, str(output_path), fps=request["fps"])
"""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format in self.supported_formats and task in self.supported_tasks

    @classmethod
    def _validate_model_path(cls, model_path: Path) -> Path:
        if not isinstance(model_path, Path) or model_path.is_symlink():
            raise DiffusersVideoRuntimeError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE
            )
        try:
            resolved = model_path.resolve(strict=True)
            if not resolved.is_dir():
                raise ValueError
            total_bytes = 0
            file_count = 0
            for item in resolved.rglob("*"):
                if item.is_symlink():
                    raise ValueError
                if item.is_file():
                    file_count += 1
                    total_bytes += item.stat().st_size
                    if (
                        file_count > cls.MAX_MODEL_FILES
                        or total_bytes > cls.MAX_MODEL_BYTES
                    ):
                        raise ValueError
            if not (resolved / "model_index.json").is_file():
                raise ValueError
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise DiffusersVideoRuntimeError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE
            ) from exc

    @classmethod
    def _validate_options(cls, prompt: str, options: dict[str, Any]) -> dict[str, Any]:
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or len(prompt) > cls.MAX_PROMPT_CHARS
            or not isinstance(options, dict)
            or set(options) - {
                "num_frames", "num_inference_steps", "guidance_scale", "fps", "seed"
            }
        ):
            raise DiffusersVideoRuntimeError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID
            )
        frames = options.get("num_frames", 49)
        steps = options.get("num_inference_steps", 25)
        guidance = options.get("guidance_scale", 6.0)
        fps = options.get("fps", 8)
        seed = options.get("seed", 0)
        if (
            type(frames) is not int or frames < 9 or frames > 49
            or (frames - 1) % 4 != 0
            or type(steps) is not int or not 1 <= steps <= 50
            or isinstance(guidance, bool) or not isinstance(guidance, (int, float))
            or not 1.0 <= guidance <= 10.0
            or type(fps) is not int or not 1 <= fps <= 16
            or type(seed) is not int or not 0 <= seed <= 2**31 - 1
        ):
            raise DiffusersVideoRuntimeError(
                RuntimeInferenceFailureCode.RESPONSE_INVALID
            )
        return {
            "prompt": prompt.strip(),
            "num_frames": frames,
            "num_inference_steps": steps,
            "guidance_scale": float(guidance),
            "fps": fps,
            "seed": seed,
        }

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise DiffusersVideoRuntimeError(
            RuntimeInferenceFailureCode.TASK_UNSUPPORTED
        )

    async def generate_video(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any] | None = None,
        timeout_seconds: int = 1800,
    ) -> dict[str, Any]:
        """Generate one MP4 from a local CogVideoX T2V model; caller owns asset storage."""
        if (
            not isinstance(executable, Path)
            or executable.is_symlink()
            or not executable.is_file()
            or not os.access(executable, os.X_OK)
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS
        ):
            raise DiffusersVideoRuntimeError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE
            )
        model = self._validate_model_path(model_path)
        request = self._validate_options(
            prompt, options if options is not None else {}
        )
        async with self._lock:
            with tempfile.TemporaryDirectory(prefix="myagent-diffusers-video-") as temp:
                output = Path(temp) / "generated.mp4"
                env = os.environ.copy()
                env.update({
                    "HF_HUB_OFFLINE": "1",
                    "TRANSFORMERS_OFFLINE": "1",
                    "HF_DATASETS_OFFLINE": "1",
                    "PYTHONNOUSERSITE": "1",
                })
                process = await asyncio.create_subprocess_exec(
                    str(executable),
                    "-c",
                    self._SCRIPT,
                    str(model),
                    str(output),
                    json.dumps(request, separators=(",", ":")),
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    env=env,
                    start_new_session=True,
                )
                try:
                    await asyncio.wait_for(
                        process.communicate(), timeout=timeout_seconds
                    )
                except (TimeoutError, asyncio.CancelledError):
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    try:
                        await asyncio.wait_for(process.wait(), timeout=5)
                    except TimeoutError:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        await process.wait()
                    raise
                if process.returncode != 0:
                    raise DiffusersVideoRuntimeError(
                        RuntimeInferenceFailureCode.EXECUTION_FAILED
                    )
                try:
                    info = output.lstat()
                    if (
                        not stat.S_ISREG(info.st_mode)
                        or info.st_size < 16
                        or info.st_size > self.MAX_OUTPUT_BYTES
                    ):
                        raise ValueError
                    with output.open("rb") as stream:
                        header = stream.read(12)
                        if len(header) < 12 or header[4:8] != b"ftyp":
                            raise ValueError
                        stream.seek(0)
                        video_bytes = stream.read(self.MAX_OUTPUT_BYTES + 1)
                    if len(video_bytes) != info.st_size:
                        raise ValueError
                    inspection = inspect_video_output(
                        video_bytes, media_type="video/mp4"
                    )
                    if (
                        inspection["width"] <= 0
                        or inspection["height"] <= 0
                        or inspection["frame_count"] != request["num_frames"]
                        or abs(inspection["fps"] - request["fps"]) > 0.01
                    ):
                        raise ValueError
                except (OSError, ValueError, VideoOutputInspectionError) as exc:
                    raise DiffusersVideoRuntimeError(
                        RuntimeInferenceFailureCode.RESPONSE_INVALID
                    ) from exc
                return {
                    "media_type": inspection["media_type"],
                    "extension": inspection["extension"],
                    "width": inspection["width"],
                    "height": inspection["height"],
                    "duration_seconds": inspection["duration_seconds"],
                    "fps": inspection["fps"],
                    "frame_count": inspection["frame_count"],
                    "inspection": inspection,
                    "bytes": video_bytes,
                }
