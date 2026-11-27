"""Offline TorchScript BERT-style embeddings driver for macOS arm64 CPU."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import signal
import subprocess
import zipfile
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class PyTorchRuntimeError(RuntimeError):
    """A bounded PyTorch environment, model, or execution failure."""

    code = "PYTORCH_EXECUTION_FAILED"


class PyTorchManagedInferenceAdapter:
    """Run a local TorchScript text encoder with Tokenizers on Apple Silicon CPU."""

    runtime_id = "pytorch"
    source_repository = "pytorch/pytorch"
    runtime_capabilities = ("torchscript-encoder-embeddings", "tokenizers-json", "cpu")
    supported_formats = ("pytorch",)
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
    _MAX_SEQUENCE_LENGTH = 2048

    _SCRIPT = (
        "import json,sys,math\n"
        "import torch\n"
        "from tokenizers import Tokenizer\n"
        "model_path,config_path,tokenizer_path,prompt=sys.argv[1:5]\n"
        "threads=int(sys.argv[5])\n"
        "config=json.load(open(config_path,encoding='utf-8'))\n"
        "tokenizer=Tokenizer.from_file(tokenizer_path)\n"
        "max_length=int(config.get('max_position_embeddings',512))\n"
        "if not 8<=max_length<=2048: raise ValueError('pytorch_context_invalid')\n"
        "encoded=tokenizer.encode(prompt,add_special_tokens=True)\n"
        "ids=encoded.ids[:max_length]\n"
        "if not ids: raise ValueError('pytorch_token_count_invalid')\n"
        "model=torch.jit.load(model_path,map_location='cpu')\n"
        "model.eval()\n"
        "args=list(model.forward.schema.arguments)[1:]\n"
        "names=[arg.name for arg in args]\n"
        "if len(names) not in (2,3) or names[0] not in ('input_ids','input_word_ids') "
        "or names[1] not in ('attention_mask','input_mask'): "
        "raise ValueError('pytorch_forward_signature_unsupported')\n"
        "if len(names)==3 and names[2] not in ('token_type_ids','segment_ids'): "
        "raise ValueError('pytorch_forward_signature_unsupported')\n"
        "torch.set_num_threads(threads)\n"
        "input_ids=torch.tensor([ids],dtype=torch.long,device='cpu')\n"
        "attention=torch.ones_like(input_ids)\n"
        "inputs=[input_ids,attention]\n"
        "if len(names)==3: inputs.append(torch.zeros_like(input_ids))\n"
        "with torch.inference_mode(): output=model(*inputs)\n"
        "if not isinstance(output,torch.Tensor): "
        "raise ValueError('pytorch_output_type_unsupported')\n"
        "if output.dtype not in (torch.float16,torch.float32,torch.float64): "
        "raise ValueError('pytorch_output_dtype_unsupported')\n"
        "if output.ndim==3:\n"
        " mask=attention.to(dtype=torch.float32).unsqueeze(-1)\n"
        " output=(output.to(dtype=torch.float32)*mask).sum(dim=1)/"
        "mask.sum(dim=1).clamp_min(1.0)\n"
        "if output.ndim!=2 or output.shape[0]!=1: "
        "raise ValueError('pytorch_output_shape_invalid')\n"
        "embedding=output[0].to(dtype=torch.float64).tolist()\n"
        "hidden=config.get('hidden_size')\n"
        "if hidden is not None and len(embedding)!=int(hidden): "
        "raise ValueError('pytorch_embedding_dimension_invalid')\n"
        "if not 1<=len(embedding)<=16384 or not all(math.isfinite(v) for v in embedding): "
        "raise ValueError('pytorch_embedding_invalid')\n"
        "print(json.dumps({'embedding':embedding},allow_nan=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import json,platform,torch\n"
        "from tokenizers import Tokenizer\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'cpu':torch.device('cpu').type=='cpu',"
        "'jit_load':callable(torch.jit.load),"
        "'inference_mode':callable(torch.inference_mode)}))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "pytorch" and task == "embeddings"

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
            raise PyTorchRuntimeError("pytorch_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise PyTorchRuntimeError("pytorch_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise PyTorchRuntimeError(
                "pytorch_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_artifacts(cls, model_path: Path) -> tuple[Path, Path, Path]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise PyTorchRuntimeError("pytorch_model_path_invalid")
        try:
            root = model_path.resolve(strict=True)
            if not root.is_dir():
                raise PyTorchRuntimeError("pytorch_model_path_invalid")
            model = root / "model.pt"
            config = root / "config.json"
            tokenizer = root / "tokenizer.json"
            if any(item.is_symlink() for item in (model, config, tokenizer)):
                raise PyTorchRuntimeError("pytorch_model_symlink_rejected")
            if (
                not model.is_file()
                or model.stat().st_size < 64
                or model.stat().st_size > cls._MAX_MODEL_BYTES
                or not config.is_file()
                or not 1 <= config.stat().st_size <= cls._MAX_CONFIG_BYTES
                or not tokenizer.is_file()
                or not 1 <= tokenizer.stat().st_size <= cls._MAX_TOKENIZER_BYTES
            ):
                raise PyTorchRuntimeError("pytorch_model_artifacts_invalid")
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            if (
                not isinstance(config_data, dict)
                or not isinstance(tokenizer_data, dict)
                or (
                    "max_position_embeddings" in config_data
                    and (
                        type(config_data["max_position_embeddings"]) is not int
                        or not 8 <= config_data["max_position_embeddings"]
                        <= cls._MAX_SEQUENCE_LENGTH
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
                or (
                    "pad_token_id" in config_data
                    and (
                        type(config_data["pad_token_id"]) is not int
                        or config_data["pad_token_id"] < 0
                    )
                )
            ):
                raise PyTorchRuntimeError("pytorch_model_artifacts_invalid")
            total_bytes = 0
            for index, item in enumerate(root.rglob("*")):
                if index >= cls._MAX_MODEL_FILES:
                    raise PyTorchRuntimeError("pytorch_model_file_limit_exceeded")
                if item.is_symlink():
                    raise PyTorchRuntimeError("pytorch_model_symlink_rejected")
                if item.is_file():
                    total_bytes += item.stat().st_size
                    if total_bytes > cls._MAX_MODEL_BYTES:
                        raise PyTorchRuntimeError("pytorch_model_size_limit_exceeded")
            with zipfile.ZipFile(model) as archive:
                names = archive.namelist()
                entries = archive.infolist()
                expanded_size = sum(entry.file_size for entry in entries)
                if (
                    len(names) > cls._MAX_MODEL_FILES
                    or expanded_size > cls._MAX_MODEL_BYTES
                    or any(entry.file_size < 0 for entry in entries)
                    or not any(name.endswith("/data.pkl") for name in names)
                    or not any(name.endswith("/constants.pkl") for name in names)
                    or not any("/code/" in name for name in names)
                ):
                    raise PyTorchRuntimeError("pytorch_torchscript_archive_invalid")
            return model.resolve(), config.resolve(), tokenizer.resolve()
        except PyTorchRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, UnicodeError, zipfile.BadZipFile) as exc:
            raise PyTorchRuntimeError("pytorch_model_artifacts_invalid") from exc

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
            "PYTORCH_ENABLE_MPS_FALLBACK": "0",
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
                    await self._terminate(process)
                    raise PyTorchRuntimeError("pytorch_response_too_large")
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise PyTorchRuntimeError("pytorch_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise PyTorchRuntimeError("pytorch_timeout_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except PyTorchRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise PyTorchRuntimeError("pytorch_process_start_failed") from exc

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
                and isinstance(result.get("torch"), str)
                and result.get("cpu") is True
                and result.get("jit_load") is True
                and result.get("inference_mode") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "PYTORCH_CPU_ENVIRONMENT_READY"
                if healthy
                else "PYTORCH_IMPORT_PROBE_FAILED",
            )
        except (
            PyTorchRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
            TypeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "PYTORCH_HEALTH_PROBE_FAILED"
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
                raise PyTorchRuntimeError("pytorch_host_unsupported")
            interpreter = self._interpreter(executable)
            model, config, tokenizer = self._model_artifacts(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise PyTorchRuntimeError("pytorch_prompt_invalid")
            if not isinstance(options, dict) or set(options) - {
                "threads", "timeout_seconds", "max_tokens", "gpu_layers",
                "context_size",
            }:
                raise PyTorchRuntimeError("pytorch_options_invalid")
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
                raise PyTorchRuntimeError("pytorch_generation_options_unsupported")
            threads = options.get("threads", 4)
            if type(threads) is not int or not 1 <= threads <= 8:
                raise PyTorchRuntimeError("pytorch_threads_invalid")
            timeout = options.get("timeout_seconds", 300.0)
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise PyTorchRuntimeError("pytorch_timeout_invalid")
            raw = await self._run(
                [
                    str(interpreter), "-c", self._SCRIPT, str(model), str(config),
                    str(tokenizer), prompt, str(threads),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise PyTorchRuntimeError("pytorch_response_invalid") from exc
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
                raise PyTorchRuntimeError("pytorch_response_invalid")
            return {
                "embedding": [float(value) for value in embedding],
                "runtime_id": self.runtime_id,
            }
