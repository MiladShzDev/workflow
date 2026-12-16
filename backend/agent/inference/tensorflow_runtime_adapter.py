"""Offline TensorFlow Lite BERT-style text-embedding driver for macOS arm64 CPU."""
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


class TensorFlowLiteRuntimeError(RuntimeError):
    """A bounded TensorFlow Lite environment, model, or execution failure."""

    code = "TENSORFLOW_LITE_EXECUTION_FAILED"


class TensorFlowLiteManagedInferenceAdapter:
    """Run a local BERT-style TFLite encoder on macOS Apple Silicon CPU."""

    runtime_id = "tensorflow"
    source_repository = "tensorflow/tensorflow"
    runtime_capabilities = ("tflite-encoder-embeddings", "tokenizers-json", "cpu")
    supported_formats = ("tflite",)
    supported_tasks = ("embeddings",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    execution_ready = True

    _MAX_PROMPT_CHARS = 32_000
    _MAX_RESULT_BYTES = 1_048_576
    _MAX_MODEL_BYTES = 8 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_EMBEDDING_DIMENSION = 16_384
    _SCRIPT = (
        "import json,sys\n"
        "import numpy as np\n"
        "import tensorflow as tf\n"
        "from tokenizers import Tokenizer\n"
        "model_path,config_path,tokenizer_path,prompt=sys.argv[1:5]\n"
        "threads=int(sys.argv[5])\n"
        "config=json.load(open(config_path,encoding='utf-8'))\n"
        "tokenizer=Tokenizer.from_file(tokenizer_path)\n"
        "interpreter=tf.lite.Interpreter(model_path=model_path,num_threads=threads)\n"
        "interpreter.allocate_tensors()\n"
        "inputs=interpreter.get_input_details()\n"
        "if not 1<=len(inputs)<=3: raise ValueError('tflite_input_count_invalid')\n"
        "ids_detail=next((d for d in inputs if 'input_ids' in d['name'].lower() "
        "or 'input_word_ids' in d['name'].lower()),None)\n"
        "if ids_detail is None: raise ValueError('tflite_input_ids_missing')\n"
        "shape=ids_detail['shape_signature'] if 'shape_signature' in ids_detail "
        "else ids_detail['shape']\n"
        "max_length=int(config.get('max_position_embeddings',512))\n"
        "if not 8<=max_length<=2048: raise ValueError('tflite_context_invalid')\n"
        "if len(shape)!=2 or int(shape[1])<=0: "
        "raise ValueError('tflite_input_shape_dynamic_unsupported')\n"
        "sequence_length=int(shape[1])\n"
        "if not 8<=sequence_length<=max_length: "
        "raise ValueError('tflite_input_shape_invalid')\n"
        "encoding=tokenizer.encode(prompt,add_special_tokens=True)\n"
        "token_ids=encoding.ids[:sequence_length]\n"
        "if not token_ids: raise ValueError('tflite_token_count_invalid')\n"
        "attention=[1]*len(token_ids)+[0]*(sequence_length-len(token_ids))\n"
        "pad=int(config.get('pad_token_id',0))\n"
        "token_ids=token_ids+[pad]*(sequence_length-len(token_ids))\n"
        "for detail in inputs:\n"
        " name=detail['name'].lower()\n"
        " if 'input_ids' in name or 'input_word_ids' in name: values=token_ids\n"
        " elif 'attention_mask' in name: values=attention\n"
        " elif 'token_type_ids' in name or 'segment_ids' in name: "
        "values=[0]*sequence_length\n"
        " else: raise ValueError('tflite_input_name_unsupported')\n"
        " dtype=detail['dtype']\n"
        " if dtype not in (np.int32,np.int64): "
        "raise ValueError('tflite_input_dtype_unsupported')\n"
        " expected=tuple(int(v) for v in detail['shape'])\n"
        " if expected!=(1,sequence_length): "
        "raise ValueError('tflite_input_shape_unsupported')\n"
        " interpreter.set_tensor(detail['index'],np.asarray([values],dtype=dtype))\n"
        "interpreter.invoke()\n"
        "outputs=interpreter.get_output_details()\n"
        "if not outputs: raise ValueError('tflite_output_missing')\n"
        "detail=next((d for d in outputs if any(k in d['name'].lower() "
        "for k in ('sentence_embedding','embedding','pooler_output'))),outputs[0])\n"
        "if detail['dtype'] not in (np.float16,np.float32,np.float64): "
        "raise ValueError('tflite_output_dtype_unsupported')\n"
        "values=interpreter.get_tensor(detail['index'])\n"
        "if values.ndim==3:\n"
        " mask=np.asarray(attention,dtype=np.float32).reshape(1,-1,1)\n"
        " values=(values.astype(np.float32)*mask).sum(axis=1)/"
        "np.maximum(mask.sum(axis=1),1.0)\n"
        "if values.ndim!=2 or values.shape[0]!=1: "
        "raise ValueError('tflite_output_shape_invalid')\n"
        "embedding=values[0].astype(np.float64).tolist()\n"
        "hidden_size=config.get('hidden_size')\n"
        "if hidden_size is not None and len(embedding)!=int(hidden_size): "
        "raise ValueError('tflite_embedding_dimension_invalid')\n"
        "if not 1<=len(embedding)<=16384 or not all("
        "np.isfinite(v) for v in embedding): "
        "raise ValueError('tflite_embedding_invalid')\n"
        "print(json.dumps({'embedding':embedding},allow_nan=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,tensorflow as tf\n"
        "from tokenizers import Tokenizer\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'tensorflow':getattr(tf,'__version__','unknown'),"
        "'interpreter':callable(tf.lite.Interpreter),"
        "'cpu':len(tf.config.list_logical_devices('CPU'))>0}))\n"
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
            raise TensorFlowLiteRuntimeError(
                "tensorflow_isolated_interpreter_required"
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
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise TensorFlowLiteRuntimeError(
                "tensorflow_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_artifacts(cls, model_path: Path) -> tuple[Path, Path, Path]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise TensorFlowLiteRuntimeError("tensorflow_model_path_invalid")
        try:
            model_dir = model_path.resolve(strict=True)
            if not model_dir.is_dir():
                raise TensorFlowLiteRuntimeError("tensorflow_model_path_invalid")
            model = model_dir / "model.tflite"
            config = model_dir / "config.json"
            tokenizer = model_dir / "tokenizer.json"
            if any(item.is_symlink() for item in (model, config, tokenizer)):
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_model_symlink_rejected"
                )
            if (
                not model.is_file()
                or model.stat().st_size < 8
                or model.stat().st_size > cls._MAX_MODEL_BYTES
                or not config.is_file()
                or config.stat().st_size > cls._MAX_CONFIG_BYTES
                or not tokenizer.is_file()
                or tokenizer.stat().st_size > cls._MAX_TOKENIZER_BYTES
            ):
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_model_artifacts_invalid"
                )
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            if (
                not isinstance(config_data, dict)
                or not isinstance(tokenizer_data, dict)
                or (
                    "max_position_embeddings" in config_data
                    and (
                        type(config_data["max_position_embeddings"]) is not int
                        or not 8 <= config_data["max_position_embeddings"] <= 2048
                    )
                )
                or (
                    "pad_token_id" in config_data
                    and (
                        type(config_data["pad_token_id"]) is not int
                        or config_data["pad_token_id"] < 0
                    )
                )
                or (
                    "hidden_size" in config_data
                    and (
                        type(config_data["hidden_size"]) is not int
                        or not 1 <= config_data["hidden_size"]
                        <= cls._MAX_EMBEDDING_DIMENSION
                    )
                )
            ):
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_model_artifacts_invalid"
                )
            total_bytes = 0
            for index, item in enumerate(model_dir.rglob("*")):
                if index >= cls._MAX_MODEL_FILES:
                    raise TensorFlowLiteRuntimeError(
                        "tensorflow_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise TensorFlowLiteRuntimeError(
                        "tensorflow_model_symlink_rejected"
                    )
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > cls._MAX_MODEL_BYTES:
                        raise TensorFlowLiteRuntimeError(
                            "tensorflow_model_size_limit_exceeded"
                        )
            with model.open("rb") as stream:
                stream.seek(4)
                if stream.read(4) != b"TFL3":
                    raise TensorFlowLiteRuntimeError(
                        "tensorflow_model_artifact_invalid"
                    )
            return model.resolve(), config.resolve(), tokenizer.resolve()
        except TensorFlowLiteRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            raise TensorFlowLiteRuntimeError(
                "tensorflow_model_artifacts_invalid"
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
            "CUDA_VISIBLE_DEVICES": "",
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
                    raise TensorFlowLiteRuntimeError(
                        "tensorflow_response_too_large"
                    )
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise TensorFlowLiteRuntimeError("tensorflow_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise TensorFlowLiteRuntimeError(
                "tensorflow_timeout_exceeded"
            ) from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except TensorFlowLiteRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise TensorFlowLiteRuntimeError(
                "tensorflow_process_start_failed"
            ) from exc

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
                and isinstance(result.get("tensorflow"), str)
                and result.get("interpreter") is True
                and result.get("cpu") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "TENSORFLOW_ENVIRONMENT_READY"
                if healthy
                else "TENSORFLOW_IMPORT_PROBE_FAILED",
            )
        except (
            TensorFlowLiteRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "TENSORFLOW_HEALTH_PROBE_FAILED"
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
                raise TensorFlowLiteRuntimeError("tensorflow_host_unsupported")
            interpreter = self._interpreter(executable)
            model, config, tokenizer = self._model_artifacts(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise TensorFlowLiteRuntimeError("tensorflow_prompt_invalid")
            if not isinstance(options, dict) or set(options) - {
                "max_tokens",
                "threads",
                "gpu_layers",
                "context_size",
                "timeout_seconds",
            }:
                raise TensorFlowLiteRuntimeError("tensorflow_options_invalid")
            fixed_defaults = {
                "max_tokens": 512,
                "gpu_layers": 0,
                "context_size": 4096,
            }
            if any(
                type(options.get(name, expected)) is not int
                or options.get(name, expected) != expected
                for name, expected in fixed_defaults.items()
            ):
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_generation_options_unsupported"
                )
            threads = options.get("threads", 4)
            if type(threads) is not int or not 1 <= threads <= 8:
                raise TensorFlowLiteRuntimeError("tensorflow_threads_invalid")
            timeout = options.get("timeout_seconds", 300.0)
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise TensorFlowLiteRuntimeError("tensorflow_timeout_invalid")
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._SCRIPT,
                    str(model),
                    str(config),
                    str(tokenizer),
                    prompt,
                    str(threads),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise TensorFlowLiteRuntimeError(
                    "tensorflow_response_invalid"
                ) from exc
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
                raise TensorFlowLiteRuntimeError("tensorflow_response_invalid")
            return {
                "embedding": [float(value) for value in embedding],
                "runtime_id": self.runtime_id,
            }
