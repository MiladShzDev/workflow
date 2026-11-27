"""Offline ONNX Runtime CPU text-embedding driver for local BERT-style graphs."""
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


class OnnxRuntimeError(RuntimeError):
    """A bounded ONNX Runtime model, environment, or execution failure."""

    code = "ONNXRUNTIME_EXECUTION_FAILED"


class OnnxRuntimeManagedInferenceAdapter:
    """Run a local BERT-style ONNX encoder on Linux x86_64 CPU."""

    runtime_id = "onnxruntime"
    source_repository = "microsoft/onnxruntime"
    runtime_capabilities = ("onnx-encoder-embeddings", "tokenizers-json", "cpu")
    supported_formats = ("onnx",)
    supported_tasks = ("embeddings", "feature_extraction")
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_PROMPT_CHARS = 32_000
    _MAX_RESULT_BYTES = 1024 * 1024
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_GRAPH_BYTES = 8 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_EMBEDDING_DIMENSION = 16_384
    _SCRIPT = (
        "import json,sys\n"
        "import numpy as np\n"
        "import onnxruntime as ort\n"
        "from tokenizers import Tokenizer\n"
        "model_path,tokenizer_path,prompt=sys.argv[1:4]\n"
        "max_length=int(sys.argv[4]); threads=int(sys.argv[5])\n"
        "tokenizer=Tokenizer.from_file(tokenizer_path)\n"
        "encoding=tokenizer.encode(prompt,add_special_tokens=True)\n"
        "if not encoding.ids or len(encoding.ids)>max_length: "
        "raise ValueError('onnxruntime_token_count_invalid')\n"
        "session_options=ort.SessionOptions()\n"
        "session_options.intra_op_num_threads=threads\n"
        "session_options.inter_op_num_threads=1\n"
        "session_options.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL\n"
        "session=ort.InferenceSession(model_path,sess_options=session_options,"
        "providers=['CPUExecutionProvider'])\n"
        "inputs={item.name:item for item in session.get_inputs()}\n"
        "outputs={item.name:item for item in session.get_outputs()}\n"
        "required={'input_ids','attention_mask'}\n"
        "if not required.issubset(inputs): "
        "raise ValueError('onnxruntime_graph_inputs_unsupported')\n"
        "if set(inputs)-required-{'token_type_ids'}: "
        "raise ValueError('onnxruntime_graph_inputs_unsupported')\n"
        "for name in required | (set(inputs)&{'token_type_ids'}):\n"
        " item=inputs[name]\n"
        " if item.type!='tensor(int64)' or len(item.shape)!=2: "
        "raise ValueError('onnxruntime_graph_input_shape_unsupported')\n"
        "feed={'input_ids':np.asarray([encoding.ids],dtype=np.int64),"
        "'attention_mask':np.asarray([encoding.attention_mask],dtype=np.int64)}\n"
        "if 'token_type_ids' in inputs:\n"
        " feed['token_type_ids']=np.asarray([encoding.type_ids],dtype=np.int64)\n"
        "output_name='last_hidden_state' if 'last_hidden_state' in outputs "
        "else (next(iter(outputs)) if len(outputs)==1 else None)\n"
        "if output_name is None or outputs[output_name].type!='tensor(float)' "
        "or len(outputs[output_name].shape)!=3: "
        "raise ValueError('onnxruntime_graph_output_unsupported')\n"
        "hidden=session.run([output_name],feed)[0]\n"
        "if hidden.ndim!=3 or hidden.shape[0]!=1 or "
        "hidden.shape[1]!=len(encoding.ids) or hidden.shape[2]<1 "
        "or hidden.shape[2]>16384 or not np.isfinite(hidden).all(): "
        "raise ValueError('onnxruntime_graph_output_invalid')\n"
        "mask=np.asarray([encoding.attention_mask],dtype=np.float32)[...,None]\n"
        "pooled=(hidden.astype(np.float32)*mask).sum(axis=1)/"
        "np.maximum(mask.sum(axis=1),1.0)\n"
        "embedding=pooled[0].tolist()\n"
        "print(json.dumps({'embedding':embedding},allow_nan=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,onnxruntime,tokenizers,numpy\n"
        "providers=onnxruntime.get_available_providers()\n"
        "print(json.dumps({'system':platform.system(),"
        "'machine':platform.machine(),"
        "'onnxruntime':getattr(onnxruntime,'__version__','unknown'),"
        "'tokenizers':getattr(tokenizers,'__version__','unknown'),"
        "'numpy':getattr(numpy,'__version__','unknown'),"
        "'cpu_provider':'CPUExecutionProvider' in providers}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "onnx" and task in {"embeddings", "feature_extraction"}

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
            raise OnnxRuntimeError("onnxruntime_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise OnnxRuntimeError(
                    "onnxruntime_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise OnnxRuntimeError(
                "onnxruntime_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> tuple[Path, Path, Path, int]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise OnnxRuntimeError("onnxruntime_model_path_invalid")
        try:
            selected = model_path.resolve(strict=True)
            if selected.is_file() and selected.name == "model.onnx":
                model = selected.parent
            elif selected.is_dir():
                model = selected
            else:
                raise OnnxRuntimeError("onnxruntime_model_path_invalid")
            if model.is_symlink() or not model.is_dir():
                raise OnnxRuntimeError("onnxruntime_model_path_invalid")
            graph = model / "model.onnx"
            tokenizer = model / "tokenizer.json"
            config = model / "config.json"
            required = (graph, tokenizer, config)
            if any(item.is_symlink() for item in required):
                raise OnnxRuntimeError("onnxruntime_model_symlink_rejected")
            if (
                not graph.is_file()
                or graph.stat().st_size <= 0
                or graph.stat().st_size > cls._MAX_GRAPH_BYTES
                or not tokenizer.is_file()
                or tokenizer.stat().st_size <= 0
                or tokenizer.stat().st_size > cls._MAX_TOKENIZER_BYTES
                or not config.is_file()
                or config.stat().st_size <= 0
                or config.stat().st_size > cls._MAX_CONFIG_BYTES
            ):
                raise OnnxRuntimeError("onnxruntime_model_artifacts_invalid")
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            config_data = json.loads(config.read_text(encoding="utf-8"))
            if (
                not isinstance(tokenizer_data, dict)
                or not isinstance(config_data, dict)
            ):
                raise OnnxRuntimeError("onnxruntime_model_artifacts_invalid")
            if (
                not isinstance(config_data.get("model_type"), str)
                or not config_data["model_type"]
            ):
                raise OnnxRuntimeError("onnxruntime_model_artifacts_invalid")
            max_positions = config_data.get("max_position_embeddings")
            if (
                isinstance(max_positions, bool)
                or not isinstance(max_positions, int)
                or not 1 <= max_positions <= 32_768
            ):
                raise OnnxRuntimeError("onnxruntime_model_config_invalid")

            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= cls._MAX_MODEL_FILES:
                    raise OnnxRuntimeError("onnxruntime_model_file_limit_exceeded")
                if item.is_symlink():
                    raise OnnxRuntimeError("onnxruntime_model_symlink_rejected")
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > cls._MAX_MODEL_BYTES:
                        raise OnnxRuntimeError("onnxruntime_model_size_limit_exceeded")
            return model, graph.resolve(), tokenizer.resolve(), max_positions
        except OnnxRuntimeError:
            raise
        except (OSError, UnicodeError, RuntimeError, ValueError) as exc:
            raise OnnxRuntimeError("onnxruntime_model_artifacts_invalid") from exc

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
                    raise OnnxRuntimeError("onnxruntime_output_limit_exceeded")
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise OnnxRuntimeError("onnxruntime_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise OnnxRuntimeError("onnxruntime_timeout_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except OnnxRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise OnnxRuntimeError("onnxruntime_process_start_failed") from exc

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
                and isinstance(result.get("onnxruntime"), str)
                and isinstance(result.get("tokenizers"), str)
                and isinstance(result.get("numpy"), str)
                and result.get("cpu_provider") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "ONNXRUNTIME_ENVIRONMENT_READY"
                if healthy
                else "ONNXRUNTIME_IMPORT_PROBE_FAILED",
            )
        except (OnnxRuntimeError, UnicodeError, json.JSONDecodeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "ONNXRUNTIME_HEALTH_PROBE_FAILED"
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
                raise OnnxRuntimeError("onnxruntime_host_unsupported")
            interpreter = self._interpreter(executable)
            _model, graph, tokenizer, max_positions = self._model_directory(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise OnnxRuntimeError("onnxruntime_prompt_invalid")
            allowed_options = {
                "max_length",
                "timeout_seconds",
                "max_tokens",
                "threads",
                "gpu_layers",
                "context_size",
            }
            if not isinstance(options, dict) or set(options) - allowed_options:
                raise OnnxRuntimeError("onnxruntime_options_invalid")
            context_size = options.get("context_size", max_positions)
            max_length = options.get(
                "max_length",
                min(256, context_size, max_positions)
                if isinstance(context_size, int) and not isinstance(context_size, bool)
                else 0,
            )
            threads = options.get("threads", 4)
            max_tokens = options.get("max_tokens", 512)
            gpu_layers = options.get("gpu_layers", 0)
            timeout = options.get("timeout_seconds", 300.0)
            if (
                isinstance(context_size, bool)
                or not isinstance(context_size, int)
                or not 1 <= context_size <= 32_768
            ):
                raise OnnxRuntimeError("onnxruntime_context_size_invalid")
            if (
                isinstance(max_length, bool)
                or not isinstance(max_length, int)
                or not 1 <= max_length <= min(max_positions, context_size, 4096)
            ):
                raise OnnxRuntimeError("onnxruntime_max_length_invalid")
            if (
                isinstance(threads, bool)
                or not isinstance(threads, int)
                or not 1 <= threads <= 16
            ):
                raise OnnxRuntimeError("onnxruntime_threads_invalid")
            if (
                isinstance(max_tokens, bool)
                or not isinstance(max_tokens, int)
                or not 1 <= max_tokens <= 4096
            ):
                raise OnnxRuntimeError("onnxruntime_max_tokens_invalid")
            if gpu_layers != 0 or isinstance(gpu_layers, bool):
                raise OnnxRuntimeError("onnxruntime_gpu_unsupported")
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise OnnxRuntimeError("onnxruntime_timeout_invalid")
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._SCRIPT,
                    str(graph),
                    str(tokenizer),
                    prompt,
                    str(max_length),
                    str(threads),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise OnnxRuntimeError("onnxruntime_response_invalid") from exc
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
                raise OnnxRuntimeError("onnxruntime_response_invalid")
            return {
                "embedding": [float(value) for value in embedding],
                "runtime_id": self.runtime_id,
            }
