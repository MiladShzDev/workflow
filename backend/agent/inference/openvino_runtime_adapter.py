"""Isolated OpenVINO GenAI text-generation driver with CPU plugin discovery."""
from __future__ import annotations

import asyncio
import json
import os
import platform
import re
import signal
import subprocess
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class OpenVinoRuntimeError(RuntimeError):
    code = "OPENVINO_EXECUTION_FAILED"


class OpenVinoManagedRuntimeInferenceAdapter:
    """Run OpenVINO GenAI from an app-managed Python venv on Apple Silicon CPU."""

    runtime_id = "openvino"
    source_repository = "openvinotoolkit/openvino"
    runtime_capabilities = (
        "openvino-genai-text-generation",
        "openvino-device-plugin-discovery",
    )
    supported_formats = ("openvino",)
    supported_tasks = ("text_generation",)
    declared_formats = ("onnx", "openvino")
    declared_tasks = ("text_generation",)
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    execution_ready = True
    supported_devices = ("CPU",)
    _MAX_PROMPT_CHARS = 100_000
    _MAX_RESULT_BYTES = 1_000_000
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _DEVICE_SCRIPT = (
        "import json,openvino as ov,openvino_genai\n"
        "core=ov.Core()\n"
        "print(json.dumps({'devices':core.available_devices,"
        "'openvino_version':getattr(ov,'__version__','unknown')}))\n"
    )
    _GENERATION_SCRIPT = (
        "import json,sys\n"
        "import openvino as ov\n"
        "import openvino_genai as ov_genai\n"
        "device=sys.argv[2]\n"
        "if device not in ov.Core().available_devices: "
        "raise RuntimeError('openvino_device_unavailable')\n"
        "pipe=ov_genai.LLMPipeline(sys.argv[1],device)\n"
        "result=pipe.generate(sys.argv[3],max_new_tokens=int(sys.argv[4]))\n"
        "texts=getattr(result,'texts',None)\n"
        "if texts is None or len(texts)!=1 or not isinstance(texts[0],str): "
        "raise TypeError('openvino_text_result_invalid')\n"
        "text=texts[0]\n"
        "print(json.dumps({'text':text,'device':device},ensure_ascii=False))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "openvino" and task == "text_generation"

    @staticmethod
    def _interpreter(executable: Path) -> Path:
        if (
            not isinstance(executable, Path)
            or not executable.is_absolute()
            or executable.is_symlink()
            or executable.name not in {"python", "python3"}
            or os.name == "nt"
        ):
            raise OpenVinoRuntimeError("openvino_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise OpenVinoRuntimeError("openvino_isolated_interpreter_required")
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise OpenVinoRuntimeError(
                "openvino_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise OpenVinoRuntimeError("openvino_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise OpenVinoRuntimeError("openvino_model_path_invalid")
            total_bytes = 0
            has_config = False
            has_ir_xml = False
            has_ir_weights = False
            for index, item in enumerate(model.rglob("*")):
                if index >= 100_000:
                    raise OpenVinoRuntimeError("openvino_model_file_limit_exceeded")
                if item.is_symlink():
                    raise OpenVinoRuntimeError("openvino_model_symlink_rejected")
                if not item.is_file():
                    continue
                total_bytes += item.stat().st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise OpenVinoRuntimeError("openvino_model_size_limit_exceeded")
                has_config = has_config or item.name == "config.json"
                has_ir_xml = has_ir_xml or item.suffix.lower() == ".xml"
                has_ir_weights = has_ir_weights or item.suffix.lower() == ".bin"
            if not (has_config and has_ir_xml and has_ir_weights):
                raise OpenVinoRuntimeError("openvino_model_artifacts_invalid")
            return model
        except OpenVinoRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError) as exc:
            raise OpenVinoRuntimeError("openvino_model_path_invalid") from exc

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
                    raise OpenVinoRuntimeError("openvino_output_limit_exceeded")
                chunks.append(chunk)
            remaining = deadline - loop.time()
            if (
                remaining <= 0
                or await asyncio.wait_for(process.wait(), timeout=remaining) != 0
            ):
                raise OpenVinoRuntimeError("openvino_process_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise OpenVinoRuntimeError("openvino_deadline_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except OpenVinoRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise OpenVinoRuntimeError("openvino_process_start_failed") from exc

    async def device_inventory(self, *, executable: Path) -> dict[str, Any]:
        interpreter = self._interpreter(executable)
        if platform.system() != "Darwin" or platform.machine() not in {
            "arm64", "aarch64"
        }:
            raise OpenVinoRuntimeError("openvino_host_target_unsupported")
        raw = await self._run(
            [str(interpreter), "-c", self._DEVICE_SCRIPT],
            executable=executable,
            timeout_seconds=15,
        )
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise OpenVinoRuntimeError("openvino_device_probe_invalid") from exc
        devices = result.get("devices") if isinstance(result, dict) else None
        if (
            not isinstance(devices, list)
            or len(devices) > 32
            or any(
                not isinstance(device, str)
                or re.fullmatch(r"[A-Z][A-Z0-9_.-]{0,31}", device) is None
                for device in devices
            )
            or len(set(devices)) != len(devices)
        ):
            raise OpenVinoRuntimeError("openvino_device_probe_invalid")
        return {
            "runtime_id": self.runtime_id,
            "devices": devices,
            "supported_devices": [
                device for device in devices if device in self.supported_devices
            ],
            "openvino_version": result.get("openvino_version", "unknown"),
        }

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        try:
            inventory = await self.device_inventory(executable=executable)
            healthy = "CPU" in inventory["supported_devices"]
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "OPENVINO_CPU_PLUGIN_READY"
                if healthy
                else "OPENVINO_CPU_PLUGIN_UNAVAILABLE",
            )
        except OpenVinoRuntimeError:
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "OPENVINO_HEALTH_PROBE_FAILED"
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
            interpreter = self._interpreter(executable)
            model = self._model_directory(model_path)
            if (
                not isinstance(prompt, str)
                or not prompt.strip()
                or len(prompt) > self._MAX_PROMPT_CHARS
            ):
                raise OpenVinoRuntimeError("openvino_prompt_invalid")
            if not isinstance(options, dict) or set(options) - {
                "max_new_tokens", "max_tokens", "device", "timeout_seconds",
                "threads", "gpu_layers", "context_size",
            }:
                raise OpenVinoRuntimeError("openvino_options_invalid")
            max_tokens = options.get(
                "max_new_tokens", options.get("max_tokens", 256)
            )
            device = options.get("device", "CPU")
            timeout = options.get("timeout_seconds", 600.0)
            if (
                options.get("threads", 4) != 4
                or options.get("gpu_layers", 0) != 0
                or options.get("context_size", 4096) != 4096
            ):
                raise OpenVinoRuntimeError(
                    "openvino_generic_tuning_options_unsupported"
                )
            if (
                isinstance(max_tokens, bool)
                or not isinstance(max_tokens, int)
                or not 1 <= max_tokens <= 8192
            ):
                raise OpenVinoRuntimeError("openvino_max_new_tokens_invalid")
            if device not in self.supported_devices:
                raise OpenVinoRuntimeError("openvino_device_unsupported")
            if (
                isinstance(timeout, bool)
                or not isinstance(timeout, (int, float))
                or not 1 <= timeout <= 1800
            ):
                raise OpenVinoRuntimeError("openvino_deadline_invalid")
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._GENERATION_SCRIPT,
                    str(model),
                    device,
                    prompt,
                    str(max_tokens),
                ],
                executable=executable,
                timeout_seconds=float(timeout),
            )
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise OpenVinoRuntimeError("openvino_response_invalid") from exc
            if (
                not isinstance(result, dict)
                or not isinstance(result.get("text"), str)
                or result.get("device") != device
            ):
                raise OpenVinoRuntimeError("openvino_response_invalid")
            return {
                "status": "completed",
                "text": result["text"],
                "response": result["text"],
                "runtime_id": self.runtime_id,
                "device": device,
            }
