"""Offline, safetensors-only DeepSpeed inference driver for Linux CUDA."""
from __future__ import annotations

import json
import math
import os
import platform
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)
from agent.inference.transformers_runtime_adapter import (
    TransformersManagedRuntimeInferenceAdapter,
    TransformersRuntimeError,
)


class DeepSpeedRuntimeError(RuntimeError):
    code = "DEEPSPEED_EXECUTION_FAILED"


class DeepSpeedManagedRuntimeInferenceAdapter(TransformersManagedRuntimeInferenceAdapter):
    """Run supported GPT-2-family causal LMs through DeepSpeed on one CUDA GPU."""

    runtime_id = "deepspeed"
    source_repository = "deepspeedai/DeepSpeed"
    runtime_capabilities = (
        "deepspeed-inference",
        "safetensors-only",
        "cuda",
        "single-gpu",
        "gpt2-family-kernel-injection",
    )
    supported_formats = ("safetensors",)
    supported_tasks = ("text_generation",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cuda"),
    )
    execution_ready = True
    _SUPPORTED_ARCHITECTURES = frozenset(
        {"GPT2LMHeadModel", "GPTNeoForCausalLM", "GPTJForCausalLM"}
    )
    _MAX_PROMPT_TOKENS = 8192
    _SCRIPT = (
        "import json,sys,torch\n"
        "import deepspeed\n"
        "from transformers import AutoModelForCausalLM,AutoTokenizer\n"
        "model_path,prompt=sys.argv[1:3]\n"
        "max_tokens=int(sys.argv[3]); temperature=float(sys.argv[4]); top_p=float(sys.argv[5])\n"
        "if not torch.cuda.is_available(): raise RuntimeError('cuda_unavailable')\n"
        "with open(model_path+'/config.json',encoding='utf-8') as f: config=json.load(f)\n"
        "architectures=config.get('architectures')\n"
        "if not isinstance(architectures,list) or not architectures or architectures[0] not in "
        "{'GPT2LMHeadModel','GPTNeoForCausalLM','GPTJForCausalLM'}:\n"
        " raise RuntimeError('deepspeed_model_architecture_unsupported')\n"
        "tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True,"
        "trust_remote_code=False,use_fast=True)\n"
        "model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,"
        "trust_remote_code=False,use_safetensors=True,low_cpu_mem_usage=True,"
        "torch_dtype=torch.float16)\n"
        "model.to('cuda'); model.eval()\n"
        "engine=deepspeed.init_inference(model,tensor_parallel={'tp_size':1},"
        "dtype=torch.float16,replace_with_kernel_inject=True)\n"
        "model=engine.module\n"
        "inputs=tokenizer(prompt,return_tensors='pt')\n"
        "prompt_tokens=inputs['input_ids'].shape[-1]\n"
        "context_limit=getattr(model.config,'max_position_embeddings',"
        "getattr(model.config,'n_positions',None))\n"
        "if prompt_tokens>" + str(_MAX_PROMPT_TOKENS) + " or not isinstance(context_limit,int) or "
        "prompt_tokens+max_tokens>context_limit:\n"
        " raise RuntimeError('deepspeed_context_window_exceeded')\n"
        "inputs={key:value.to('cuda') for key,value in inputs.items()}\n"
        "kwargs={'max_new_tokens':max_tokens,'do_sample':temperature>0,'use_cache':True}\n"
        "if tokenizer.eos_token_id is not None: kwargs['pad_token_id']=tokenizer.eos_token_id\n"
        "if temperature>0: kwargs.update({'temperature':temperature,'top_p':top_p})\n"
        "with torch.inference_mode(): output=model.generate(**inputs,**kwargs)\n"
        "text=tokenizer.decode(output[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True)\n"
        "print(json.dumps({'text':text},ensure_ascii=False))\n"
    )
    _HEALTH_SCRIPT = (
        "import accelerate,deepspeed,json,platform,torch,transformers\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'deepspeed':getattr(deepspeed,'__version__','unknown'),"
        "'transformers':getattr(transformers,'__version__','unknown'),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'cuda_available':torch.cuda.is_available(),"
        "'device_count':torch.cuda.device_count()}))\n"
    )

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "safetensors" and task == "text_generation"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
        )

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        try:
            model = TransformersManagedRuntimeInferenceAdapter._model_directory(model_path)
            config = json.loads((model / "config.json").read_text(encoding="utf-8"))
            architectures = config.get("architectures")
            if (
                not isinstance(architectures, list)
                or not architectures
                or not isinstance(architectures[0], str)
                or architectures[0] not in cls._SUPPORTED_ARCHITECTURES
            ):
                raise DeepSpeedRuntimeError("deepspeed_model_architecture_unsupported")
            return model
        except TransformersRuntimeError as exc:
            raise DeepSpeedRuntimeError(str(exc)) from exc
        except (OSError, ValueError, TypeError) as exc:
            raise DeepSpeedRuntimeError("deepspeed_model_metadata_invalid") from exc

    @staticmethod
    def _environment(executable: Path) -> dict[str, str]:
        env = TransformersManagedRuntimeInferenceAdapter._environment(executable)
        env["PATH"] = (
            str(executable.parent)
            + os.pathsep
            + "/usr/local/cuda/bin:/usr/bin:/bin"
        )
        for key in ("CUDA_VISIBLE_DEVICES", "CUDA_HOME", "LD_LIBRARY_PATH"):
            if key in os.environ:
                env[key] = os.environ[key]
        return env

    @staticmethod
    def _options(options: dict[str, Any]) -> tuple[int, float, float, float]:
        if not isinstance(options, dict) or set(options) - {
            "max_tokens", "temperature", "top_p", "timeout_seconds"
        }:
            raise DeepSpeedRuntimeError("deepspeed_options_invalid")
        max_tokens = options.get("max_tokens", 256)
        temperature = options.get("temperature", 0.0)
        top_p = options.get("top_p", 1.0)
        timeout = options.get("timeout_seconds", 900.0)
        if (
            isinstance(max_tokens, bool)
            or not isinstance(max_tokens, int)
            or not 1 <= max_tokens <= 2048
        ):
            raise DeepSpeedRuntimeError("deepspeed_max_tokens_invalid")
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
                raise DeepSpeedRuntimeError(f"deepspeed_{name}_invalid")
        return max_tokens, float(temperature), float(top_p), float(timeout)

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
                raise DeepSpeedRuntimeError("deepspeed_host_unsupported")
            if not isinstance(prompt, str) or not prompt.strip():
                raise DeepSpeedRuntimeError("deepspeed_prompt_invalid")
            if len(prompt) > self._MAX_PROMPT_CHARS:
                raise DeepSpeedRuntimeError("deepspeed_prompt_too_large")
            max_tokens, temperature, top_p, timeout = self._options(options)
            try:
                interpreter = TransformersManagedRuntimeInferenceAdapter._interpreter(
                    executable
                )
                model = self._model_directory(model_path)
                raw = await self._run(
                    [
                        str(interpreter), "-c", self._SCRIPT, str(model), prompt,
                        str(max_tokens), str(temperature), str(top_p),
                    ],
                    executable=interpreter,
                    timeout_seconds=timeout,
                )
            except TransformersRuntimeError as exc:
                raise DeepSpeedRuntimeError(str(exc)) from exc
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise DeepSpeedRuntimeError("deepspeed_response_invalid") from exc
            if not isinstance(result, dict) or not isinstance(result.get("text"), str):
                raise DeepSpeedRuntimeError("deepspeed_response_invalid")
            return {"text": result["text"], "runtime_id": self.runtime_id}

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
            interpreter = TransformersManagedRuntimeInferenceAdapter._interpreter(
                executable
            )
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=interpreter,
                timeout_seconds=30.0,
            )
            result = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(result, dict)
                and result.get("system") == "Linux"
                and result.get("machine") in {"x86_64", "AMD64"}
                and isinstance(result.get("deepspeed"), str)
                and isinstance(result.get("transformers"), str)
                and isinstance(result.get("accelerate"), str)
                and isinstance(result.get("torch"), str)
                and result.get("cuda_available") is True
                and type(result.get("device_count")) is int
                and result.get("device_count", 0) > 0
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "DEEPSPEED_CUDA_ENVIRONMENT_READY"
                if healthy else "DEEPSPEED_CUDA_ENVIRONMENT_UNAVAILABLE",
            )
        except (TransformersRuntimeError, OSError, ValueError, TypeError, UnicodeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "DEEPSPEED_HEALTH_PROBE_FAILED"
            )


__all__ = ["DeepSpeedManagedRuntimeInferenceAdapter", "DeepSpeedRuntimeError"]
