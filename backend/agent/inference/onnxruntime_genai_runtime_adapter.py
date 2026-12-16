"""Isolated ONNX Runtime GenAI text-generation driver for macOS arm64 CPU."""
from __future__ import annotations

import asyncio
import json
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


class OnnxRuntimeGenAiError(RuntimeError):
    code = "ONNX_RUNTIME_GENAI_EXECUTION_FAILED"


class OnnxRuntimeGenAiManagedInferenceAdapter:
    """Execute ONNX Runtime GenAI inside an app-managed Python environment."""

    runtime_id = "onnxruntime-genai"
    source_repository = "microsoft/onnxruntime-genai"
    runtime_capabilities = ("onnx-genai-text-generation", "onnx-genai-cpu")
    supported_formats = ("onnx-genai",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    execution_ready = True
    _MAX_PROMPT_CHARS = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _SCRIPT = (
        "import json,sys\n"
        "import onnxruntime_genai as og\n"
        "model=og.Model(sys.argv[1])\n"
        "tokenizer=og.Tokenizer(model)\n"
        "tokens=tokenizer.encode(sys.argv[2])\n"
        "prompt_length=len(tokens[0]) if getattr(tokens,'ndim',1)>1 else len(tokens)\n"
        "params=og.GeneratorParams(model)\n"
        "params.input_ids=tokens\n"
        "params.set_search_options(max_length=prompt_length+int(sys.argv[3]),"
        "temperature=float(sys.argv[4]),top_p=float(sys.argv[5]))\n"
        "output=model.generate(params)[0]\n"
        "text=tokenizer.decode(output[prompt_length:])\n"
        "print(json.dumps({'text':text},ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,onnxruntime_genai as og\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'version':getattr(og,'__version__','unknown')}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "onnx-genai" and task == "text_generation"

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise OnnxRuntimeGenAiError(
                    "onnxruntime_genai_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise OnnxRuntimeGenAiError(
                "onnxruntime_genai_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise OnnxRuntimeGenAiError("onnxruntime_genai_model_path_invalid")
            total_bytes = 0
            required = {"genai_config.json", "model.onnx", "tokenizer.json"}
            found: set[str] = set()
            artifact_paths: dict[str, Path] = {}
            for index, item in enumerate(model.rglob("*")):
                if index >= 100_000:
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_model_symlink_rejected"
                    )
                if not item.is_file():
                    continue
                total_bytes += item.stat().st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_model_size_limit_exceeded"
                    )
                # The upstream Model(path) contract expects its configuration,
                # graph and tokenizer at the model root, not in nested folders.
                if item.parent == model and item.name in required:
                    found.add(item.name)
                    artifact_paths[item.name] = item
            if found != required:
                raise OnnxRuntimeGenAiError(
                    "onnxruntime_genai_model_artifacts_invalid"
                )
            metadata_limits = {
                "genai_config.json": cls._MAX_CONFIG_BYTES,
                "tokenizer.json": cls._MAX_TOKENIZER_BYTES,
            }
            for name, maximum_bytes in metadata_limits.items():
                try:
                    if artifact_paths[name].stat().st_size > maximum_bytes:
                        raise OnnxRuntimeGenAiError(
                            "onnxruntime_genai_model_artifacts_invalid"
                        )
                    metadata = json.loads(
                        artifact_paths[name].read_text(encoding="utf-8")
                    )
                except OnnxRuntimeGenAiError:
                    raise
                except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_model_artifacts_invalid"
                    ) from exc
                if not isinstance(metadata, dict):
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_model_artifacts_invalid"
                    )
            return model
        except OnnxRuntimeGenAiError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise OnnxRuntimeGenAiError(
                "onnxruntime_genai_model_path_invalid"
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
            loop = asyncio.get_running_loop()
            deadline = loop.time() + timeout_seconds
            chunks: list[bytes] = []
            total = 0
            while True:
                remaining = deadline - loop.time()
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
                    raise OnnxRuntimeGenAiError(
                        "onnxruntime_genai_output_limit_exceeded"
                    )
                chunks.append(chunk)
            remaining = deadline - loop.time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise OnnxRuntimeGenAiError("onnxruntime_genai_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise OnnxRuntimeGenAiError(
                "onnxruntime_genai_deadline_exceeded"
            ) from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except OnnxRuntimeGenAiError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise OnnxRuntimeGenAiError(
                "onnxruntime_genai_process_start_failed"
            ) from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        try:
            interpreter = self._interpreter(executable)
            if (
                platform.system() != "Darwin"
                or platform.machine() not in {"arm64", "aarch64"}
            ):
                return RuntimeInferenceHealth(
                    self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED"
                )
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=executable,
                timeout_seconds=10,
            )
            result = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(result, dict)
                and result.get("system") == "Darwin"
                and result.get("machine") in {"arm64", "aarch64"}
                and isinstance(result.get("version"), str)
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "ONNX_RUNTIME_GENAI_ENVIRONMENT_READY"
                if healthy else "ONNX_RUNTIME_GENAI_IMPORT_PROBE_FAILED",
            )
        except (
            OnnxRuntimeGenAiError,
            UnicodeError,
            json.JSONDecodeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False,
                "ONNX_RUNTIME_GENAI_HEALTH_PROBE_FAILED",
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
            return await self._generate_unlocked(
                executable=executable,
                model_path=model_path,
                prompt=prompt,
                options=options,
            )

    async def _generate_unlocked(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        interpreter = self._interpreter(executable)
        model = self._model_directory(model_path)
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or len(prompt) > self._MAX_PROMPT_CHARS
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_prompt_invalid")
        if not isinstance(options, dict) or set(options) - {
            "max_tokens", "temperature", "top_p", "timeout_seconds"
        }:
            raise OnnxRuntimeGenAiError("onnxruntime_genai_options_invalid")
        max_tokens = options.get("max_tokens", 512)
        temperature = options.get("temperature", 0.0)
        top_p = options.get("top_p", 1.0)
        timeout = options.get("timeout_seconds", 600.0)
        if (
            isinstance(max_tokens, bool)
            or not isinstance(max_tokens, int)
            or not 1 <= max_tokens <= 8192
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_max_tokens_invalid")
        if (
            isinstance(temperature, bool)
            or not isinstance(temperature, (int, float))
            or not 0 <= temperature <= 2
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_temperature_invalid")
        if (
            isinstance(top_p, bool)
            or not isinstance(top_p, (int, float))
            or not 0 < top_p <= 1
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_top_p_invalid")
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not 1 <= timeout <= 1800
        ):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_deadline_invalid")
        raw = await self._run(
            [
                str(interpreter), "-c", self._SCRIPT, str(model), prompt,
                str(max_tokens), str(float(temperature)), str(float(top_p)),
            ],
            executable=executable,
            timeout_seconds=float(timeout),
        )
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise OnnxRuntimeGenAiError(
                "onnxruntime_genai_response_invalid"
            ) from exc
        if not isinstance(result, dict) or not isinstance(result.get("text"), str):
            raise OnnxRuntimeGenAiError("onnxruntime_genai_response_invalid")
        return {
            "status": "completed",
            "text": result["text"],
            "response": result["text"],
            "runtime_id": self.runtime_id,
            "device": "CPU",
        }
