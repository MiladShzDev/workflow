"""Fixed built-in-node ComfyUI text-to-image driver.

This adapter never accepts or loads a caller workflow and never imports external
custom nodes. It executes a fixed sequence of ComfyUI core nodes against one
local safetensors checkpoint in an isolated child process.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import signal
import stat
import struct
import tempfile
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceError,
    RuntimeInferenceFailureCode,
    RuntimeInferenceHostTarget,
)


class ComfyUIRuntimeError(RuntimeInferenceError):
    """Stable failure raised by the restricted ComfyUI driver."""


class ComfyUIManagedInferenceAdapter:
    """ComfyUI core-node text-to-image on Linux x86_64 CUDA only."""

    runtime_id = "comfyui"
    source_repository = "Comfy-Org/ComfyUI"
    runtime_capabilities = ("text-to-image", "builtin-nodes-only", "safetensors", "cuda")
    declared_formats = ("safetensors", "diffusers")
    declared_tasks = ("text_to_image", "image_to_image", "video_generation")
    supported_formats = ("safetensors",)
    supported_tasks = ("text_to_image",)
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
    )
    execution_ready = True
    deferred_reason = None

    MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    MAX_OUTPUT_BYTES = 32 * 1024 * 1024
    MAX_PROMPT_CHARS = 12_000
    MAX_TIMEOUT_SECONDS = 1800
    _SCRIPT = r"""
import json, os, sys
from pathlib import Path

comfy_root, model_path, output_path, request_json, temp_root = sys.argv[1:6]
sys.path.insert(0, comfy_root)
sys.argv = [
    str(Path(comfy_root) / "main.py"),
    "--base-directory", temp_root,
    "--disable-all-custom-nodes",
    "--offline",
    "--disable-auto-launch",
]
import torch
import folder_paths
# Restrict checkpoint discovery to the one caller-selected, prevalidated
# safetensors directory. No pickle-based checkpoint extensions are admitted.
folder_paths.folder_names_and_paths["checkpoints"] = (
    [str(Path(model_path).parent)], {".safetensors"}
)
import nodes

request = json.loads(request_json)
torch.set_grad_enabled(False)
if not torch.cuda.is_available():
    raise RuntimeError("comfyui_cuda_unavailable")
if Path(model_path).name not in folder_paths.get_filename_list("checkpoints"):
    raise RuntimeError("comfyui_checkpoint_not_found")

with torch.inference_mode():
    model, clip, vae = nodes.CheckpointLoaderSimple().load_checkpoint(
        Path(model_path).name
    )
    positive = nodes.CLIPTextEncode().encode(clip, request["prompt"])[0]
    negative = nodes.CLIPTextEncode().encode(clip, request["negative_prompt"])[0]
    latent = nodes.EmptyLatentImage().generate(
        request["width"], request["height"], 1
    )[0]
    sampled = nodes.KSampler().sample(
        model, request["seed"], request["steps"], request["cfg"],
        "euler", "normal", positive, negative, latent, 1.0
    )[0]
    image = nodes.VAEDecode().decode(vae, sampled)[0][0]
    image = image.detach().float().clamp(0.0, 1.0).cpu().numpy()

from PIL import Image
import numpy as np
array = np.asarray(image * 255.0, dtype=np.uint8)
if array.ndim != 3 or array.shape[2] != 3:
    raise RuntimeError("comfyui_image_shape_invalid")
