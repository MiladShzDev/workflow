"""Isolated, precompiled-model MLC-LLM text-generation driver."""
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


class MlcLlmRuntimeError(RuntimeError):
    code = "MLC_LLM_EXECUTION_FAILED"


class MlcLlmManagedRuntimeInferenceAdapter:
    """Run MLC-LLM from an app-managed venv with an existing CPU model library."""

    runtime_id = "mlc-llm"
    source_repository = "mlc-ai/mlc-llm"
    runtime_capabilities = ("mlc-llm-text-generation", "mlc-precompiled-cpu")
    supported_formats = ("mlc",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True
    _MAX_PROMPT_CHARS = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _SCRIPT = (
        "import json,sys\n"
        "from mlc_llm import MLCEngine\n"
        "model,model_lib,prompt=sys.argv[1:4]\n"
        "max_tokens=int(sys.argv[4]); temperature=float(sys.argv[5]); top_p=float(sys.argv[6])\n"
        "engine=MLCEngine(model,model_lib=model_lib,device='cpu',mode='interactive')\n"
        "try:\n"
        " response=engine.chat.completions.create("
        "messages=[{'role':'user','content':prompt}],model=model,stream=False,"
        "max_tokens=max_tokens,temperature=temperature,top_p=top_p)\n"
        " text=response.choices[0].message.content\n"
        " print(json.dumps({'text':text},ensure_ascii=False))\n"
        "finally:\n"
        " engine.terminate()\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,mlc_llm\n"
        "from mlc_llm import MLCEngine\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'version':getattr(mlc_llm,'__version__','unknown'),"
        "'engine':callable(MLCEngine)}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "mlc" and task == "text_generation"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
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
            raise MlcLlmRuntimeError("mlc_llm_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise MlcLlmRuntimeError("mlc_llm_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise MlcLlmRuntimeError(
                "mlc_llm_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_artifacts(cls, model_path: Path) -> tuple[Path, Path]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise MlcLlmRuntimeError("mlc_llm_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise MlcLlmRuntimeError("mlc_llm_model_path_invalid")
            config = model / "mlc-chat-config.json"
            if config.is_symlink() or not config.is_file():
                raise MlcLlmRuntimeError("mlc_llm_model_artifacts_invalid")
            if config.stat().st_size > cls._MAX_CONFIG_BYTES:
                raise MlcLlmRuntimeError("mlc_llm_model_artifacts_invalid")
            metadata = json.loads(config.read_text(encoding="utf-8"))
            if not isinstance(metadata, dict):
                raise MlcLlmRuntimeError("mlc_llm_model_artifacts_invalid")

            libraries: list[Path] = []
            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= 100_000:
                    raise MlcLlmRuntimeError("mlc_llm_model_file_limit_exceeded")
                if item.is_symlink():
                    raise MlcLlmRuntimeError("mlc_llm_model_symlink_rejected")
                if not item.is_file():
                    continue
                total_bytes += item.stat().st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise MlcLlmRuntimeError("mlc_llm_model_size_limit_exceeded")
                if item.parent == model and item.suffix == ".so":
                    libraries.append(item)
            if len(libraries) != 1:
                raise MlcLlmRuntimeError("mlc_llm_model_library_invalid")
            return model, libraries[0].resolve(strict=True)
        except MlcLlmRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
            raise MlcLlmRuntimeError("mlc_llm_model_artifacts_invalid") from exc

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
                    raise MlcLlmRuntimeError("mlc_llm_output_limit_exceeded")
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise MlcLlmRuntimeError("mlc_llm_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise MlcLlmRuntimeError("mlc_llm_deadline_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except MlcLlmRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise MlcLlmRuntimeError("mlc_llm_process_start_failed") from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not self._host_supported():
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED"
            )
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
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
                and result.get("system") == "Linux"
                and result.get("machine") in {"x86_64", "AMD64"}
                and isinstance(result.get("version"), str)
                and result.get("engine") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "MLC_LLM_ENVIRONMENT_READY"
                if healthy
                else "MLC_LLM_IMPORT_PROBE_FAILED",
            )
        except (MlcLlmRuntimeError, UnicodeError, json.JSONDecodeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "MLC_LLM_HEALTH_PROBE_FAILED"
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
                raise MlcLlmRuntimeError("mlc_llm_host_unsupported")
            interpreter = self._interpreter(executable)
            model, model_lib = self._model_artifacts(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise MlcLlmRuntimeError("mlc_llm_prompt_invalid")
            if (
                not isinstance(options, dict)
                or set(options) - {"max_tokens", "temperature", "top_p", "timeout_seconds"}
            ):
                raise MlcLlmRuntimeError("mlc_llm_options_invalid")
            max_tokens = options.get("max_tokens", 512)
            temperature = options.get("temperature", 0.0)
            top_p = options.get("top_p", 1.0)
            timeout = options.get("timeout_seconds", 600.0)
            if (
                isinstance(max_tokens, bool)
                or not isinstance(max_tokens, int)
                or not 1 <= max_tokens <= 8192
            ):
                raise MlcLlmRuntimeError("mlc_llm_max_tokens_invalid")
            if (
                isinstance(temperature, bool)
                or not isinstance(temperature, (int, float))
                or not math.isfinite(temperature)
                or not 0 <= temperature <= 2
            ):
                raise MlcLlmRuntimeError("mlc_llm_temperature_invalid")
            if (
                isinstance(top_p, bool)
                or not isinstance(top_p, (int, float))
                or not math.isfinite(top_p)
                or not 0 < top_p <= 1
            ):
                raise MlcLlmRuntimeError("mlc_llm_top_p_invalid")
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise MlcLlmRuntimeError("mlc_llm_deadline_invalid")
            raw = await self._run(
                [
                    str(interpreter), "-c", self._SCRIPT, str(model),
                    str(model_lib), prompt, str(max_tokens),
                    str(float(temperature)), str(float(top_p)),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise MlcLlmRuntimeError("mlc_llm_response_invalid") from exc
            if not isinstance(result, dict) or not isinstance(result.get("text"), str):
                raise MlcLlmRuntimeError("mlc_llm_response_invalid")
            return {"text": result["text"], "runtime_id": self.runtime_id}
