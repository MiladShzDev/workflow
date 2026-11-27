"""Offline PaddleNLP BERT-style text embeddings on Linux x86_64 CPU."""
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


class PaddleNlpRuntimeError(RuntimeError):
    """A bounded PaddleNLP model, environment, or execution failure."""

    code = "PADDLENLP_EXECUTION_FAILED"


class PaddleNlpManagedInferenceAdapter:
    """Run a local PaddleNLP AutoModel encoder and return mean-pooled embeddings."""

    runtime_id = "paddlenlp"
    source_repository = "PaddlePaddle/PaddleNLP"
    runtime_capabilities = ("paddlenlp-auto-model-embeddings", "local-only", "cpu")
    supported_formats = ("paddle",)
    supported_tasks = ("embeddings",)
    declared_formats = ("paddle",)
    declared_tasks = (
        "text_generation",
        "text_classification",
        "embeddings",
        "automatic_speech_recognition",
    )
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_PROMPT_CHARS = 32_000
    _MAX_RESULT_BYTES = 1_048_576
    _MAX_MODEL_BYTES = 32 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_EMBEDDING_DIMENSION = 16_384
    _MAX_SEQUENCE_LENGTH = 2048
    _SUPPORTED_MODEL_TYPES = frozenset({"bert", "ernie"})

    _INFERENCE_SCRIPT = (
        "import json,math,sys\n"
        "import paddle\n"
        "from paddlenlp.transformers import AutoModel,AutoTokenizer\n"
        "model_path,prompt=sys.argv[1:3]\n"
        "max_length=int(sys.argv[3]); threads=int(sys.argv[4])\n"
        "config=json.load(open(model_path+'/model_config.json',encoding='utf-8'))\n"
        "if config.get('model_type') not in ('bert','ernie'): "
        "raise ValueError('paddlenlp_model_type_unsupported')\n"
        "max_length=min(max_length,int(config.get("
        "'max_position_embeddings',max_length)))\n"
        "paddle.set_device('cpu')\n"
        "paddle.set_num_threads(threads)\n"
        "tokenizer=AutoTokenizer.from_pretrained(model_path,from_hf_hub=False)\n"
        "model=AutoModel.from_pretrained(model_path,from_hf_hub=False)\n"
        "model.eval()\n"
        "encoded=tokenizer(prompt,max_length=max_length,truncation=True,"
        "return_attention_mask=True,return_tensors='pd')\n"
        "if 'input_ids' not in encoded: "
        "raise ValueError('paddlenlp_input_contract_invalid')\n"
        "mask=encoded.get('attention_mask')\n"
        "if mask is None: mask=paddle.ones_like(encoded['input_ids'])\n"
        "with paddle.no_grad(): output=model(**encoded)\n"
        "hidden=output[0] if isinstance(output,(tuple,list)) else "
        "getattr(output,'last_hidden_state',None)\n"
        "if hidden is None or len(hidden.shape)!=3: "
        "raise ValueError('paddlenlp_output_contract_unsupported')\n"
        "if hidden.shape[0]!=1 or hidden.shape[1]!=encoded['input_ids'].shape[1] "
        "or hidden.shape[1]>max_length or hidden.shape[2]<1 or hidden.shape[2]>16384: "
        "raise ValueError('paddlenlp_output_shape_invalid')\n"
        "if hidden.shape[2]!=int(config.get('hidden_size',hidden.shape[2])): "
        "raise ValueError('paddlenlp_embedding_dimension_invalid')\n"
        "weights=mask.astype('float32').unsqueeze(-1)\n"
        "pooled=(hidden.astype('float32')*weights).sum(axis=1)/"
        "paddle.clip(weights.sum(axis=1),min=1.0)\n"
        "embedding=pooled[0].numpy().astype('float64').tolist()\n"
        "if not embedding or not all(math.isfinite(float(v)) for v in embedding): "
        "raise ValueError('paddlenlp_embedding_invalid')\n"
        "print(json.dumps({'embedding':embedding},allow_nan=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,paddle,paddlenlp\n"
        "paddle.set_device('cpu')\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'paddle':getattr(paddle,'__version__','unknown'),"
        "'paddlenlp':getattr(paddlenlp,'__version__','unknown'),"
        "'device':paddle.device.get_device()}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "paddle" and task == "embeddings"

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
            or executable.parent.name != "bin"
            or os.name == "nt"
        ):
            raise PaddleNlpRuntimeError("paddlenlp_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise PaddleNlpRuntimeError(
                    "paddlenlp_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise PaddleNlpRuntimeError(
                "paddlenlp_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise PaddleNlpRuntimeError("paddlenlp_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise PaddleNlpRuntimeError("paddlenlp_model_path_invalid")
            config = model / "model_config.json"
            weights = model / "model_state.pdparams"
            tokenizer_config = model / "tokenizer_config.json"
            tokenizer_assets = (
                model / "tokenizer.json",
                model / "vocab.txt",
                model / "sentencepiece.bpe.model",
            )
            required = (config, weights, tokenizer_config)
            if any(item.is_symlink() for item in (*required, *tokenizer_assets)):
                raise PaddleNlpRuntimeError("paddlenlp_model_symlink_rejected")
            if (
                not config.is_file()
                or not 1 <= config.stat().st_size <= cls._MAX_CONFIG_BYTES
                or not weights.is_file()
                or not 1 <= weights.stat().st_size <= cls._MAX_MODEL_BYTES
                or not tokenizer_config.is_file()
                or not 1 <= tokenizer_config.stat().st_size <= cls._MAX_CONFIG_BYTES
                or not any(
                    item.is_file()
                    and 1 <= item.stat().st_size <= cls._MAX_TOKENIZER_BYTES
                    for item in tokenizer_assets
                )
            ):
                raise PaddleNlpRuntimeError("paddlenlp_model_artifacts_invalid")
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer_config.read_text(encoding="utf-8"))
            if (
                not isinstance(config_data, dict)
                or config_data.get("model_type") not in cls._SUPPORTED_MODEL_TYPES
                or (
                    "hidden_size" in config_data
                    and (
                        type(config_data["hidden_size"]) is not int
                        or not 1 <= config_data["hidden_size"] <= (
                            cls._MAX_EMBEDDING_DIMENSION
                        )
                    )
                )
                or (
                    "max_position_embeddings" in config_data
                    and (
                        type(config_data["max_position_embeddings"]) is not int
                        or not 8 <= config_data["max_position_embeddings"] <= (
                            cls._MAX_SEQUENCE_LENGTH
                        )
                    )
                )
                or not isinstance(tokenizer_data, dict)
            ):
                raise PaddleNlpRuntimeError("paddlenlp_model_metadata_invalid")
            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= cls._MAX_MODEL_FILES:
                    raise PaddleNlpRuntimeError("paddlenlp_model_file_limit_exceeded")
                if item.is_symlink():
                    raise PaddleNlpRuntimeError("paddlenlp_model_symlink_rejected")
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > cls._MAX_MODEL_BYTES:
                        raise PaddleNlpRuntimeError(
                            "paddlenlp_model_size_limit_exceeded"
                        )
            return model
        except PaddleNlpRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, UnicodeError) as exc:
            raise PaddleNlpRuntimeError("paddlenlp_model_artifacts_invalid") from exc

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
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK": "True",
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
        self,
        *,
        executable: Path,
        script: str,
        arguments: tuple[str, ...],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                str(executable),
                "-c",
                script,
                *arguments,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                cwd=str(executable.parent),
                env=self._environment(executable),
                start_new_session=True,
            )
            assert process.stdout is not None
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
                    raise PaddleNlpRuntimeError("paddlenlp_response_too_large")
                chunks.append(chunk)
            await asyncio.wait_for(process.wait(), timeout=max(
                0.1, deadline - asyncio.get_running_loop().time()
            ))
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise PaddleNlpRuntimeError("paddlenlp_inference_timeout") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except PaddleNlpRuntimeError:
            if process is not None and process.returncode is None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None and process.returncode is None:
                await self._terminate(process)
            raise PaddleNlpRuntimeError("paddlenlp_process_start_failed") from exc
        if process is None or process.returncode != 0:
            raise PaddleNlpRuntimeError("paddlenlp_inference_failed")
        try:
            result = json.loads(b"".join(chunks).decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            raise PaddleNlpRuntimeError("paddlenlp_response_invalid") from exc
        if not isinstance(result, dict):
            raise PaddleNlpRuntimeError("paddlenlp_response_invalid")
        return result

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        try:
            if not self._host_supported() or not isinstance(executable, Path):
                raise PaddleNlpRuntimeError("paddlenlp_host_unsupported")
            interpreter = self._interpreter(executable)
            result = await self._run(
                executable=interpreter,
                script=self._HEALTH_SCRIPT,
                arguments=(),
                timeout_seconds=10.0,
            )
            if (
                result.get("system") != "Linux"
                or str(result.get("machine", "")).lower() not in {"x86_64", "amd64"}
                or result.get("device") != "cpu"
            ):
                raise PaddleNlpRuntimeError("paddlenlp_health_probe_invalid")
        except asyncio.CancelledError:
            raise
        except (PaddleNlpRuntimeError, OSError, ValueError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "PADDLENLP_HEALTH_PROBE_FAILED"
            )
        return RuntimeInferenceHealth(
            self.runtime_id, True, True, "RUNTIME_HEALTHY_MODEL_NOT_PROBED"
        )

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        if (
            not isinstance(prompt, str)
            or not prompt.strip()
            or len(prompt) > self._MAX_PROMPT_CHARS
            or "\x00" in prompt
        ):
            raise PaddleNlpRuntimeError("paddlenlp_prompt_invalid")
        if not isinstance(options, dict):
            raise PaddleNlpRuntimeError("paddlenlp_options_invalid")
        if set(options) - {
            "max_tokens",
            "threads",
            "gpu_layers",
            "context_size",
            "timeout_seconds",
        }:
            raise PaddleNlpRuntimeError("paddlenlp_options_unsupported")
        max_tokens = options.get("max_tokens", 512)
        threads = options.get("threads", 4)
        gpu_layers = options.get("gpu_layers", 0)
        context_size = options.get("context_size", 512)
        if (
            isinstance(max_tokens, bool)
            or not isinstance(max_tokens, int)
            or max_tokens != 512
            or isinstance(threads, bool)
            or not isinstance(threads, int)
            or not 1 <= threads <= 16
            or isinstance(gpu_layers, bool)
            or not isinstance(gpu_layers, int)
            or gpu_layers != 0
            or isinstance(context_size, bool)
            or not isinstance(context_size, int)
            or not 8 <= context_size <= 4096
        ):
            raise PaddleNlpRuntimeError("paddlenlp_options_unsupported")
        timeout_seconds = options.get("timeout_seconds", 600.0)
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 1800
        ):
            raise PaddleNlpRuntimeError("paddlenlp_deadline_invalid")
        if not self._host_supported():
            raise PaddleNlpRuntimeError("paddlenlp_host_unsupported")
        interpreter = self._interpreter(executable)
        model = self._model_directory(model_path)
        async with self._semaphore:
            result = await self._run(
                executable=interpreter,
                script=self._INFERENCE_SCRIPT,
                arguments=(
                    str(model),
                    prompt,
                    str(min(context_size, self._MAX_SEQUENCE_LENGTH)),
                    str(threads),
                ),
                timeout_seconds=float(timeout_seconds),
            )
        embedding = result.get("embedding")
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
            raise PaddleNlpRuntimeError("paddlenlp_embedding_invalid")
        payload = {"embedding": embedding}
        return {
            "status": "completed",
            "response": json.dumps(payload, separators=(",", ":"), allow_nan=False),
            "embedding": embedding,
            "model_path": str(model),
        }
