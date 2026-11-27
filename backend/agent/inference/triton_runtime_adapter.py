"""Offline Triton ONNX embeddings driver with a generated, single-model repository."""
from __future__ import annotations

import asyncio
import json
import math
import os
import platform
import shutil
import signal
import socket
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class TritonRuntimeError(RuntimeError):
    """A bounded Triton server, model, or inference failure."""

    code = "TRITON_EXECUTION_FAILED"

    def __init__(self, code: str | RuntimeInferenceFailureCode) -> None:
        self.code = code.value if isinstance(code, RuntimeInferenceFailureCode) else code
        super().__init__(self.code)


class TritonManagedInferenceAdapter:
    """Serve one local ONNX BERT encoder through Triton's built-in ONNX backend."""

    runtime_id = "triton-inference-server"
    source_repository = "triton-inference-server/server"
    runtime_capabilities = ("triton-onnxruntime-backend", "embeddings", "loopback-only")
    supported_formats = ("onnx",)
    supported_tasks = ("embeddings",)
    declared_formats = ("onnx", "tensorrt", "pytorch", "tensorflow")
    declared_tasks = (
        "text_generation", "image_classification", "object_detection", "embeddings"
    )
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_MODEL_BYTES = 8 * 1024 * 1024 * 1024
    _MAX_SEQUENCE_LENGTH = 2048
    _MAX_HIDDEN_SIZE = 16384
    _MAX_OUTPUT_VALUES = 4 * 1024 * 1024
    _MAX_HTTP_BYTES = 64 * 1024 * 1024
    _MODEL_NAME = "encoder"

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "onnx" and task == "embeddings"

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
        )

    @staticmethod
    def _has_untrusted_symlink_parent(path: Path) -> bool:
        macos_var_alias = (
            Path("/var").is_symlink()
            and Path("/var").resolve() == Path("/private/var")
        )
        return any(
            parent.is_symlink()
            and not (macos_var_alias and parent == Path("/var"))
            for parent in path.parents
        )

    @staticmethod
    def _runtime_root(executable: Path) -> tuple[Path, Path]:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.name != "tritonserver"
            or executable.parent.name != "bin"
            or executable.is_symlink()
        ):
            raise TritonRuntimeError("triton_runtime_layout_invalid")
        try:
            if TritonManagedInferenceAdapter._has_untrusted_symlink_parent(executable):
                raise ValueError
            binary = executable.resolve(strict=True)
            root = binary.parent.parent
            backend = root / "backends" / "onnxruntime" / "libtriton_onnxruntime.so"
            if (
                not binary.is_file()
                or not os.access(binary, os.X_OK)
                or any(parent.is_symlink() for parent in backend.parents)
                or backend.is_symlink()
                or not backend.is_file()
                or backend.stat().st_size <= 0
            ):
                raise ValueError
            return binary, root
        except (OSError, RuntimeError, ValueError) as exc:
            raise TritonRuntimeError("triton_runtime_layout_invalid") from exc

    @classmethod
    def _model_file(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
            or cls._has_untrusted_symlink_parent(model_path)
        ):
            raise TritonRuntimeError("triton_model_path_invalid")
        try:
            selected = model_path.resolve(strict=True)
            if selected.is_file():
                if selected.suffix.lower() != ".onnx":
                    raise ValueError
                root = selected.parent
                graph = selected
            else:
                root = selected
                graph = root / "model.onnx"
                entries = tuple(root.iterdir()) if root.is_dir() else ()
                if len(entries) != 1 or entries[0].name != "model.onnx":
                    raise ValueError
            if (
                not root.is_dir()
                or root.is_symlink()
                or cls._has_untrusted_symlink_parent(root)
                or graph.is_symlink()
                or not graph.is_file()
            ):
                raise ValueError
            size = graph.stat().st_size
            if not 1 <= size <= cls._MAX_MODEL_BYTES:
                raise ValueError
            return graph.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise TritonRuntimeError("triton_model_artifact_invalid") from exc

    @classmethod
    def _tokens(
        cls, input_ids: list[int], attention_mask: list[int] | None
    ) -> tuple[list[int], list[int]]:
        if (
            not isinstance(input_ids, list)
            or not 1 <= len(input_ids) <= cls._MAX_SEQUENCE_LENGTH
            or any(
                type(token) is not int or not 0 <= token <= 2**31 - 1
                for token in input_ids
            )
        ):
            raise TritonRuntimeError("triton_input_ids_invalid")
        mask = attention_mask if attention_mask is not None else [1] * len(input_ids)
        if (
            not isinstance(mask, list)
            or len(mask) != len(input_ids)
            or any(type(value) is not int or value not in (0, 1) for value in mask)
            or not any(mask)
        ):
            raise TritonRuntimeError("triton_attention_mask_invalid")
        return input_ids, mask

    @staticmethod
    def _free_loopback_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            return int(listener.getsockname()[1])

    @staticmethod
    def _http_ready(port: int) -> bool:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/v2/health/ready", method="GET"
        )
        try:
            with urllib.request.urlopen(request, timeout=1.0) as response:
                response.read(1024)
                return response.status == 200
        except OSError:
            return False

    @classmethod
    def _http_json(
        cls, port: int, path: str, *, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        body = (
            json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
            if payload is not None else None
        )
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}",
            data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=5.0) as response:
                raw = response.read(cls._MAX_HTTP_BYTES + 1)
            if len(raw) > cls._MAX_HTTP_BYTES:
                raise TritonRuntimeError("triton_response_too_large")
            result = json.loads(raw.decode("utf-8"))
            if not isinstance(result, dict):
                raise TypeError
            return result
        except TritonRuntimeError:
            raise
        except (OSError, UnicodeError, ValueError, TypeError) as exc:
            raise TritonRuntimeError("triton_http_response_invalid") from exc

    @classmethod
    def _validate_model_config(
        cls, config: dict[str, Any], *, sequence_length: int | None = None
    ) -> None:
        if (
            config.get("name") != cls._MODEL_NAME
            or config.get("platform") != "onnxruntime_onnx"
            or config.get("max_batch_size") != 0
        ):
            raise TritonRuntimeError("triton_model_contract_unsupported")
        inputs = config.get("input")
        outputs = config.get("output")
        if not isinstance(inputs, list) or not isinstance(outputs, list):
            raise TritonRuntimeError("triton_model_contract_unsupported")
        if (
            any(not isinstance(item, dict) for item in inputs + outputs)
            or len(inputs) != 2
            or len(outputs) != 1
        ):
            raise TritonRuntimeError("triton_model_contract_unsupported")
        by_input = {item.get("name"): item for item in inputs}
        by_output = {item.get("name"): item for item in outputs}
        if set(by_input) != {"input_ids", "attention_mask"} or set(by_output) != {
            "last_hidden_state"
        }:
            raise TritonRuntimeError("triton_model_contract_unsupported")
        for item in by_input.values():
            dims = item.get("dims")
            if (
                item.get("data_type") != "TYPE_INT64"
                or not isinstance(dims, list)
                or len(dims) != 2
                or any(type(dimension) is not int or dimension < -1 for dimension in dims)
                or dims[0] not in (-1, 1)
                or (dims[1] != -1 and not 1 <= dims[1] <= cls._MAX_SEQUENCE_LENGTH)
                or (sequence_length is not None and dims[1] not in (-1, sequence_length))
            ):
                raise TritonRuntimeError("triton_model_contract_unsupported")
        output = by_output["last_hidden_state"]
        dims = output.get("dims")
        if (
            output.get("data_type") != "TYPE_FP32"
            or not isinstance(dims, list)
            or len(dims) != 3
            or any(type(dimension) is not int or dimension < -1 for dimension in dims)
            or dims[0] not in (-1, 1)
            or (dims[1] != -1 and not 1 <= dims[1] <= cls._MAX_SEQUENCE_LENGTH)
            or (sequence_length is not None and dims[1] not in (-1, sequence_length))
            or not 1 <= dims[-1] <= cls._MAX_HIDDEN_SIZE
        ):
            raise TritonRuntimeError("triton_model_contract_unsupported")

    @classmethod
    def _pool_response(
        cls, response: dict[str, Any], *, sequence_length: int, attention_mask: list[int]
    ) -> list[float]:
        outputs = response.get("outputs")
        if not isinstance(outputs, list) or len(outputs) != 1 or not isinstance(outputs[0], dict):
            raise TritonRuntimeError("triton_response_invalid")
        output = outputs[0]
        shape = output.get("shape")
        values = output.get("data")
        if (
            output.get("name") != "last_hidden_state"
            or output.get("datatype") != "FP32"
            or not isinstance(shape, list)
            or len(shape) != 3
            or any(type(dimension) is not int for dimension in shape)
            or shape[0] != 1
            or shape[1] != sequence_length
            or isinstance(shape[2], bool)
            or not isinstance(shape[2], int)
            or not 1 <= shape[2] <= cls._MAX_HIDDEN_SIZE
            or sequence_length * shape[2] > cls._MAX_OUTPUT_VALUES
            or not isinstance(values, list)
            or len(values) != sequence_length * shape[2]
        ):
            raise TritonRuntimeError("triton_response_invalid")
        hidden = shape[2]
        sums = [0.0] * hidden
        count = 0
        for token_index, enabled in enumerate(attention_mask):
            if not enabled:
                continue
            count += 1
            offset = token_index * hidden
            for column in range(hidden):
                value = values[offset + column]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise TritonRuntimeError("triton_response_invalid")
                numeric = float(value)
                if not math.isfinite(numeric):
                    raise TritonRuntimeError("triton_response_invalid")
                sums[column] += numeric
        if count == 0:
            raise TritonRuntimeError("triton_attention_mask_invalid")
        embedding = [value / count for value in sums]
        if not all(math.isfinite(value) for value in embedding):
            raise TritonRuntimeError("triton_response_invalid")
        return embedding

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
            self._runtime_root(executable)
        except TritonRuntimeError:
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "TRITON_RUNTIME_LAYOUT_INVALID"
            )
        return RuntimeInferenceHealth(
            self.runtime_id, True, True, "TRITON_ONNX_CPU_BACKEND_AVAILABLE"
        )

    async def embed_tokens(
        self,
        *,
        executable: Path,
        model_path: Path,
        input_ids: list[int],
        attention_mask: list[int] | None = None,
        timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(float(timeout_seconds))
            or not 5 <= timeout_seconds <= 1800
        ):
            raise TritonRuntimeError("triton_deadline_invalid")
        ids, mask = self._tokens(input_ids, attention_mask)
        if not self._host_supported():
            raise TritonRuntimeError(RuntimeInferenceFailureCode.HOST_TARGET_UNSUPPORTED)
        binary, root = self._runtime_root(executable)
        graph = self._model_file(model_path)
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=1.0)
        except TimeoutError as exc:
            raise TritonRuntimeError(RuntimeInferenceFailureCode.RESOURCE_EXHAUSTED) from exc
        process = None
        try:
            with tempfile.TemporaryDirectory(prefix="myagent-triton-") as temporary:
                repository = Path(temporary) / "repository"
                version = repository / self._MODEL_NAME / "1"
                version.mkdir(parents=True)
                copy_task = asyncio.create_task(
                    asyncio.to_thread(shutil.copyfile, graph, version / "model.onnx")
                )
                try:
                    await asyncio.shield(copy_task)
                except asyncio.CancelledError:
                    await copy_task
                    raise
                port = self._free_loopback_port()
                process = await asyncio.create_subprocess_exec(
                    str(binary),
                    f"--model-repository={repository}",
                    "--model-control-mode=none",
                    f"--backend-directory={root / 'backends'}",
                    "--http-address=127.0.0.1",
                    f"--http-port={port}",
                    "--allow-http=true",
                    "--allow-grpc=false",
                    "--allow-metrics=false",
                    "--strict-readiness=true",
                    "--exit-on-error=true",
                    "--model-load-thread-count=1",
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=str(root),
                    env={
                        "PATH": str(binary.parent) + os.pathsep + "/usr/bin:/bin",
                        "LD_LIBRARY_PATH": os.pathsep.join(
                            (str(root / "lib"), str(root / "backends" / "onnxruntime"))
                        ),
                        "HOME": str(Path.home()),
                        "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
                        "CUDA_VISIBLE_DEVICES": "",
                        "NVIDIA_VISIBLE_DEVICES": "void",
                        "OMP_NUM_THREADS": "2",
                        "OMP_THREAD_LIMIT": "2",
                    },
                    start_new_session=True,
                )
                deadline = asyncio.get_running_loop().time() + float(timeout_seconds)
                ready = False
                while asyncio.get_running_loop().time() < deadline:
                    if process.returncode is not None:
                        raise TritonRuntimeError("triton_server_start_failed")
                    try:
                        ready = await asyncio.to_thread(self._http_ready, port)
                        if ready:
                            break
                    except TritonRuntimeError:
                        pass
                    await asyncio.sleep(0.2)
                if not ready:
                    raise TritonRuntimeError("triton_server_start_timeout")
                config = await asyncio.to_thread(
                    self._http_json, port, f"/v2/models/{self._MODEL_NAME}/config"
                )
                self._validate_model_config(config, sequence_length=len(ids))
                request = {
                    "inputs": [
                        {
                            "name": "input_ids", "shape": [1, len(ids)],
                            "datatype": "INT64", "data": ids,
                        },
                        {
                            "name": "attention_mask", "shape": [1, len(mask)],
                            "datatype": "INT64", "data": mask,
                        },
                    ],
                    "outputs": [{"name": "last_hidden_state"}],
                }
                response = await asyncio.to_thread(
                    self._http_json, port,
                    f"/v2/models/{self._MODEL_NAME}/infer", payload=request,
                )
                embedding = self._pool_response(
                    response, sequence_length=len(ids), attention_mask=mask
                )
                return {
                    "status": "completed",
                    "runtime_id": self.runtime_id,
                    "task": "embeddings",
                    "embedding": embedding,
                    "dimensions": len(embedding),
                }
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except TritonRuntimeError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise TritonRuntimeError("triton_inference_failed") from exc
        finally:
            if process is not None and process.returncode is None:
                await self._terminate(process)
            self._semaphore.release()

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise TritonRuntimeError(RuntimeInferenceFailureCode.TASK_UNSUPPORTED)
