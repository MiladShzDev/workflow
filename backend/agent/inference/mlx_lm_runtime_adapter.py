"""Isolated Apple-Silicon MLX-LM text-generation driver."""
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


class MlxLmRuntimeError(RuntimeError):
    code = "MLX_LM_EXECUTION_FAILED"


class MlxLmManagedRuntimeInferenceAdapter:
    """Run MLX-LM only inside an app-managed Python venv on Apple Silicon."""

    runtime_id = "mlx-lm"
    source_repository = "ml-explore/mlx-lm"
    runtime_capabilities = ("mlx-lm-text-generation", "apple-silicon-metal")
    supported_formats = ("mlx",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "metal"),)
    execution_ready = True
    _MAX_PROMPT_CHARS = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _SCRIPT = (
        "import json,sys\n"
        "from mlx_lm import load, generate\n"
        "model, tokenizer = load(sys.argv[1])\n"
        "text = generate(model, tokenizer, prompt=sys.argv[2], "
        "max_tokens=int(sys.argv[3]), temp=float(sys.argv[4]), "
        "top_p=float(sys.argv[5]), verbose=False)\n"
        "print(json.dumps({'text': text}, ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,mlx,mlx_lm\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'mlx':getattr(mlx,'__version__','unknown'),"
        "'mlx_lm':getattr(mlx_lm,'__version__','unknown')}))"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "mlx" and task == "text_generation"

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (not isinstance(executable, Path) or not executable.is_absolute()
                or executable.is_symlink() or executable.name not in {"python", "python3"}
                or os.name == "nt"):
            raise MlxLmRuntimeError("mlx_lm_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if not resolved.is_file() or not os.access(resolved, os.X_OK) or config.is_symlink() or not config.is_file():
                raise MlxLmRuntimeError("mlx_lm_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise MlxLmRuntimeError("mlx_lm_isolated_interpreter_required") from exc

    @staticmethod
    def _model_directory(model_path: Path) -> Path:
        if not isinstance(model_path, Path) or not model_path.is_absolute() or model_path.is_symlink():
            raise MlxLmRuntimeError("mlx_lm_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir() or not any(model.iterdir()):
                raise MlxLmRuntimeError("mlx_lm_model_path_invalid")
            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= 100_000:
                    raise MlxLmRuntimeError("mlx_lm_model_file_limit_exceeded")
                if item.is_symlink():
                    raise MlxLmRuntimeError("mlx_lm_model_symlink_rejected")
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > MlxLmManagedRuntimeInferenceAdapter._MAX_MODEL_BYTES:
                        raise MlxLmRuntimeError("mlx_lm_model_size_limit_exceeded")
            return model
        except MlxLmRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise MlxLmRuntimeError("mlx_lm_model_path_invalid") from exc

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
            "HF_DATASETS_OFFLINE": "1",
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

    async def _run(self, argv: list[str], *, executable: Path, timeout_seconds: float) -> bytes:
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=str(executable.parent),
                env=self._environment(executable), start_new_session=True,
            )
            loop = asyncio.get_running_loop()
            deadline = loop.time() + timeout_seconds
            chunks: list[bytes] = []
            total = 0
            while True:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise TimeoutError
                chunk = await asyncio.wait_for(process.stdout.read(64 * 1024), timeout=remaining)
                if not chunk:
                    break
                total += len(chunk)
                if total > self._MAX_RESULT_BYTES:
                    await self._terminate(process)
                    raise MlxLmRuntimeError("mlx_lm_output_limit_exceeded")
                chunks.append(chunk)
            remaining = deadline - loop.time()
            if remaining <= 0 or await asyncio.wait_for(process.wait(), timeout=remaining) != 0:
                raise MlxLmRuntimeError("mlx_lm_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise MlxLmRuntimeError("mlx_lm_deadline_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except MlxLmRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise MlxLmRuntimeError("mlx_lm_process_start_failed") from exc

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE")
        try:
            interpreter = self._interpreter(executable)
            if platform.system() != "Darwin" or platform.machine() not in {"arm64", "aarch64"}:
                return RuntimeInferenceHealth(self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED")
            raw = await self._run([str(interpreter), "-c", self._HEALTH_SCRIPT],
                                  executable=executable, timeout_seconds=10)
            result = json.loads(raw.decode("utf-8"))
            healthy = (isinstance(result, dict) and result.get("system") == "Darwin"
                       and result.get("machine") in {"arm64", "aarch64"}
                       and isinstance(result.get("mlx"), str)
                       and isinstance(result.get("mlx_lm"), str))
            return RuntimeInferenceHealth(
                self.runtime_id, healthy, healthy,
                "MLX_LM_ENVIRONMENT_READY" if healthy else "MLX_LM_IMPORT_PROBE_FAILED",
            )
        except (MlxLmRuntimeError, UnicodeError, json.JSONDecodeError):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "MLX_LM_HEALTH_PROBE_FAILED")

    async def generate(self, *, executable: Path, model_path: Path,
                       prompt: str, options: dict[str, Any]) -> dict[str, Any]:
        async with self._semaphore:
            return await self._generate_unlocked(
                executable=executable, model_path=model_path,
                prompt=prompt, options=options,
            )

    async def _generate_unlocked(self, *, executable: Path, model_path: Path,
                                 prompt: str, options: dict[str, Any]) -> dict[str, Any]:
        interpreter = self._interpreter(executable)
        model = self._model_directory(model_path)
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > self._MAX_PROMPT_CHARS:
            raise MlxLmRuntimeError("mlx_lm_prompt_invalid")
        if not isinstance(options, dict) or set(options) - {"max_tokens", "temperature", "top_p", "timeout_seconds"}:
            raise MlxLmRuntimeError("mlx_lm_options_invalid")
        max_tokens = options.get("max_tokens", 512)
        temperature = options.get("temperature", 0.0)
        top_p = options.get("top_p", 1.0)
        timeout = options.get("timeout_seconds", 600.0)
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= 8192:
            raise MlxLmRuntimeError("mlx_lm_max_tokens_invalid")
        if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(temperature) or not 0 <= temperature <= 2:
            raise MlxLmRuntimeError("mlx_lm_temperature_invalid")
        if isinstance(top_p, bool) or not isinstance(top_p, (int, float)) or not math.isfinite(top_p) or not 0 < top_p <= 1:
            raise MlxLmRuntimeError("mlx_lm_top_p_invalid")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 1800:
            raise MlxLmRuntimeError("mlx_lm_deadline_invalid")
        raw = await self._run(
            [str(interpreter), "-c", self._SCRIPT, str(model), prompt,
             str(max_tokens), str(float(temperature)), str(float(top_p))],
            executable=executable, timeout_seconds=float(timeout),
        )
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise MlxLmRuntimeError("mlx_lm_response_invalid") from exc
        if not isinstance(result, dict) or not isinstance(result.get("text"), str):
            raise MlxLmRuntimeError("mlx_lm_response_invalid")
        return {"text": result["text"], "runtime_id": self.runtime_id}
