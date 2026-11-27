"""Offline NeMo Speech CPU ASR driver for local .nemo checkpoints."""
from __future__ import annotations

import asyncio
import json
import os
import platform
import signal
import subprocess
import tarfile
import wave
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class NemoSpeechRuntimeError(RuntimeError):
    """A bounded NeMo Speech model, environment, or execution failure."""

    code = "NEMO_SPEECH_EXECUTION_FAILED"


class NemoSpeechManagedInferenceAdapter:
    """Transcribe local 16 kHz mono WAV audio with a local NeMo ASR checkpoint."""

    runtime_id = "nemo-speech"
    source_repository = "NVIDIA-NeMo/Speech"
    runtime_capabilities = ("nemo-speech-asr", "pytorch-cpu")
    supported_formats = ("nemo",)
    supported_tasks = ("automatic_speech_recognition",)
    declared_formats = supported_formats
    declared_tasks = (
        "automatic_speech_recognition",
        "text_to_speech",
        "speaker_recognition",
    )
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_MODEL_BYTES = 20 * 1024 * 1024 * 1024
    _MAX_MODEL_FILES = 100_000
    _MAX_ARCHIVE_BYTES = 80 * 1024 * 1024 * 1024
    _MAX_AUDIO_BYTES = 100 * 1024 * 1024
    _MAX_AUDIO_SECONDS = 30 * 60
    _MAX_RESULT_BYTES = 4 * 1024 * 1024
    _HEALTH_SCRIPT = (
        "import json,platform,torch,nemo.collections.asr as nemo_asr\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'torch':getattr(torch,'__version__','unknown'),"
        "'nemo_asr':hasattr(nemo_asr,'models'),"
        "'cuda_available':bool(torch.cuda.is_available())}))\n"
    )
    _TRANSCRIBE_SCRIPT = (
        "import json,sys,torch\n"
        "import nemo.collections.asr as nemo_asr\n"
        "torch.set_num_threads(int(sys.argv[3]))\n"
        "model=nemo_asr.models.ASRModel.restore_from(restore_path=sys.argv[1],map_location='cpu')\n"
        "model.eval()\n"
        "with torch.inference_mode(): outputs=model.transcribe(audio=[sys.argv[2]],batch_size=1,verbose=False)\n"
        "if not isinstance(outputs,(list,tuple)) or len(outputs)!=1: raise RuntimeError('nemo_speech_output_invalid')\n"
        "item=outputs[0]\n"
        "text_value=item.text if hasattr(item,'text') else str(item)\n"
        "if not isinstance(text_value,str): raise RuntimeError('nemo_speech_output_invalid')\n"
        "print(json.dumps({'text':text_value},ensure_ascii=False))\n"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "nemo" and task == "automatic_speech_recognition"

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
            raise NemoSpeechRuntimeError("nemo_speech_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise NemoSpeechRuntimeError(
                    "nemo_speech_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise NemoSpeechRuntimeError(
                "nemo_speech_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_file(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise NemoSpeechRuntimeError("nemo_speech_model_invalid")
        try:
            model = model_path.resolve(strict=True)
            stat_result = model.stat()
            if (
                not model.is_file()
                or model.suffix.lower() != ".nemo"
                or not 1 <= stat_result.st_size <= cls._MAX_MODEL_BYTES
            ):
                raise NemoSpeechRuntimeError("nemo_speech_model_invalid")
            with tarfile.open(model, mode="r:*") as archive:
                total_size = 0
                member_count = 0
                required: set[str] = set()
                for member in archive:
                    member_count += 1
                    if member_count > cls._MAX_MODEL_FILES:
                        raise NemoSpeechRuntimeError(
                            "nemo_speech_model_archive_invalid"
                        )
                    name = member.name
                    candidate = Path(name)
                    if (
                        not name
                        or candidate.is_absolute()
                        or ".." in candidate.parts
                        or member.issym()
                        or member.islnk()
                        or member.isdev()
                        or not (member.isfile() or member.isdir())
                    ):
                        raise NemoSpeechRuntimeError(
                            "nemo_speech_model_archive_invalid"
                        )
                    if member.isfile():
                        total_size += member.size
                        if total_size > cls._MAX_ARCHIVE_BYTES:
                            raise NemoSpeechRuntimeError(
                                "nemo_speech_model_archive_too_large"
                            )
                    if (
                        candidate.parent == Path(".")
                        and candidate.name in {"model_config.yaml", "model_weights.ckpt"}
                    ):
                        required.add(candidate.name)
                if required != {"model_config.yaml", "model_weights.ckpt"}:
                    raise NemoSpeechRuntimeError("nemo_speech_model_archive_invalid")
            return model
        except NemoSpeechRuntimeError:
            raise
        except (OSError, EOFError, tarfile.TarError, RuntimeError, ValueError) as exc:
            raise NemoSpeechRuntimeError("nemo_speech_model_archive_invalid") from exc

    @classmethod
    def _audio_file(cls, audio_path: Path) -> Path:
        if (
            not isinstance(audio_path, Path)
            or not audio_path.is_absolute()
            or audio_path.is_symlink()
        ):
            raise NemoSpeechRuntimeError("nemo_speech_audio_invalid")
        try:
            audio = audio_path.resolve(strict=True)
            size = audio.stat().st_size
            if (
                not audio.is_file()
                or audio.suffix.lower() != ".wav"
                or not 1 <= size <= cls._MAX_AUDIO_BYTES
            ):
                raise NemoSpeechRuntimeError("nemo_speech_audio_invalid")
            with wave.open(str(audio), "rb") as stream:
                if (
                    stream.getnchannels() != 1
                    or stream.getframerate() != 16000
                    or stream.getsampwidth() not in {2, 4}
                    or not 1 <= stream.getnframes() <= 16000 * cls._MAX_AUDIO_SECONDS
                    or stream.getcomptype() != "NONE"
                ):
                    raise NemoSpeechRuntimeError(
                        "nemo_speech_audio_contract_unsupported"
                    )
            return audio
        except NemoSpeechRuntimeError:
            raise
        except (OSError, EOFError, wave.Error, RuntimeError, ValueError) as exc:
            raise NemoSpeechRuntimeError("nemo_speech_audio_invalid") from exc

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
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TORCH_HOME": os.environ.get("TORCH_HOME", str(Path.home() / ".cache" / "torch")),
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
                    raise NemoSpeechRuntimeError("nemo_speech_response_too_large")
                chunks.append(chunk)
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise TimeoutError
            if await asyncio.wait_for(process.wait(), timeout=remaining) != 0:
                raise NemoSpeechRuntimeError("nemo_speech_inference_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise NemoSpeechRuntimeError("nemo_speech_deadline_exceeded") from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except NemoSpeechRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise NemoSpeechRuntimeError("nemo_speech_process_start_failed") from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        try:
            interpreter = self._interpreter(executable)
            if not self._host_supported():
                return RuntimeInferenceHealth(
                    self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED"
                )
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=executable,
                timeout_seconds=15,
            )
            payload = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(payload, dict)
                and payload.get("system") == "Linux"
                and payload.get("machine") in {"x86_64", "AMD64"}
                and isinstance(payload.get("torch"), str)
                and payload.get("nemo_asr") is True
                and payload.get("cuda_available") is False
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "NEMO_SPEECH_CPU_ENVIRONMENT_READY"
                if healthy else "NEMO_SPEECH_IMPORT_PROBE_FAILED",
            )
        except (
            NemoSpeechRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
            TypeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "NEMO_SPEECH_HEALTH_PROBE_FAILED"
            )

    async def transcribe(
        self,
        *,
        executable: Path,
        model_path: Path,
        audio_path: Path,
        cpu_threads: int = 4,
        timeout_seconds: float = 900.0,
    ) -> dict[str, Any]:
        async with self._semaphore:
            interpreter = self._interpreter(executable)
            model = self._model_file(model_path)
            audio = self._audio_file(audio_path)
            if not self._host_supported():
                raise NemoSpeechRuntimeError("nemo_speech_host_target_unsupported")
            if (
                isinstance(cpu_threads, bool)
                or not isinstance(cpu_threads, int)
                or not 1 <= cpu_threads <= 32
            ):
                raise NemoSpeechRuntimeError("nemo_speech_cpu_threads_invalid")
            if (
                isinstance(timeout_seconds, bool)
                or not isinstance(timeout_seconds, (int, float))
                or not 1 <= timeout_seconds <= 1800
            ):
                raise NemoSpeechRuntimeError("nemo_speech_deadline_invalid")
            raw = await self._run(
                [
                    str(interpreter),
                    "-c",
                    self._TRANSCRIBE_SCRIPT,
                    str(model),
                    str(audio),
                    str(cpu_threads),
                ],
                executable=executable,
                timeout_seconds=float(timeout_seconds),
            )
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise NemoSpeechRuntimeError(
                    "nemo_speech_response_invalid"
                ) from exc
            text_value = payload.get("text") if isinstance(payload, dict) else None
            if not isinstance(text_value, str) or not text_value.strip() or len(text_value) > 1_000_000:
                raise NemoSpeechRuntimeError("nemo_speech_response_invalid")
            return {
                "status": "completed",
                "text": text_value.strip(),
                "segments": [],
                "task": "automatic_speech_recognition",
                "runtime_id": self.runtime_id,
                "transcription_enabled": True,
                "generation_enabled": False,
            }

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise NemoSpeechRuntimeError("nemo_speech_audio_input_required")
