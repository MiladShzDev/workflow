"""Offline Ray Core actor driver for trusted local TorchScript text embeddings."""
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
    RuntimeInferenceFailureCode,
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class RayRuntimeError(RuntimeError):
    """A bounded Ray actor, model, or inference failure."""

    code = "RAY_EXECUTION_FAILED"

    def __init__(self, code: str | RuntimeInferenceFailureCode) -> None:
        self.code = code.value if isinstance(code, RuntimeInferenceFailureCode) else code
        super().__init__(self.code)


class RayManagedInferenceAdapter:
    """Run one app-owned Ray actor against a local TorchScript BERT encoder."""

    runtime_id = "ray"
    source_repository = "ray-project/ray"
    runtime_capabilities = ("ray-core-local-actor", "torchscript-encoder-embeddings", "cpu")
    supported_formats = ("pytorch",)
    supported_tasks = ("embeddings",)
    declared_formats = ("pytorch", "tensorflow")
    declared_tasks = ("text_generation", "training", "distributed_inference")
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_MODEL_BYTES = 8 * 1024 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_PROMPT_CHARS = 32_000
    _MAX_OUTPUT_BYTES = 4 * 1024 * 1024
    _MAX_EMBEDDING_DIMENSION = 16_384
    _MAX_SEQUENCE_LENGTH = 2048

    _HEALTH_SCRIPT = (
        "import json,platform,ray,torch\n"
        "from tokenizers import Tokenizer\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'ray':getattr(ray,'__version__','unknown'),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'actor_api':callable(ray.remote),'tokenizer_api':callable(Tokenizer.from_file)}))\n"
    )
    _EMBED_SCRIPT = (
        "import json,math,os,sys,tempfile\n"
        "import ray,torch\n"
        "from tokenizers import Tokenizer\n"
        "model_path,config_path,tokenizer_path,prompt=sys.argv[1:5]\n"
        "threads=int(sys.argv[5])\n"
        "class MyAgentEmbeddingActor:\n"
        " def __init__(self,model_path,config_path,tokenizer_path,threads):\n"
        "  self.config=json.load(open(config_path,encoding='utf-8'))\n"
        "  self.tokenizer=Tokenizer.from_file(tokenizer_path)\n"
        "  self.max_length=int(self.config.get('max_position_embeddings',512))\n"
        "  if not 8<=self.max_length<=2048: raise ValueError('ray_context_invalid')\n"
        "  torch.set_num_threads(threads)\n"
        "  self.model=torch.jit.load(model_path,map_location='cpu')\n"
        "  self.model.eval()\n"
        "  args=list(self.model.forward.schema.arguments)[1:]\n"
        "  self.names=[arg.name for arg in args]\n"
        "  if len(self.names) not in (2,3) or self.names[0] not in ('input_ids','input_word_ids') or self.names[1] not in ('attention_mask','input_mask'): raise ValueError('ray_forward_signature_unsupported')\n"
        "  if len(self.names)==3 and self.names[2] not in ('token_type_ids','segment_ids'): raise ValueError('ray_forward_signature_unsupported')\n"
        " def embed(self,text):\n"
        "  encoded=self.tokenizer.encode(text,add_special_tokens=True)\n"
        "  ids=encoded.ids[:self.max_length]\n"
        "  if not ids: raise ValueError('ray_token_count_invalid')\n"
        "  input_ids=torch.tensor([ids],dtype=torch.long,device='cpu')\n"
        "  attention=torch.ones_like(input_ids)\n"
        "  values=[input_ids,attention]\n"
        "  if len(self.names)==3: values.append(torch.zeros_like(input_ids))\n"
        "  with torch.inference_mode(): output=self.model(*values)\n"
        "  if not isinstance(output,torch.Tensor) or output.dtype not in (torch.float16,torch.float32,torch.float64): raise ValueError('ray_output_type_unsupported')\n"
        "  if output.ndim==3:\n"
        "   mask=attention.to(dtype=torch.float32).unsqueeze(-1)\n"
        "   output=(output.to(dtype=torch.float32)*mask).sum(dim=1)/mask.sum(dim=1).clamp_min(1.0)\n"
        "  if output.ndim!=2 or output.shape[0]!=1: raise ValueError('ray_output_shape_invalid')\n"
        "  embedding=output[0].to(dtype=torch.float64).tolist()\n"
        "  hidden=self.config.get('hidden_size')\n"
        "  if hidden is not None and len(embedding)!=int(hidden): raise ValueError('ray_embedding_dimension_invalid')\n"
        "  if not 1<=len(embedding)<=16384 or not all(math.isfinite(v) for v in embedding): raise ValueError('ray_embedding_invalid')\n"
        "  return embedding\n"
        "temp_root=tempfile.TemporaryDirectory(prefix='myagent-ray-')\n"
        "actor=None\n"
        "try:\n"
        " ray.init(address='local',_node_ip_address='127.0.0.1',dashboard_host='127.0.0.1',"
        "num_cpus=1,object_store_memory=100*1024*1024,include_dashboard=False,"
        "log_to_driver=False,ignore_reinit_error=False,"
        "_temp_dir=temp_root.name)\n"
        " Actor=ray.remote(MyAgentEmbeddingActor)\n"
        " actor=Actor.options(num_cpus=1,max_restarts=0,max_task_retries=0).remote(model_path,config_path,tokenizer_path,threads)\n"
        " embedding=ray.get(actor.embed.remote(prompt),timeout=840)\n"
        " print(json.dumps({'embedding':embedding},allow_nan=False))\n"
        "finally:\n"
        " try:\n"
        "  if actor is not None: ray.kill(actor,no_restart=True)\n"
        " finally:\n"
        "  try:\n"
        "   if ray.is_initialized(): ray.shutdown()\n"
        "  finally:\n"
        "   temp_root.cleanup()\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "pytorch" and task == "embeddings"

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
            raise RayRuntimeError("ray_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise RayRuntimeError("ray_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise RayRuntimeError("ray_isolated_interpreter_required") from exc

    @staticmethod
    def _has_untrusted_symlink_parent(path: Path) -> bool:
        macos_var_alias = (
            platform.system() == "Darwin"
            and Path("/var").is_symlink()
            and Path("/var").resolve(strict=True) == Path("/private/var")
        )
        return any(
            parent.is_symlink()
            and not (macos_var_alias and parent == Path("/var"))
            for parent in path.parents
        )

    @classmethod
    def _model_artifacts(cls, model_path: Path) -> tuple[Path, Path, Path]:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
            or cls._has_untrusted_symlink_parent(model_path)
        ):
            raise RayRuntimeError("ray_model_path_invalid")
        try:
            root = model_path.resolve(strict=True)
            if not root.is_dir() or root.is_symlink():
                raise ValueError
            model, config, tokenizer = (
                root / "model.pt", root / "config.json", root / "tokenizer.json"
            )
            if any(item.is_symlink() for item in (model, config, tokenizer)):
                raise ValueError
            if (
                not model.is_file() or not 64 <= model.stat().st_size <= cls._MAX_MODEL_BYTES
                or not config.is_file() or not 1 <= config.stat().st_size <= cls._MAX_CONFIG_BYTES
                or not tokenizer.is_file() or not 1 <= tokenizer.stat().st_size <= cls._MAX_TOKENIZER_BYTES
            ):
                raise ValueError
            config_data = json.loads(config.read_text(encoding="utf-8"))
            tokenizer_data = json.loads(tokenizer.read_text(encoding="utf-8"))
            if not isinstance(config_data, dict) or not isinstance(tokenizer_data, dict):
                raise TypeError
            max_length = config_data.get("max_position_embeddings", 512)
            hidden = config_data.get("hidden_size")
            if (
                type(max_length) is not int or not 8 <= max_length <= cls._MAX_SEQUENCE_LENGTH
                or (hidden is not None and (type(hidden) is not int or not 1 <= hidden <= cls._MAX_EMBEDDING_DIMENSION))
            ):
                raise ValueError
            total = 0
            for index, item in enumerate(root.rglob("*")):
                if index >= cls._MAX_MODEL_FILES or item.is_symlink():
                    raise ValueError
                if item.is_file():
                    total += item.stat().st_size
                    if total > cls._MAX_MODEL_BYTES:
                        raise ValueError
            with zipfile.ZipFile(model) as archive:
                names = archive.namelist()
                entries = archive.infolist()
                if (
                    len(names) > cls._MAX_MODEL_FILES
                    or sum(entry.file_size for entry in entries) > cls._MAX_MODEL_BYTES
                    or any(entry.file_size < 0 for entry in entries)
                    or not any(name.endswith("/data.pkl") for name in names)
                    or not any(name.endswith("/constants.pkl") for name in names)
                    or not any("/code/" in name for name in names)
                ):
                    raise ValueError
            return model.resolve(strict=True), config.resolve(strict=True), tokenizer.resolve(strict=True)
        except (OSError, RuntimeError, ValueError, UnicodeError, TypeError, zipfile.BadZipFile) as exc:
            raise RayRuntimeError("ray_model_artifacts_invalid") from exc

    @staticmethod
    def _environment(executable: Path) -> dict[str, str]:
        return {
            "PATH": str(executable.parent) + os.pathsep + "/usr/bin:/bin",
            "HOME": str(Path.home()),
            "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "CUDA_VISIBLE_DEVICES": "",
            "NVIDIA_VISIBLE_DEVICES": "void",
            "OMP_NUM_THREADS": "2",
            "OMP_THREAD_LIMIT": "2",
            "RAY_USAGE_STATS_ENABLED": "0",
            "RAY_DEDUP_LOGS": "0",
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
            await asyncio.wait_for(process.wait(), timeout=3.0)
        except TimeoutError:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await process.wait()

    async def _run(self, argv: list[str], *, executable: Path, timeout_seconds: float) -> bytes:
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=str(executable.parent),
                env=self._environment(executable), start_new_session=True,
            )
            assert process.stdout is not None
            deadline = asyncio.get_running_loop().time() + timeout_seconds
            chunks: list[bytes] = []
            total = 0
            while True:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError
                chunk = await asyncio.wait_for(process.stdout.read(64 * 1024), timeout=remaining)
                if not chunk:
                    break
                total += len(chunk)
                if total > self._MAX_OUTPUT_BYTES:
                    raise RayRuntimeError("ray_output_too_large")
                chunks.append(chunk)
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError
            if await asyncio.wait_for(process.wait(), timeout=remaining) != 0:
                raise RayRuntimeError("ray_actor_execution_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise RayRuntimeError(RuntimeInferenceFailureCode.DEADLINE_EXCEEDED) from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except RayRuntimeError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise RayRuntimeError("ray_process_start_failed") from exc

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        if not self._host_supported():
            return RuntimeInferenceHealth(self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED")
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE")
        try:
            interpreter = self._interpreter(executable)
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=interpreter, timeout_seconds=15,
            )
            payload = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(payload, dict) and payload.get("system") == "Linux"
                and payload.get("machine") in {"x86_64", "AMD64"}
                and isinstance(payload.get("ray"), str)
                and payload.get("actor_api") is True
                and payload.get("tokenizer_api") is True
                and isinstance(payload.get("torch"), str)
            )
            return RuntimeInferenceHealth(
                self.runtime_id, healthy, healthy,
                "RAY_LOCAL_ACTOR_ENVIRONMENT_READY" if healthy else "RAY_IMPORT_PROBE_FAILED",
            )
        except (RayRuntimeError, UnicodeError, json.JSONDecodeError, TypeError):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "RAY_HEALTH_PROBE_FAILED")

    async def embed_text(
        self, *, executable: Path, model_path: Path, text: str,
        cpu_threads: int = 2, timeout_seconds: float = 900.0,
    ) -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip() or len(text) > self._MAX_PROMPT_CHARS:
            raise RayRuntimeError("ray_input_text_invalid")
        if (
            isinstance(cpu_threads, bool) or not isinstance(cpu_threads, int)
            or not 1 <= cpu_threads <= 8
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(float(timeout_seconds))
            or not 10 <= timeout_seconds <= 900
        ):
            raise RayRuntimeError("ray_execution_options_invalid")
        if not self._host_supported():
            raise RayRuntimeError(RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED)
        interpreter = self._interpreter(executable)
        model, config, tokenizer = self._model_artifacts(model_path)
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=1.0)
        except TimeoutError as exc:
            raise RayRuntimeError(RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED) from exc
        try:
            raw = await self._run(
                [
                    str(interpreter), "-c", self._EMBED_SCRIPT, str(model),
                    str(config), str(tokenizer), text, str(cpu_threads),
                ],
                executable=interpreter, timeout_seconds=float(timeout_seconds),
            )
            payload = json.loads(raw.decode("utf-8"))
            embedding = payload.get("embedding") if isinstance(payload, dict) else None
            if (
                not isinstance(embedding, list) or not 1 <= len(embedding) <= self._MAX_EMBEDDING_DIMENSION
                or any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) for value in embedding)
            ):
                raise RayRuntimeError("ray_embedding_response_invalid")
            return {
                "status": "completed", "runtime_id": self.runtime_id,
                "task": "embeddings", "embedding": [float(value) for value in embedding],
                "dimensions": len(embedding),
            }
        except RayRuntimeError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError) as exc:
            raise RayRuntimeError("ray_embedding_response_invalid") from exc
        finally:
            self._semaphore.release()

    async def generate(
        self, *, executable: Path, model_path: Path, prompt: str, options: dict[str, Any]
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise RayRuntimeError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
