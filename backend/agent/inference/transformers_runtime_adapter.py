"""Offline, safetensors-only Transformers causal-LM driver."""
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


class TransformersRuntimeError(RuntimeError):
    code = "TRANSFORMERS_EXECUTION_FAILED"


class TransformersManagedRuntimeInferenceAdapter:
    """Run a local causal LM through Transformers on Linux x86_64 CPU only."""

    runtime_id = "transformers"
    source_repository = "huggingface/transformers"
    runtime_capabilities = ("transformers-causal-lm", "safetensors-only", "cpu")
    supported_formats = ("safetensors",)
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
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _SCRIPT = (
        "import json,sys,torch\n"
        "from transformers import AutoModelForCausalLM,AutoTokenizer\n"
        "model_path,prompt=sys.argv[1:3]\n"
        "max_tokens=int(sys.argv[3]); temperature=float(sys.argv[4]); "
        "top_p=float(sys.argv[5])\n"
        "tokenizer=AutoTokenizer.from_pretrained("
        "model_path,local_files_only=True,trust_remote_code=False,use_fast=True)\n"
        "model=AutoModelForCausalLM.from_pretrained("
        "model_path,local_files_only=True,trust_remote_code=False,"
        "use_safetensors=True,low_cpu_mem_usage=True)\n"
        "model.to('cpu'); model.eval()\n"
        "inputs=tokenizer(prompt,return_tensors='pt')\n"
        "kwargs={'max_new_tokens':max_tokens,'do_sample':temperature>0,"
        "'use_cache':True}\n"
        "if tokenizer.eos_token_id is not None: "
        "kwargs['pad_token_id']=tokenizer.eos_token_id\n"
        "if temperature>0: kwargs.update({'temperature':temperature,'top_p':top_p})\n"
        "with torch.inference_mode(): output=model.generate(**inputs,**kwargs)\n"
        "text=tokenizer.decode(output[0,inputs['input_ids'].shape[-1]:],"
        "skip_special_tokens=True)\n"
        "print(json.dumps({'text':text},ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import accelerate,json,platform,torch,transformers\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'transformers':getattr(transformers,'__version__','unknown'),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'accelerate':getattr(accelerate,'__version__','unknown'),"
        "'cpu':torch.device('cpu').type == 'cpu'}))\n"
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
            raise TransformersRuntimeError(
                "transformers_isolated_interpreter_required"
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
                raise TransformersRuntimeError(
                    "transformers_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise TransformersRuntimeError(
                "transformers_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise TransformersRuntimeError("transformers_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise TransformersRuntimeError("transformers_model_path_invalid")
            config = model / "config.json"
            tokenizer = model / "tokenizer.json"
            single = model / "model.safetensors"
            index = model / "model.safetensors.index.json"
            if any(path.is_symlink() for path in (config, tokenizer, single, index)):
                raise TransformersRuntimeError(
                    "transformers_model_symlink_rejected"
                )
            if (
                not config.is_file()
                or not tokenizer.is_file()
                or config.stat().st_size > cls._MAX_CONFIG_BYTES
                or tokenizer.stat().st_size > cls._MAX_TOKENIZER_BYTES
            ):
                raise TransformersRuntimeError("transformers_model_artifacts_invalid")
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            if (
                not isinstance(config_data, dict)
                or not isinstance(config_data.get("model_type"), str)
                or not config_data["model_type"]
                or not isinstance(tokenizer_data, dict)
            ):
                raise TransformersRuntimeError("transformers_model_artifacts_invalid")

            if single.is_file():
                weight_files = {single.name}
                if index.exists():
                    raise TransformersRuntimeError(
                        "transformers_model_weights_ambiguous"
                    )
            elif index.is_file() and not index.is_symlink():
                if index.stat().st_size > cls._MAX_CONFIG_BYTES:
                    raise TransformersRuntimeError(
                        "transformers_model_index_invalid"
                    )
                index_data = json.loads(index.read_text(encoding="utf-8"))
                weight_map = index_data.get("weight_map") if isinstance(
                    index_data, dict
                ) else None
                if not isinstance(weight_map, dict) or not weight_map:
                    raise TransformersRuntimeError(
                        "transformers_model_index_invalid"
                    )
                weight_files = set()
                for filename in weight_map.values():
                    if (
                        not isinstance(filename, str)
                        or Path(filename).name != filename
                        or not filename.endswith(".safetensors")
                    ):
                        raise TransformersRuntimeError(
                            "transformers_model_index_invalid"
                        )
                    weight_files.add(filename)
                if any(not (model / name).is_file() for name in weight_files):
                    raise TransformersRuntimeError(
                        "transformers_model_weights_missing"
                    )
            else:
                raise TransformersRuntimeError(
                    "transformers_safetensors_weights_required"
                )

            total_bytes = 0
            for item_index, item in enumerate(model.rglob("*")):
                if item_index >= 100_000:
                    raise TransformersRuntimeError(
                        "transformers_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise TransformersRuntimeError(
                        "transformers_model_symlink_rejected"
                    )
                if not item.is_file():
                    continue
                total_bytes += item.stat().st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise TransformersRuntimeError(
                        "transformers_model_size_limit_exceeded"
                    )
                if item.suffix.lower() in {".bin", ".pt", ".pth", ".ckpt"}:
                    raise TransformersRuntimeError(
                        "transformers_pickle_weights_rejected"
                    )
            if any(not (model / name).is_file() for name in weight_files):
                raise TransformersRuntimeError(
                    "transformers_model_weights_missing"
                )
            return model
        except TransformersRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as exc:
            raise TransformersRuntimeError(
                "transformers_model_artifacts_invalid"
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
                    raise TransformersRuntimeError(
                        "transformers_output_limit_exceeded"
                    )
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise TransformersRuntimeError("transformers_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise TransformersRuntimeError("transformers_deadline_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except TransformersRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise TransformersRuntimeError(
                "transformers_process_start_failed"
            ) from exc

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
                and isinstance(result.get("transformers"), str)
                and isinstance(result.get("torch"), str)
                and isinstance(result.get("accelerate"), str)
                and result.get("cpu") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "TRANSFORMERS_ENVIRONMENT_READY"
                if healthy
                else "TRANSFORMERS_IMPORT_PROBE_FAILED",
            )
        except (
            TransformersRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "TRANSFORMERS_HEALTH_PROBE_FAILED"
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
                raise TransformersRuntimeError("transformers_host_unsupported")
            interpreter = self._interpreter(executable)
            model = self._model_directory(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise TransformersRuntimeError("transformers_prompt_invalid")
            if (
                not isinstance(options, dict)
                or set(options)
                - {"max_tokens", "temperature", "top_p", "timeout_seconds"}
            ):
                raise TransformersRuntimeError("transformers_options_invalid")
            max_tokens = options.get("max_tokens", 256)
            temperature = options.get("temperature", 0.0)
            top_p = options.get("top_p", 1.0)
            timeout = options.get("timeout_seconds", 900.0)
            if (
                isinstance(max_tokens, bool)
                or not isinstance(max_tokens, int)
                or not 1 <= max_tokens <= 4096
            ):
                raise TransformersRuntimeError("transformers_max_tokens_invalid")
            if (
                isinstance(temperature, bool)
                or not isinstance(temperature, (int, float))
                or not math.isfinite(temperature)
                or not 0 <= temperature <= 2
            ):
                raise TransformersRuntimeError("transformers_temperature_invalid")
            if (
                isinstance(top_p, bool)
                or not isinstance(top_p, (int, float))
                or not math.isfinite(top_p)
                or not 0 < top_p <= 1
            ):
                raise TransformersRuntimeError("transformers_top_p_invalid")
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not math.isfinite(timeout)
                or not 1 <= timeout <= 1800
            ):
                raise TransformersRuntimeError("transformers_timeout_invalid")
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._SCRIPT,
                    str(model),
                    prompt,
                    str(max_tokens),
                    str(float(temperature)),
                    str(float(top_p)),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise TransformersRuntimeError(
                    "transformers_response_invalid"
                ) from exc
            if not isinstance(result, dict) or not isinstance(
                result.get("text"), str
            ):
                raise TransformersRuntimeError("transformers_response_invalid")
            return {"text": result["text"], "runtime_id": self.runtime_id}
