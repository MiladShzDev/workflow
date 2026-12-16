"""Offline, safetensors-only TensorRT-LLM text-generation driver for Linux CUDA."""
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


class TensorRtLlmRuntimeError(RuntimeError):
    code = "TENSORRT_LLM_EXECUTION_FAILED"


class TensorRtLlmManagedRuntimeInferenceAdapter:
    """Run the current TensorRT-LLM PyTorch LLM API offline on Linux CUDA."""

    runtime_id = "tensorrt-llm"
    source_repository = "NVIDIA/TensorRT-LLM"
    runtime_capabilities = (
        "tensorrt-llm-text-generation",
        "safetensors-only",
        "cuda",
        "pytorch-backend",
    )
    supported_formats = ("safetensors",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
    )
    execution_ready = True

    _MAX_PROMPT_CHARS = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _SCRIPT = (
        "import json,sys\n"
        "from tensorrt_llm import LLM,SamplingParams\n"
        "model_path,prompt=sys.argv[1:3]\n"
        "max_tokens=int(sys.argv[3]); temperature=float(sys.argv[4])\n"
        "top_p=float(sys.argv[5])\n"
        "with LLM(model=model_path,tokenizer=model_path,"
        "trust_remote_code=False,tensor_parallel_size=1,"
        "max_batch_size=1) as llm:\n"
        " params=SamplingParams(max_tokens=max_tokens,"
        "temperature=temperature,top_p=top_p)\n"
        " outputs=llm.generate([prompt],params,use_tqdm=False)\n"
        " if not outputs or not outputs[0].outputs:\n"
        "  raise RuntimeError('empty_generation_output')\n"
        " text=outputs[0].outputs[0].text\n"
        " if not isinstance(text,str):\n"
        "  raise RuntimeError('invalid_generation_output')\n"
        " print(json.dumps({'text':text},ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,torch,tensorrt_llm\n"
        "print(json.dumps({'system':platform.system(),"
        "'machine':platform.machine(),"
        "'tensorrt_llm':getattr(tensorrt_llm,'__version__','unknown'),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'cuda_runtime':torch.version.cuda,"
        "'cuda_available':torch.cuda.is_available(),"
        "'device_count':torch.cuda.device_count()}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "safetensors" and task == "text_generation"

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
            raise TensorRtLlmRuntimeError(
                "tensorrt_llm_isolated_interpreter_required"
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
                raise TensorRtLlmRuntimeError(
                    "tensorrt_llm_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise TensorRtLlmRuntimeError(
                "tensorrt_llm_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise TensorRtLlmRuntimeError("tensorrt_llm_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise TensorRtLlmRuntimeError("tensorrt_llm_model_path_invalid")
            config = model / "config.json"
            tokenizer = model / "tokenizer.json"
            single = model / "model.safetensors"
            index = model / "model.safetensors.index.json"
            if any(path.is_symlink() for path in (config, tokenizer, single, index)):
                raise TensorRtLlmRuntimeError("tensorrt_llm_model_symlink_rejected")
            if (
                not config.is_file()
                or not tokenizer.is_file()
                or config.stat().st_size > cls._MAX_CONFIG_BYTES
                or tokenizer.stat().st_size > cls._MAX_TOKENIZER_BYTES
            ):
                raise TensorRtLlmRuntimeError("tensorrt_llm_model_artifacts_invalid")
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            if (
                not isinstance(config_data, dict)
                or not isinstance(config_data.get("model_type"), str)
                or not config_data["model_type"]
                or not isinstance(tokenizer_data, dict)
            ):
                raise TensorRtLlmRuntimeError("tensorrt_llm_model_artifacts_invalid")

            if single.is_file():
                weight_files = {single.name}
                if index.exists():
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_model_weights_ambiguous"
                    )
            elif index.is_file():
                if index.stat().st_size > cls._MAX_CONFIG_BYTES:
                    raise TensorRtLlmRuntimeError("tensorrt_llm_model_index_invalid")
                index_data = json.loads(index.read_text(encoding="utf-8"))
                weight_map = (
                    index_data.get("weight_map")
                    if isinstance(index_data, dict)
                    else None
                )
                if not isinstance(weight_map, dict) or not weight_map:
                    raise TensorRtLlmRuntimeError("tensorrt_llm_model_index_invalid")
                weight_files = set()
                for filename in weight_map.values():
                    if (
                        not isinstance(filename, str)
                        or Path(filename).name != filename
                        or not filename.endswith(".safetensors")
                    ):
                        raise TensorRtLlmRuntimeError(
                            "tensorrt_llm_model_index_invalid"
                        )
                    weight_files.add(filename)
                if any(not (model / name).is_file() for name in weight_files):
                    raise TensorRtLlmRuntimeError("tensorrt_llm_model_weights_missing")
            else:
                raise TensorRtLlmRuntimeError(
                    "tensorrt_llm_safetensors_weights_required"
                )

            total_bytes = 0
            for item_index, item in enumerate(model.rglob("*")):
                if item_index >= 100_000:
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_model_symlink_rejected"
                    )
                if not item.is_file():
                    continue
                total_bytes += item.stat().st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_model_size_limit_exceeded"
                    )
                if item.suffix.lower() in {".bin", ".pt", ".pth", ".ckpt"}:
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_pickle_weights_rejected"
                    )
            if any(not (model / name).is_file() for name in weight_files):
                raise TensorRtLlmRuntimeError("tensorrt_llm_model_weights_missing")
            return model
        except TensorRtLlmRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            raise TensorRtLlmRuntimeError(
                "tensorrt_llm_model_artifacts_invalid"
            ) from exc

    @staticmethod
    def _environment(executable: Path) -> dict[str, str]:
        env = {
            "PATH": (
                str(executable.parent)
                + os.pathsep
                + "/usr/local/cuda/bin:/usr/bin:/bin"
            ),
            "HOME": str(Path.home()),
            "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TRTLLM_NO_USAGE_STATS": "1",
            "DO_NOT_TRACK": "1",
            "TELEMETRY_DISABLED": "true",
        }
        for key in (
            "CUDA_VISIBLE_DEVICES",
            "CUDA_HOME",
            "LD_LIBRARY_PATH",
            "NVIDIA_VISIBLE_DEVICES",
        ):
            if key in os.environ:
                value = os.environ[key]
                if value or key == "CUDA_VISIBLE_DEVICES":
                    env[key] = value
        return env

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
                    raise TensorRtLlmRuntimeError(
                        "tensorrt_llm_response_too_large"
                    )
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError
            return_code = await asyncio.wait_for(process.wait(), timeout=remaining)
            if return_code != 0:
                raise TensorRtLlmRuntimeError("tensorrt_llm_process_failed")
            return b"".join(chunks)
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise TensorRtLlmRuntimeError("tensorrt_llm_timeout") from exc
        except (OSError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise TensorRtLlmRuntimeError(
                "tensorrt_llm_process_start_failed"
            ) from exc
        except BaseException:
            if process is not None:
                await self._terminate(process)
            raise

    @staticmethod
    def _options(options: dict[str, Any]) -> tuple[int, float, float, float]:
        if not isinstance(options, dict):
            raise TensorRtLlmRuntimeError("tensorrt_llm_options_invalid")
        allowed = {"max_tokens", "temperature", "top_p", "timeout_seconds"}
        if set(options) - allowed:
            raise TensorRtLlmRuntimeError("tensorrt_llm_options_invalid")
        max_tokens = options.get("max_tokens", 256)
        temperature = options.get("temperature", 0.7)
        top_p = options.get("top_p", 0.9)
        timeout = options.get("timeout_seconds", 300.0)
        if (
            isinstance(max_tokens, bool)
            or not isinstance(max_tokens, int)
            or not 1 <= max_tokens <= 8192
        ):
            raise TensorRtLlmRuntimeError("tensorrt_llm_max_tokens_invalid")
        for name, value, lower, upper, lower_open in (
            ("temperature", temperature, 0.0, 2.0, False),
            ("top_p", top_p, 0.0, 1.0, True),
            ("timeout_seconds", timeout, 1.0, 1800.0, False),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or (value <= lower if lower_open else value < lower)
                or value > upper
            ):
                raise TensorRtLlmRuntimeError(
                    f"tensorrt_llm_{name}_invalid"
                )
        return max_tokens, float(temperature), float(top_p), float(timeout)

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        if not self._host_supported():
            raise TensorRtLlmRuntimeError("tensorrt_llm_host_unsupported")
        if not isinstance(prompt, str) or not prompt.strip():
            raise TensorRtLlmRuntimeError("tensorrt_llm_prompt_invalid")
        if len(prompt) > self._MAX_PROMPT_CHARS:
            raise TensorRtLlmRuntimeError("tensorrt_llm_prompt_too_large")
        interpreter = self._interpreter(executable)
        model = self._model_directory(model_path)
        max_tokens, temperature, top_p, timeout = self._options(options)
        async with self._semaphore:
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._SCRIPT,
                    str(model),
                    prompt,
                    str(max_tokens),
                    str(temperature),
                    str(top_p),
                ],
                executable=interpreter,
                timeout_seconds=timeout,
            )
        try:
            result = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TensorRtLlmRuntimeError(
                "tensorrt_llm_response_invalid"
            ) from exc
        if not isinstance(result, dict) or not isinstance(result.get("text"), str):
            raise TensorRtLlmRuntimeError("tensorrt_llm_response_invalid")
        return {"text": result["text"], "runtime_id": self.runtime_id}

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if executable is None:
            return RuntimeInferenceHealth(
                self.runtime_id, None, False, "TENSORRT_LLM_EXECUTABLE_REQUIRED"
            )
        try:
            interpreter = self._interpreter(executable)
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=interpreter,
                timeout_seconds=30.0,
            )
            result = json.loads(raw)
            healthy = (
                isinstance(result, dict)
                and result.get("system") == "Linux"
                and result.get("machine") in {"x86_64", "AMD64"}
                and isinstance(result.get("tensorrt_llm"), str)
                and isinstance(result.get("torch"), str)
                and isinstance(result.get("cuda_runtime"), str)
                and result.get("cuda_available") is True
                and type(result.get("device_count")) is int
                and result.get("device_count", 0) > 0
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "TENSORRT_LLM_CUDA_ENVIRONMENT_READY"
                if healthy
                else "TENSORRT_LLM_CUDA_ENVIRONMENT_UNAVAILABLE",
            )
        except asyncio.CancelledError:
            raise
        except (
            OSError,
            RuntimeError,
            ValueError,
            TypeError,
            asyncio.SubprocessError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id,
                False,
                False,
                "TENSORRT_LLM_HEALTH_PROBE_FAILED",
            )


__all__ = ["TensorRtLlmManagedRuntimeInferenceAdapter", "TensorRtLlmRuntimeError"]
