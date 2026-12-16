"""Offline MediaPipe Tasks CPU text-embedding driver for local TFLite models."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import signal
import subprocess
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class MediaPipeRuntimeError(RuntimeError):
    """A bounded MediaPipe model, environment, or execution failure."""

    code = "MEDIAPIPE_EXECUTION_FAILED"


class MediaPipeManagedInferenceAdapter:
    """Run MediaPipe TextEmbedder on macOS arm64 CPU."""

    runtime_id = "mediapipe"
    source_repository = "google-ai-edge/mediapipe"
    runtime_capabilities = ("mediapipe-text-embeddings", "tflite", "cpu")
    supported_formats = ("tflite",)
    supported_tasks = ("embeddings",)
    declared_formats = ("tflite",)
    declared_tasks = (
        "vision",
        "object_detection",
        "pose_estimation",
        "audio_classification",
        "embeddings",
    )
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    execution_ready = True

    _MAX_PROMPT_CHARS = 32_000
    _MAX_RESULT_BYTES = 1024 * 1024
    _MAX_MODEL_BYTES = 4 * 1024 * 1024 * 1024
    _MAX_EMBEDDING_DIMENSION = 16_384
    _SCRIPT = (
        "import json,math,sys\n"
        "import mediapipe as mp\n"
        "model_path,prompt=sys.argv[1:3]\n"
        "BaseOptions=mp.tasks.BaseOptions\n"
        "TextEmbedder=mp.tasks.text.TextEmbedder\n"
        "TextEmbedderOptions=mp.tasks.text.TextEmbedderOptions\n"
        "options=TextEmbedderOptions("
        "base_options=BaseOptions(model_asset_path=model_path,"
        "delegate=BaseOptions.Delegate.CPU),"
        "l2_normalize=False,quantize=False)\n"
        "with TextEmbedder.create_from_options(options) as embedder:\n"
        " result=embedder.embed(prompt)\n"
        " if not result.embeddings: "
        "raise ValueError('mediapipe_embedding_missing')\n"
        " vector=result.embeddings[0].float_embedding\n"
        " if vector is None: "
        "raise ValueError('mediapipe_float_embedding_missing')\n"
        " embedding=[float(value) for value in vector]\n"
        " if not embedding or len(embedding)>16384 or "
        "not all(math.isfinite(value) for value in embedding): "
        "raise ValueError('mediapipe_embedding_invalid')\n"
        " print(json.dumps({'embedding':embedding},allow_nan=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,mediapipe as mp\n"
        "print(json.dumps({'system':platform.system(),"
        "'machine':platform.machine(),"
        "'mediapipe':getattr(mp,'__version__','unknown'),"
        "'text_embedder':hasattr(mp.tasks.text,'TextEmbedder'),"
        "'cpu_delegate':hasattr(mp.tasks.BaseOptions.Delegate,'CPU')}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "tflite" and task == "embeddings"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "darwin"
            and platform.machine().lower() in {"arm64", "aarch64"}
        )

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise MediaPipeRuntimeError("mediapipe_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise MediaPipeRuntimeError(
                    "mediapipe_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise MediaPipeRuntimeError(
                "mediapipe_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_file(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise MediaPipeRuntimeError("mediapipe_model_path_invalid")
        try:
            selected = model_path.resolve(strict=True)
            if selected.is_file() and selected.suffix == ".tflite":
                model = selected
            elif selected.is_dir():
                model = selected / "model.tflite"
            else:
                raise MediaPipeRuntimeError("mediapipe_model_path_invalid")
            if (
                model.is_symlink()
                or not model.is_file()
                or model.stat().st_size < 8
                or model.stat().st_size > cls._MAX_MODEL_BYTES
            ):
                raise MediaPipeRuntimeError("mediapipe_model_artifact_invalid")
            with model.open("rb") as stream:
                stream.seek(4)
                if stream.read(4) != b"TFL3":
                    raise MediaPipeRuntimeError("mediapipe_model_artifact_invalid")
            return model.resolve()
        except MediaPipeRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise MediaPipeRuntimeError(
                "mediapipe_model_artifact_invalid"
            ) from exc

    @staticmethod
    def _environment(executable: Path) -> dict[str, str]:
        return {
            "PATH": str(executable.parent) + os.pathsep + "/usr/bin:/bin",
            "HOME": str(Path.home()),
            "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "TOKENIZERS_PARALLELISM": "false",
        }

    @staticmethod
    async def _terminate(process: asyncio.subprocess.Process) -> None:
        if process.returncode is not None:
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            await asyncio.wait_for(process.wait(), timeout=2.0)
        except TimeoutError:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await process.wait()

    async def _run(
        self, argv: list[str], *, executable: Path, timeout_seconds: float
    ) -> bytes:
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                cwd=str(executable.parent),
                env=self._environment(executable),
                start_new_session=True,
            )
            deadline = asyncio.get_running_loop().time() + timeout_seconds
            chunks: list[bytes] = []
            total = 0
            while True:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError
                chunk = await asyncio.wait_for(
                    process.stdout.read(64 * 1024), timeout=remaining
                )
                if not chunk:
                    break
                total += len(chunk)
                if total > self._MAX_RESULT_BYTES:
                    await self._terminate(process)
                    raise MediaPipeRuntimeError("mediapipe_response_too_large")
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise MediaPipeRuntimeError("mediapipe_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise MediaPipeRuntimeError("mediapipe_timeout_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except MediaPipeRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise MediaPipeRuntimeError("mediapipe_process_start_failed") from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        if not self._host_supported():
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED"
            )
        try:
            interpreter = self._interpreter(executable)
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=executable,
                timeout_seconds=15,
            )
            result = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(result, dict)
                and result.get("system") == "Darwin"
                and result.get("machine") in {"arm64", "aarch64"}
                and isinstance(result.get("mediapipe"), str)
                and result.get("text_embedder") is True
                and result.get("cpu_delegate") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "MEDIAPIPE_ENVIRONMENT_READY"
                if healthy
                else "MEDIAPIPE_IMPORT_PROBE_FAILED",
            )
        except (MediaPipeRuntimeError, UnicodeError, json.JSONDecodeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "MEDIAPIPE_HEALTH_PROBE_FAILED"
            )

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        async with self._semaphore:
            if not self._host_supported():
                raise MediaPipeRuntimeError("mediapipe_host_unsupported")
            interpreter = self._interpreter(executable)
            model = self._model_file(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise MediaPipeRuntimeError("mediapipe_prompt_invalid")
            if not isinstance(options, dict) or set(options) - {
                "max_tokens", "threads", "gpu_layers", "context_size",
                "timeout_seconds",
            }:
                raise MediaPipeRuntimeError("mediapipe_options_invalid")
            # The shared text-generation request envelope has no MediaPipe
            # equivalents for token, context or thread controls. Accept only
            # its defaults rather than silently implying those controls apply.
            fixed_defaults = {
                "max_tokens": 512,
                "threads": 4,
                "context_size": 4096,
                "gpu_layers": 0,
            }
            if any(
                type(options.get(name, expected)) is not int
                or options.get(name, expected) != expected
                for name, expected in fixed_defaults.items()
            ):
                raise MediaPipeRuntimeError("mediapipe_generation_options_unsupported")
            timeout = options.get("timeout_seconds", 300.0)
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise MediaPipeRuntimeError("mediapipe_timeout_invalid")
            raw = await self._run(
                [str(interpreter), "-c", self._SCRIPT, str(model), prompt],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise MediaPipeRuntimeError("mediapipe_response_invalid") from exc
            embedding = result.get("embedding") if isinstance(result, dict) else None
            if (
                not isinstance(embedding, list)
                or not 1 <= len(embedding) <= self._MAX_EMBEDDING_DIMENSION
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in embedding
                )
            ):
                raise MediaPipeRuntimeError("mediapipe_response_invalid")
            return {
                "embedding": [float(value) for value in embedding],
                "runtime_id": self.runtime_id,
            }
