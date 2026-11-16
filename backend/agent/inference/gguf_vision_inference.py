"""One-shot local GGUF vision inference through the verified bundled llama-server.

The text-only llama-cli path remains independent. This adapter starts a loopback-only
server for one image request, sends the image as an OpenAI-compatible data URL, and
always terminates the child process and removes its temporary image file.
"""
from __future__ import annotations

import asyncio
import base64
import os
import socket
import tempfile
from pathlib import Path
from typing import Any

import httpx

from agent.inference.gguf_artifacts import is_auxiliary_gguf_artifact
from agent.inference.gguf_inference import GGUFInferenceError, GGUFInferenceService


_MAX_IMAGE_BYTES = 4 * 1024 * 1024
_MAX_PROJECTOR_BYTES = 16 * 1024**3
_MAX_PROMPT_CHARS = 100_000
_MAX_OUTPUT_CHARS = 2_000_000
_SUPPORTED_IMAGES = {
    "image/jpeg": (".jpg",),
    "image/png": (".png",),
    "image/webp": (".webp",),
}


class GGUFVisionInferenceError(RuntimeError):
    """A local GGUF image request could not be completed safely."""


class GGUFVisionInferenceService:
    def __init__(
        self,
        executable_path: str | Path | None,
        *,
        startup_timeout_seconds: float = 30.0,
        generation_timeout_seconds: float = 600.0,
    ):
        if not 1 <= startup_timeout_seconds <= 120:
            raise ValueError("invalid_vision_startup_timeout")
        if not 1 <= generation_timeout_seconds <= 1800:
            raise ValueError("invalid_vision_generation_timeout")
        self._executable_path = executable_path
        self._startup_timeout = startup_timeout_seconds
        self._generation_timeout = generation_timeout_seconds

    @staticmethod
    def _validate_image(image: Any, media_type: Any) -> tuple[bytes, str]:
        if not isinstance(image, bytes) or not 1 <= len(image) <= _MAX_IMAGE_BYTES:
            raise GGUFVisionInferenceError("invalid_image_size")
        if not isinstance(media_type, str) or media_type not in _SUPPORTED_IMAGES:
            raise GGUFVisionInferenceError("unsupported_image_media_type")
        valid = (
            media_type == "image/jpeg" and image.startswith(b"\xff\xd8\xff")
            or media_type == "image/png" and image.startswith(b"\x89PNG\r\n\x1a\n")
            or media_type == "image/webp" and image.startswith(b"RIFF") and image[8:12] == b"WEBP"
        )
        if not valid:
            raise GGUFVisionInferenceError("image_content_type_mismatch")
        return image, media_type

    @staticmethod
    def _resolve_projector(model: Path) -> tuple[Path, int]:
        try:
            candidates = [
                item for item in model.parent.iterdir()
                if item.suffix.lower() == ".gguf" and is_auxiliary_gguf_artifact(item.name)
            ]
        except OSError as exc:
            raise GGUFVisionInferenceError("mmproj_inventory_unavailable") from exc
        if not candidates:
            raise GGUFVisionInferenceError("mmproj_not_found")
        if len(candidates) != 1:
            raise GGUFVisionInferenceError("mmproj_ambiguous")
        candidate = candidates[0]
        if candidate.is_symlink():
            raise GGUFVisionInferenceError("mmproj_path_unsafe")
        try:
            resolved = candidate.resolve(strict=True)
            stat = resolved.stat()
        except (OSError, RuntimeError, ValueError) as exc:
            raise GGUFVisionInferenceError("mmproj_unavailable") from exc
        if (
            not resolved.is_file()
            or resolved.parent != model.parent
            or not os.access(resolved, os.R_OK)
            or stat.st_size <= 0
            or stat.st_size > _MAX_PROJECTOR_BYTES
        ):
            raise GGUFVisionInferenceError("mmproj_invalid")
        return resolved, stat.st_size

    @staticmethod
    def _free_loopback_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    async def generate(
        self,
        *,
        model_path: Any,
        prompt: Any,
        image: Any,
        image_media_type: Any,
        max_tokens: Any = 512,
        threads: Any = 4,
        gpu_layers: Any = 0,
        context_size: Any = 4096,
    ) -> dict[str, Any]:
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > _MAX_PROMPT_CHARS or "\x00" in prompt:
            raise GGUFVisionInferenceError("invalid_prompt")
        image_bytes, media_type = self._validate_image(image, image_media_type)
        try:
            model, model_size = GGUFInferenceService._validate_model_path(model_path)
        except GGUFInferenceError as exc:
            raise GGUFVisionInferenceError(str(exc)) from exc
        projector, projector_size = self._resolve_projector(model)

        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= 2048:
            raise GGUFVisionInferenceError("invalid_max_tokens")
        if isinstance(threads, bool) or not isinstance(threads, int) or not 1 <= threads <= 64:
            raise GGUFVisionInferenceError("invalid_threads")
        if isinstance(gpu_layers, bool) or not isinstance(gpu_layers, int) or not 0 <= gpu_layers <= 999:
            raise GGUFVisionInferenceError("invalid_gpu_layers")
        if isinstance(context_size, bool) or not isinstance(context_size, int) or not 512 <= context_size <= 32768:
            raise GGUFVisionInferenceError("invalid_context_size")

        raw_executable = self._executable_path
        if not isinstance(raw_executable, (str, Path)) or not str(raw_executable).strip():
            raise GGUFVisionInferenceError("multimodal_runtime_not_available")
        executable = Path(raw_executable)
        if executable.is_symlink():
            raise GGUFVisionInferenceError("multimodal_runtime_not_available")
        try:
            executable = executable.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise GGUFVisionInferenceError("multimodal_runtime_not_available") from exc
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise GGUFVisionInferenceError("multimodal_runtime_not_available")

        port = self._free_loopback_port()
        base_url = f"http://127.0.0.1:{port}"
        temporary_image: Path | None = None
        process: asyncio.subprocess.Process | None = None
        try:
            fd, image_name = tempfile.mkstemp(prefix="myagent-vision-", suffix=_SUPPORTED_IMAGES[media_type][0])
            temporary_image = Path(image_name)
            try:
                if os.name == "posix":
                    os.fchmod(fd, 0o600)
                with os.fdopen(fd, "wb") as handle:
                    handle.write(image_bytes)
                    handle.flush()
                    os.fsync(handle.fileno())
            except Exception:
                temporary_image.unlink(missing_ok=True)
                raise

            try:
                process = await asyncio.create_subprocess_exec(
                    str(executable),
                    "--model", str(model),
                    "--mmproj", str(projector),
                    "--host", "127.0.0.1",
                    "--port", str(port),
                    "--ctx-size", str(context_size),
                    "--threads", str(threads),
                    "--n-gpu-layers", str(gpu_layers),
                    "--parallel", "1",
                    "--jinja",
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    env={**os.environ, "NO_COLOR": "1"},
                )
            except (OSError, ValueError) as exc:
                raise GGUFVisionInferenceError("multimodal_process_start_failed") from exc

            async with httpx.AsyncClient(
                timeout=httpx.Timeout(5.0), trust_env=False
            ) as client:
                deadline = asyncio.get_running_loop().time() + self._startup_timeout
                while asyncio.get_running_loop().time() < deadline:
                    if process.returncode is not None:
                        raise GGUFVisionInferenceError("multimodal_server_start_failed")
                    try:
                        health = await client.get(f"{base_url}/health")
                        if health.status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    await asyncio.sleep(0.25)
                else:
                    raise GGUFVisionInferenceError("multimodal_server_start_timeout")

                data_url = f"data:{media_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
                try:
                    response = await client.post(
                        f"{base_url}/v1/chat/completions",
                        json={
                            "messages": [{
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt.strip()},
                                    {"type": "image_url", "image_url": {"url": data_url}},
                                ],
                            }],
                            "max_tokens": max_tokens,
                            "stream": False,
                        },
                        timeout=httpx.Timeout(self._generation_timeout),
                    )
                    response.raise_for_status()
                    payload = response.json()
                except httpx.TimeoutException as exc:
                    raise GGUFVisionInferenceError("inference_timeout") from exc
                except (httpx.HTTPError, ValueError) as exc:
                    raise GGUFVisionInferenceError("multimodal_inference_failed") from exc

            choices = payload.get("choices") if isinstance(payload, dict) else None
            message = choices[0].get("message") if isinstance(choices, list) and choices else None
            output = message.get("content") if isinstance(message, dict) else None
            if isinstance(output, list):
                output = "".join(
                    part.get("text", "") for part in output
                    if isinstance(part, dict) and isinstance(part.get("text"), str)
                )
            if not isinstance(output, str) or not output.strip():
                raise GGUFVisionInferenceError("empty_model_response")
            output = output.strip()[:_MAX_OUTPUT_CHARS]
            return {
                "status": "completed",
                "model_id": model.name,
                "model_path": str(model),
                "mmproj_path": str(projector),
                "model_size_bytes": model_size,
                "mmproj_size_bytes": projector_size,
                "response": output,
                "generation_enabled": True,
                "model_loaded": True,
                "runtime_id": "llama.cpp-server-mtmd",
                "runtime_acquisition_enabled": False,
                "max_tokens": max_tokens,
                "inference_settings": {
                    "threads": threads,
                    "gpu_layers": gpu_layers,
                    "context_size": context_size,
                },
            }
        except asyncio.CancelledError:
            raise
        finally:
            if process is not None and process.returncode is None:
                try:
                    process.terminate()
                    await asyncio.wait_for(process.wait(), timeout=5)
                except (ProcessLookupError, asyncio.TimeoutError):
                    if process.returncode is None:
                        process.kill()
                        await process.wait()
            if temporary_image is not None:
                temporary_image.unlink(missing_ok=True)