Image.fromarray(array, mode="RGB").save(output_path, format="PNG", optimize=False)
"""

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "safetensors" and task == "text_to_image"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
        )

    @classmethod
    def _runtime_root(cls, executable: Path) -> tuple[Path, Path]:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE)
        try:
            interpreter = executable.resolve(strict=True)
            venv = executable.parent.parent
            config = venv / "pyvenv.cfg"
            source_root = venv.parent
            root = source_root.resolve(strict=True)
            if (
                source_root.is_symlink()
                or not source_root.is_dir()
                or not interpreter.is_file()
                or not os.access(interpreter, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
                or root.is_symlink()
                or any(
                    (root / name).is_symlink() or not (root / name).exists()
                    for name in ("main.py", "nodes.py", "comfy")
                )
                or not (root / "comfy").is_dir()
            ):
                raise ValueError
            return interpreter, root
        except (OSError, RuntimeError, ValueError) as exc:
            raise ComfyUIRuntimeError(
                RuntimeInferenceFailureCode.RUNTIME_UNAVAILABLE
            ) from exc

    @classmethod
    def _model_file(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
            or model_path.suffix != ".safetensors"
        ):
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.MODEL_UNAVAILABLE)
        try:
            resolved = model_path.resolve(strict=True)
            macos_var_alias = (
                platform.system() == "Darwin"
                and Path("/var").is_symlink()
                and Path("/var").resolve(strict=True) == Path("/private/var")
            )
            if any(
                parent.is_symlink()
                and not (macos_var_alias and parent == Path("/var"))
                for parent in model_path.parents
            ):
                raise ValueError
            info = model_path.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or not resolved.is_file()
                or info.st_size < 1024
                or info.st_size > cls.MAX_MODEL_BYTES
            ):
                raise ValueError
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise ComfyUIRuntimeError(
                RuntimeInferenceFailureCode.MODEL_UNAVAILABLE
            ) from exc

    @classmethod
    def _request(cls, prompt: str, options: dict[str, Any]) -> dict[str, Any]:
        allowed = {"width", "height", "steps", "cfg", "seed", "negative_prompt"}
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or len(prompt) > cls.MAX_PROMPT_CHARS
            or not isinstance(options, dict)
            or set(options) - allowed
        ):
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        width, height = options.get("width", 512), options.get("height", 512)
        steps, cfg, seed = (
            options.get("steps", 20), options.get("cfg", 7.0),
            options.get("seed", 0),
        )
        negative = options.get("negative_prompt", "")
        if (
            type(width) is not int or not 256 <= width <= 1024 or width % 8
            or type(height) is not int or not 256 <= height <= 1024 or height % 8
            or width * height > 1_048_576
            or type(steps) is not int or not 1 <= steps <= 50
            or isinstance(cfg, bool) or not isinstance(cfg, (int, float))
            or not math.isfinite(float(cfg)) or not 1.0 <= cfg <= 20.0
            or type(seed) is not int or not 0 <= seed <= 2**32 - 1
            or not isinstance(negative, str) or len(negative) > 4000
        ):
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        return {
            "prompt": prompt.strip(), "negative_prompt": negative,
            "width": width, "height": height, "steps": steps,
            "cfg": float(cfg), "seed": seed,
        }

    async def generate(
        self, *, executable: Path, model_path: Path, prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)

    async def generate_image(
        self, *, executable: Path, model_path: Path, prompt: str,
        options: dict[str, Any] | None = None, timeout_seconds: int = 1200,
    ) -> dict[str, Any]:
        if not self._host_supported():
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED)
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS:
            raise ComfyUIRuntimeError(RuntimeInferenceFailureCode.RESPONSE_INVALID)
        interpreter, root = self._runtime_root(executable)
        model = self._model_file(model_path)
        request = self._request(prompt, options if options is not None else {})
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=1)
        except TimeoutError as exc:
            raise ComfyUIRuntimeError(
                RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED
            ) from exc
        try:
            with tempfile.TemporaryDirectory(prefix="myagent-comfyui-") as temp:
                temp_root = Path(temp)
                output = temp_root / "result.png"
                env = {
                    key: value for key, value in os.environ.items()
                    if key in {"PATH", "HOME", "USER", "TMPDIR", "TEMP", "TMP",
                               "SYSTEMROOT", "WINDIR", "CUDA_VISIBLE_DEVICES"}
                    and isinstance(value, str)
                }
                env.update({
                    "PYTHONNOUSERSITE": "1",
                    "HF_HUB_OFFLINE": "1",
                    "HF_DATASETS_OFFLINE": "1",
                    "TRANSFORMERS_OFFLINE": "1",
                })
                process = await asyncio.create_subprocess_exec(
                    str(interpreter), "-I", "-c", self._SCRIPT,
                    str(root), str(model), str(output),
                    json.dumps(request, separators=(",", ":")), str(temp_root),
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    env=env, cwd=str(root), start_new_session=True,
                )
                try:
                    await asyncio.wait_for(process.wait(), timeout=timeout_seconds)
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
                    raise ComfyUIRuntimeError(
                        RuntimeInferenceFailureCode.EXECUTION_FAILED
                    )
                try:
                    info = output.lstat()
                    if not stat.S_ISREG(info.st_mode) or not 24 <= info.st_size <= self.MAX_OUTPUT_BYTES:
                        raise ValueError
                    data = output.read_bytes()
                    if (
                        len(data) != info.st_size
                        or data[:8] != b"\x89PNG\r\n\x1a\n"
                        or data[12:16] != b"IHDR"
                    ):
                        raise ValueError
                    width, height = struct.unpack(">II", data[16:24])
                    if (
                        width != request["width"] or height != request["height"]
                    ):
                        raise ValueError
                except (OSError, ValueError, struct.error) as exc:
                    raise ComfyUIRuntimeError(
                        RuntimeInferenceFailureCode.RESPONSE_INVALID
                    ) from exc
                return {
                    "media_type": "image/png", "extension": ".png",
                    "width": width, "height": height, "bytes": data,
                }
        finally:
            self._semaphore.release()
