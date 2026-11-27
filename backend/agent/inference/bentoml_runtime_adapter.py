"""Offline BentoML service driver using a fixed MYAGENT-owned TorchScript service."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import signal
import socket
import subprocess
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class BentoMLRuntimeError(RuntimeError):
    """A bounded BentoML service, model, or inference failure."""

    code = "BENTOML_EXECUTION_FAILED"

    def __init__(self, code: str | RuntimeInferenceFailureCode) -> None:
        self.code = code.value if isinstance(code, RuntimeInferenceFailureCode) else code
        super().__init__(self.code)


class BentoMLManagedInferenceAdapter:
    """Serve one local TorchScript encoder through a fixed loopback BentoML service."""

    runtime_id = "bentoml"
    source_repository = "bentoml/BentoML"
    runtime_capabilities = ("bentoml-fixed-service", "torchscript-encoder-embeddings", "loopback-only")
    supported_formats = ("pytorch",)
    supported_tasks = ("embeddings",)
    declared_formats = ("pytorch", "onnx", "tensorflow", "safetensors")
    declared_tasks = ("text_generation", "image_classification", "embeddings")
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_MODEL_BYTES = 8 * 1024 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TOKENIZER_BYTES = 64 * 1024 * 1024
    _MAX_PROMPT_CHARS = 32_000
    _MAX_HTTP_BYTES = 4 * 1024 * 1024
    _MAX_EMBEDDING_DIMENSION = 16_384

    _HEALTH_SCRIPT = (
        "import json,platform,bentoml,torch\n"
        "from tokenizers import Tokenizer\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'bentoml':getattr(bentoml,'__version__','unknown'),"
        "'service_api':callable(bentoml.service),'api_decorator':callable(bentoml.api),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'tokenizer_api':callable(Tokenizer.from_file)}))\n"
    )
    _SERVICE_SOURCE = (
        "import json,math,os\n"
        "import bentoml\n"
        "import torch\n"
        "from tokenizers import Tokenizer\n"
        "@bentoml.service(resources={'cpu':'1'},workers=1,traffic={'timeout':900})\n"
        "class MyAgentEmbeddingService:\n"
        " def __init__(self):\n"
        "  self.config=json.load(open(os.environ['MYAGENT_MODEL_CONFIG'],encoding='utf-8'))\n"
        "  self.tokenizer=Tokenizer.from_file(os.environ['MYAGENT_MODEL_TOKENIZER'])\n"
        "  self.max_length=int(self.config.get('max_position_embeddings',512))\n"
        "  if not 8<=self.max_length<=2048: raise ValueError('bentoml_context_invalid')\n"
        "  torch.set_num_threads(int(os.environ.get('MYAGENT_CPU_THREADS','2')))\n"
        "  self.model=torch.jit.load(os.environ['MYAGENT_MODEL_FILE'],map_location='cpu')\n"
        "  self.model.eval()\n"
        "  args=list(self.model.forward.schema.arguments)[1:]\n"
        "  self.names=[arg.name for arg in args]\n"
        "  if len(self.names) not in (2,3) or self.names[0] not in ('input_ids','input_word_ids') or self.names[1] not in ('attention_mask','input_mask'): raise ValueError('bentoml_forward_signature_unsupported')\n"
        "  if len(self.names)==3 and self.names[2] not in ('token_type_ids','segment_ids'): raise ValueError('bentoml_forward_signature_unsupported')\n"
        " @bentoml.api\n"
        " def embed(self,prompt:str)->dict:\n"
        "  if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>32000: raise ValueError('bentoml_input_invalid')\n"
        "  encoded=self.tokenizer.encode(prompt,add_special_tokens=True)\n"
        "  ids=encoded.ids[:self.max_length]\n"
        "  if not ids: raise ValueError('bentoml_token_count_invalid')\n"
        "  input_ids=torch.tensor([ids],dtype=torch.long,device='cpu')\n"
        "  attention=torch.ones_like(input_ids)\n"
        "  values=[input_ids,attention]\n"
        "  if len(self.names)==3: values.append(torch.zeros_like(input_ids))\n"
        "  with torch.inference_mode(): output=self.model(*values)\n"
        "  if not isinstance(output,torch.Tensor) or output.dtype not in (torch.float16,torch.float32,torch.float64): raise ValueError('bentoml_output_type_unsupported')\n"
        "  if output.ndim==3:\n"
        "   mask=attention.to(dtype=torch.float32).unsqueeze(-1)\n"
        "   output=(output.to(dtype=torch.float32)*mask).sum(dim=1)/mask.sum(dim=1).clamp_min(1.0)\n"
        "  if output.ndim!=2 or output.shape[0]!=1: raise ValueError('bentoml_output_shape_invalid')\n"
        "  embedding=output[0].to(dtype=torch.float64).tolist()\n"
        "  hidden=self.config.get('hidden_size')\n"
        "  if hidden is not None and len(embedding)!=int(hidden): raise ValueError('bentoml_embedding_dimension_invalid')\n"
        "  if not 1<=len(embedding)<=16384 or not all(math.isfinite(v) for v in embedding): raise ValueError('bentoml_embedding_invalid')\n"
        "  return {'embedding':embedding}\n"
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
    def _interpreter(executable: Path) -> tuple[Path, Path]:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or executable.parent.name != "bin"
            or os.name == "nt"
        ):
            raise BentoMLRuntimeError("bentoml_isolated_interpreter_required")
        try:
            interpreter = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            cli = executable.parent / "bentoml"
            if (
                not interpreter.is_file() or not os.access(interpreter, os.X_OK)
                or config.is_symlink() or not config.is_file()
                or cli.is_symlink() or not cli.is_file() or not os.access(cli, os.X_OK)
            ):
                raise ValueError
            return interpreter, cli.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise BentoMLRuntimeError("bentoml_isolated_interpreter_required") from exc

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
            not isinstance(model_path, Path) or not model_path.is_absolute()
            or model_path.is_symlink()
            or cls._has_untrusted_symlink_parent(model_path)
        ):
            raise BentoMLRuntimeError("bentoml_model_path_invalid")
        try:
            root = model_path.resolve(strict=True)
            if not root.is_dir() or root.is_symlink():
                raise ValueError
            model, config, tokenizer = root / "model.pt", root / "config.json", root / "tokenizer.json"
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
            if type(max_length) is not int or not 8 <= max_length <= 2048:
                raise ValueError
            if hidden is not None and (type(hidden) is not int or not 1 <= hidden <= cls._MAX_EMBEDDING_DIMENSION):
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
            raise BentoMLRuntimeError("bentoml_model_artifacts_invalid") from exc

    @staticmethod
    def _free_loopback_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    @classmethod
    def _request_json(
        cls, port: int, path: str, payload: dict[str, Any] | None = None,
        *, timeout_seconds: float = 5.0,
    ) -> dict[str, Any]:
        body = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}", data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
                raw = response.read(cls._MAX_HTTP_BYTES + 1)
            if len(raw) > cls._MAX_HTTP_BYTES:
                raise BentoMLRuntimeError("bentoml_http_response_too_large")
            result = json.loads(raw.decode("utf-8"))
            if not isinstance(result, dict):
                raise TypeError
            return result
        except BentoMLRuntimeError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError) as exc:
            raise BentoMLRuntimeError("bentoml_http_response_invalid") from exc

    @staticmethod
    def _ready(port: int) -> bool:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/readyz", timeout=1.0) as response:
                response.read(1024)
                return response.status == 200
        except OSError:
            return False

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

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        if not self._host_supported():
            return RuntimeInferenceHealth(self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED")
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE")
        process = None
        try:
            interpreter, cli = self._interpreter(executable)
            del cli
            process = await asyncio.create_subprocess_exec(
                str(interpreter), "-c", self._HEALTH_SCRIPT,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                cwd=str(interpreter.parent), env={
                    "PATH": str(interpreter.parent) + os.pathsep + "/usr/bin:/bin",
                    "HOME": str(Path.home()), "PYTHONNOUSERSITE": "1",
                    "PYTHONDONTWRITEBYTECODE": "1", "CUDA_VISIBLE_DEVICES": "",
                }, start_new_session=True,
            )
            try:
                assert process.stdout is not None
                raw = await asyncio.wait_for(process.stdout.read(16 * 1024 + 1), timeout=15)
                if len(raw) > 16 * 1024:
                    await self._terminate(process)
                    raise ValueError("bentoml_health_output_too_large")
                return_code = await asyncio.wait_for(process.wait(), timeout=15)
            except TimeoutError:
                await self._terminate(process)
                raise
            payload = json.loads(raw.decode("utf-8"))
            healthy = (
                return_code == 0 and isinstance(payload, dict)
                and payload.get("system") == "Linux"
                and payload.get("machine") in {"x86_64", "AMD64"}
                and isinstance(payload.get("bentoml"), str)
                and payload.get("service_api") is True
                and payload.get("api_decorator") is True
                and payload.get("tokenizer_api") is True
            )
            return RuntimeInferenceHealth(
                self.runtime_id, healthy, healthy,
                "BENTOML_FIXED_SERVICE_ENVIRONMENT_READY" if healthy else "BENTOML_IMPORT_PROBE_FAILED",
            )
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, RuntimeError, UnicodeError, TypeError):
            return RuntimeInferenceHealth(self.runtime_id, False, False, "BENTOML_HEALTH_PROBE_FAILED")
        finally:
            if process is not None and process.returncode is None:
                await self._terminate(process)

    async def embed_text(
        self, *, executable: Path, model_path: Path, text: str,
        cpu_threads: int = 2, timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip() or len(text) > self._MAX_PROMPT_CHARS:
            raise BentoMLRuntimeError("bentoml_input_text_invalid")
        if (
            isinstance(cpu_threads, bool) or not isinstance(cpu_threads, int)
            or not 1 <= cpu_threads <= 8
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(float(timeout_seconds))
            or not 10 <= timeout_seconds <= 900
        ):
            raise BentoMLRuntimeError("bentoml_execution_options_invalid")
        if not self._host_supported():
            raise BentoMLRuntimeError(RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED)
        interpreter, cli = self._interpreter(executable)
        model, config, tokenizer = self._model_artifacts(model_path)
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=1.0)
        except TimeoutError as exc:
            raise BentoMLRuntimeError(RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED) from exc
        process = None
        try:
            with tempfile.TemporaryDirectory(prefix="myagent-bentoml-") as temporary:
                service_dir = Path(temporary)
                (service_dir / "service.py").write_text(self._SERVICE_SOURCE, encoding="utf-8")
                port = self._free_loopback_port()
                environment = {
                    "PATH": str(interpreter.parent) + os.pathsep + "/usr/bin:/bin",
                    "HOME": str(Path.home()), "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
                    "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTHONUNBUFFERED": "1", "CUDA_VISIBLE_DEVICES": "",
                    "OMP_NUM_THREADS": str(cpu_threads), "OMP_THREAD_LIMIT": str(cpu_threads),
                    "MYAGENT_MODEL_FILE": str(model), "MYAGENT_MODEL_CONFIG": str(config),
                    "MYAGENT_MODEL_TOKENIZER": str(tokenizer),
                    "MYAGENT_CPU_THREADS": str(cpu_threads),
                }
                process = await asyncio.create_subprocess_exec(
                    str(cli), "serve", "service:MyAgentEmbeddingService",
                    "--host", "127.0.0.1", "--port", str(port),
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, cwd=str(service_dir), env=environment,
                    start_new_session=True,
                )
                deadline = asyncio.get_running_loop().time() + float(timeout_seconds)
                ready = False
                while asyncio.get_running_loop().time() < deadline:
                    if process.returncode is not None:
                        raise BentoMLRuntimeError("bentoml_service_start_failed")
                    ready = await asyncio.to_thread(self._ready, port)
                    if ready:
                        break
                    await asyncio.sleep(0.2)
                if not ready:
                    raise BentoMLRuntimeError("bentoml_service_start_timeout")
                remaining = max(
                    1.0, deadline - asyncio.get_running_loop().time()
                )
                response = await asyncio.to_thread(
                    self._request_json, port, "/embed", {"prompt": text},
                    timeout_seconds=min(900.0, remaining),
                )
                embedding = response.get("embedding")
                if (
                    not isinstance(embedding, list)
                    or not 1 <= len(embedding) <= self._MAX_EMBEDDING_DIMENSION
                    or any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) for value in embedding)
                ):
                    raise BentoMLRuntimeError("bentoml_embedding_response_invalid")
                return {
                    "status": "completed", "runtime_id": self.runtime_id,
                    "task": "embeddings", "embedding": [float(value) for value in embedding],
                    "dimensions": len(embedding),
                }
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except BentoMLRuntimeError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError, UnicodeError, TypeError) as exc:
            if process is not None:
                await self._terminate(process)
            raise BentoMLRuntimeError("bentoml_inference_failed") from exc
        finally:
            if process is not None and process.returncode is None:
                await self._terminate(process)
            self._semaphore.release()

    async def generate(
        self, *, executable: Path, model_path: Path, prompt: str, options: dict[str, Any]
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise BentoMLRuntimeError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
