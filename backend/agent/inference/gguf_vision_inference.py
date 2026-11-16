"""One-shot local GGUF vision inference through the verified bundled llama-server.

The text-only llama-cli path remains independent. This adapter starts a loopback-only
server for one image request, sends the image as an OpenAI-compatible data URL, and
always terminates the child process. Image bytes remain in memory.
"""
from __future__ import annotations

import asyncio
import base64
import os
import secrets
import socket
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
    def _image_dimensions(image: bytes, media_type: str) -> tuple[int, int] | None:
        if media_type == "image/png":
            if len(image) < 24 or image[12:16] != b"IHDR":
                return None
            return int.from_bytes(image[16:20], "big"), int.from_bytes(image[20:24], "big")
        if media_type == "image/jpeg":
            offset = 2
            frame_markers = {
                0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
            }
            while offset + 4 <= len(image):
                if image[offset] != 0xFF:
                    offset += 1
                    continue
                while offset < len(image) and image[offset] == 0xFF:
                    offset += 1
                if offset >= len(image):
                    break
                marker = image[offset]
                offset += 1
                if marker in {0xD8, 0xD9, 0x01, *range(0xD0, 0xD8)}:
                    continue
                if offset + 2 > len(image):
                    break
                segment_length = int.from_bytes(image[offset:offset + 2], "big")
                if segment_length < 2 or offset + segment_length > len(image):
                    break
                if marker in frame_markers and segment_length >= 7:
                    height = int.from_bytes(image[offset + 3:offset + 5], "big")
                    width = int.from_bytes(image[offset + 5:offset + 7], "big")
                    return width, height
                offset += segment_length
            return None
        if media_type == "image/webp":
            if len(image) < 30:
                return None
            chunk = image[12:16]
            if chunk == b"VP8X":
                width = 1 + int.from_bytes(image[24:27], "little")
                height = 1 + int.from_bytes(image[27:30], "little")
                return width, height
            if chunk == b"VP8 " and image[23:26] == b"\x9d\x01\x2a":
                width = int.from_bytes(image[26:28], "little") & 0x3FFF
                height = int.from_bytes(image[28:30], "little") & 0x3FFF
                return width, height
            if chunk == b"VP8L" and image[20] == 0x2F:
                b1, b2, b3, b4 = image[21:25]
                width = 1 + (b1 | ((b2 & 0x3F) << 8))
                height = 1 + ((b2 >> 6) | (b3 << 2) | ((b4 & 0x0F) << 10))
                return width, height
        return None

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
        dimensions = GGUFVisionInferenceService._image_dimensions(image, media_type)
        if dimensions is None:
            raise GGUFVisionInferenceError("invalid_image_dimensions")
        width, height = dimensions
        if width <= 0 or height <= 0 or width > 8192 or height > 8192 or width * height > 4_194_304:
            raise GGUFVisionInferenceError("image_dimensions_out_of_bounds")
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
        api_key = secrets.token_urlsafe(32)
        base_url = f"http://127.0.0.1:{port}"
        process: asyncio.subprocess.Process | None = None
        try:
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
                    "--api-key", api_key,
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    env={
                        **{key: os.environ[key] for key in ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL") if key in os.environ},
                        "NO_COLOR": "1",
                    },
                )
            except (OSError, ValueError) as exc:
                raise GGUFVisionInferenceError("multimodal_process_start_failed") from exc

            async with httpx.AsyncClient(
                timeout=httpx.Timeout(5.0), trust_env=False,
                headers={"Authorization": f"Bearer {api_key}"},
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
