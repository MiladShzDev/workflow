"""Offline ExecuTorch LLM-runner driver for local .pte text models."""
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


class ExecuTorchRuntimeError(RuntimeError):
    """A bounded ExecuTorch runner or local-artifact failure."""

    code = "EXECUTORCH_EXECUTION_FAILED"


class ExecuTorchManagedRuntimeInferenceAdapter:
    """Run the upstream ExecuTorch Python LLM Runner on Linux x86_64 CPU."""

    runtime_id = "executorch"
    source_repository = "pytorch/executorch"
    runtime_capabilities = ("executorch-llm-runner", "pte-model", "cpu")
    supported_formats = ("executorch",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_PROMPT_BYTES = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _SCRIPT = (
        "import json,sys\n"
        "from executorch.extension.llm.runner import (\n"
        " GenerationConfig,MultimodalRunner,make_text_input)\n"
        "model_path,tokenizer_path,prompt=sys.argv[1:4]\n"
        "max_tokens=int(sys.argv[4]); temperature=float(sys.argv[5])\n"
        "runner=MultimodalRunner(model_path=model_path,"
        "tokenizer_path=tokenizer_path)\n"
        "config=GenerationConfig(max_new_tokens=max_tokens,"
        "temperature=temperature,echo=False)\n"
        "result=runner.generate_text([make_text_input(prompt)],config)\n"
        "if not isinstance(result,str): "
        "raise TypeError('executorch_text_result_invalid')\n"
        "print(json.dumps({'text':result},ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform\n"
        "from executorch.extension.llm.runner import "
        "GenerationConfig,MultimodalRunner,make_text_input\n"
        "print(json.dumps({'system':platform.system(),"
        "'machine':platform.machine(),"
        "'runner':callable(MultimodalRunner),"
        "'generation_config':callable(GenerationConfig),"
        "'text_input':callable(make_text_input)}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "executorch" and task == "text_generation"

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
            raise ExecuTorchRuntimeError(
                "executorch_isolated_interpreter_required"
            )
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise ExecuTorchRuntimeError(
                    "executorch_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise ExecuTorchRuntimeError(
                "executorch_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> tuple[Path, Path]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise ExecuTorchRuntimeError("executorch_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise ExecuTorchRuntimeError("executorch_model_path_invalid")
            program = model / "model.pte"
            tokenizer_json = model / "tokenizer.json"
            tokenizer_sentencepiece = model / "tokenizer.model"
            required = (program, tokenizer_json, tokenizer_sentencepiece)
            if any(path.is_symlink() for path in required):
                raise ExecuTorchRuntimeError(
                    "executorch_model_symlink_rejected"
                )
            if not program.is_file() or program.stat().st_size <= 0:
                raise ExecuTorchRuntimeError(
                    "executorch_model_artifacts_invalid"
                )
            tokenizers = [
                path for path in (tokenizer_json, tokenizer_sentencepiece)
                if path.is_file()
            ]
            if len(tokenizers) != 1:
                raise ExecuTorchRuntimeError(
                    "executorch_tokenizer_artifacts_invalid"
                )
            tokenizer = tokenizers[0]
            if tokenizer.stat().st_size <= 0 or (
                tokenizer.stat().st_size > cls._MAX_TOKENIZER_BYTES
            ):
                raise ExecuTorchRuntimeError(
                    "executorch_tokenizer_artifacts_invalid"
                )
            if tokenizer.name == "tokenizer.json":
                try:
                    tokenizer_data = json.loads(
                        tokenizer.read_text(encoding="utf-8")
                    )
                except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                    raise ExecuTorchRuntimeError(
                        "executorch_tokenizer_artifacts_invalid"
                    ) from exc
                if not isinstance(tokenizer_data, dict):
                    raise ExecuTorchRuntimeError(
                        "executorch_tokenizer_artifacts_invalid"
                    )

            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= cls._MAX_MODEL_FILES:
                    raise ExecuTorchRuntimeError(
                        "executorch_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise ExecuTorchRuntimeError(
                        "executorch_model_symlink_rejected"
                    )
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > cls._MAX_MODEL_BYTES:
                        raise ExecuTorchRuntimeError(
                            "executorch_model_size_limit_exceeded"
                        )
            return model, tokenizer
        except ExecuTorchRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise ExecuTorchRuntimeError(
                "executorch_model_artifacts_invalid"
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
                    raise ExecuTorchRuntimeError(
                        "executorch_response_too_large"
                    )
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise ExecuTorchRuntimeError("executorch_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise ExecuTorchRuntimeError(
                "executorch_timeout"
            ) from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except ExecuTorchRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise ExecuTorchRuntimeError(
                "executorch_process_start_failed"
            ) from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False,
                "RUNTIME_EXECUTABLE_UNAVAILABLE",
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
                and result.get("system") == "Linux"
                and result.get("machine") in {"x86_64", "AMD64"}
                and result.get("runner") is True
                and result.get("generation_config") is True
                and result.get("text_input") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "EXECUTORCH_RUNNER_ENVIRONMENT_READY"
                if healthy else "EXECUTORCH_RUNNER_IMPORT_PROBE_FAILED",
            )
        except (
            ExecuTorchRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False,
                "EXECUTORCH_HEALTH_PROBE_FAILED",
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
                raise ExecuTorchRuntimeError("executorch_host_unsupported")
            interpreter = self._interpreter(executable)
            model, tokenizer = self._model_directory(model_path)
            if not isinstance(prompt, str) or not prompt.strip():
                raise ExecuTorchRuntimeError("executorch_prompt_invalid")
            try:
                prompt_size = len(prompt.encode("utf-8"))
            except UnicodeEncodeError as exc:
                raise ExecuTorchRuntimeError(
                    "executorch_prompt_invalid"
                ) from exc
            if prompt_size > self._MAX_PROMPT_BYTES:
                raise ExecuTorchRuntimeError("executorch_prompt_invalid")
            if (
                not isinstance(options, dict)
                or set(options) - {"max_tokens", "temperature", "timeout_seconds"}
            ):
                raise ExecuTorchRuntimeError("executorch_options_invalid")
            max_tokens = options.get("max_tokens", 256)
            temperature = options.get("temperature", 0.0)
            timeout = options.get("timeout_seconds", 900.0)
            if (
                isinstance(max_tokens, bool)
                or not isinstance(max_tokens, int)
                or not 1 <= max_tokens <= 2048
            ):
                raise ExecuTorchRuntimeError("executorch_max_tokens_invalid")
            if (
                isinstance(temperature, bool)
                or not isinstance(temperature, (int, float))
                or not math.isfinite(temperature)
                or not 0 <= temperature <= 2
            ):
                raise ExecuTorchRuntimeError("executorch_temperature_invalid")
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise ExecuTorchRuntimeError("executorch_timeout_invalid")
            raw = await self._run(
                [
                    str(interpreter), "-c", self._SCRIPT, str(model),
                    str(tokenizer), prompt, str(max_tokens),
                    str(float(temperature)),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise ExecuTorchRuntimeError(
                    "executorch_response_invalid"
                ) from exc
            if (
                not isinstance(result, dict)
                or not isinstance(result.get("text"), str)
            ):
                raise ExecuTorchRuntimeError(
                    "executorch_response_invalid"
                )
            return {"text": result["text"], "runtime_id": self.runtime_id}
