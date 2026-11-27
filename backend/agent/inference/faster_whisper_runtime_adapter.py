"""Isolated faster-whisper CPU transcription driver for macOS arm64."""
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


class FasterWhisperRuntimeError(RuntimeError):
    """Stable failure raised by the faster-whisper local ASR driver."""

    code = "FASTER_WHISPER_EXECUTION_FAILED"


class FasterWhisperManagedRuntimeInferenceAdapter:
    """Run faster-whisper from an app-managed venv against a local CT2 model."""

    runtime_id = "faster-whisper"
    source_repository = "SYSTRAN/faster-whisper"
    runtime_capabilities = ("faster-whisper-automatic-speech-recognition", "ctranslate2-cpu")
    supported_formats = ("ctranslate2",)
    supported_tasks = ("automatic_speech_recognition",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    execution_ready = True

    _MAX_AUDIO_BYTES = 100 * 1024 * 1024
    _MAX_MODEL_BYTES = 100 * 1024 * 1024 * 1024
    _MAX_RESULT_BYTES = 4 * 1024 * 1024
    _MAX_SEGMENTS = 100_000
    _AUDIO_SUFFIXES = frozenset({".wav", ".mp3", ".flac", ".ogg", ".m4a", ".webm"})

    _HEALTH_SCRIPT = (
        "import json,platform,ctranslate2,faster_whisper\n"
        "print(json.dumps({'system':platform.system(),'machine':platform.machine(),"
        "'ctranslate2':getattr(ctranslate2,'__version__','unknown'),"
        "'faster_whisper':getattr(faster_whisper,'__version__','unknown'),"
        "'cpu_compute_types':sorted(ctranslate2.get_supported_compute_types('cpu'))}))"
    )
    _TRANSCRIBE_SCRIPT = (
        "import json,sys\n"
        "from faster_whisper import WhisperModel\n"
        "model=WhisperModel(sys.argv[1],device='cpu',compute_type=sys.argv[4],"
        "cpu_threads=int(sys.argv[5]),local_files_only=True)\n"
        "segments,info=model.transcribe(sys.argv[2],language=None if sys.argv[3]=='auto' "
        "else sys.argv[3],beam_size=int(sys.argv[6]),vad_filter=False)\n"
        "items=[]\n"
        "for s in segments:\n"
        " items.append({'start':float(s.start),'end':float(s.end),'text':str(s.text)})\n"
        " if len(items)>100000: raise RuntimeError('segment_limit_exceeded')\n"
        "print(json.dumps({'segments':items,'language':info.language,"
        "'language_probability':float(info.language_probability)},ensure_ascii=False))"
    )

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "ctranslate2" and task == "automatic_speech_recognition"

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
            raise FasterWhisperRuntimeError("faster_whisper_isolated_interpreter_required")
        try:
            resolved = executable.resolve(strict=True)
            config = executable.parent.parent / "pyvenv.cfg"
            if (
                not resolved.is_file()
                or not os.access(resolved, os.X_OK)
                or config.is_symlink()
                or not config.is_file()
            ):
                raise FasterWhisperRuntimeError(
                    "faster_whisper_isolated_interpreter_required"
                )
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise FasterWhisperRuntimeError(
                "faster_whisper_isolated_interpreter_required"
            ) from exc

    @classmethod
    def _model_directory(cls, model_path: Path) -> Path:
        if (
            not isinstance(model_path, Path)
            or not model_path.is_absolute()
            or model_path.is_symlink()
        ):
            raise FasterWhisperRuntimeError("faster_whisper_model_path_invalid")
        try:
            model = model_path.resolve(strict=True)
            if not model.is_dir():
                raise FasterWhisperRuntimeError("faster_whisper_model_path_invalid")
            required = {"model.bin", "config.json", "vocabulary.json"}
            found: set[str] = set()
            metadata_path: Path | None = None
            total_bytes = 0
            for index, item in enumerate(model.rglob("*")):
                if index >= 100_000:
                    raise FasterWhisperRuntimeError(
                        "faster_whisper_model_file_limit_exceeded"
                    )
                if item.is_symlink():
                    raise FasterWhisperRuntimeError(
                        "faster_whisper_model_symlink_rejected"
                    )
                if not item.is_file():
                    continue
                stat_result = item.stat()
                if not stat_result.st_size:
                    raise FasterWhisperRuntimeError(
                        "faster_whisper_model_artifacts_invalid"
                    )
                total_bytes += stat_result.st_size
                if total_bytes > cls._MAX_MODEL_BYTES:
                    raise FasterWhisperRuntimeError(
                        "faster_whisper_model_size_limit_exceeded"
                    )
                if item.parent == model and item.name in required:
                    found.add(item.name)
                    if item.name == "config.json":
                        metadata_path = item
            if found != required or metadata_path is None:
                raise FasterWhisperRuntimeError(
                    "faster_whisper_model_artifacts_invalid"
                )
            with metadata_path.open("rb") as metadata_file:
                metadata_bytes = metadata_file.read(4 * 1024 * 1024 + 1)
            if len(metadata_bytes) > 4 * 1024 * 1024:
                raise FasterWhisperRuntimeError(
                    "faster_whisper_model_artifacts_invalid"
                )
            metadata = json.loads(metadata_bytes.decode("utf-8"))
            if not isinstance(metadata, dict):
                raise FasterWhisperRuntimeError(
                    "faster_whisper_model_artifacts_invalid"
                )
            return model
        except FasterWhisperRuntimeError:
            raise
        except (OSError, RuntimeError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
            raise FasterWhisperRuntimeError(
                "faster_whisper_model_path_invalid"
            ) from exc

    @classmethod
    def _trusted_audio(cls, audio_path: Path) -> Path:
        if (
            not isinstance(audio_path, Path)
            or not audio_path.is_absolute()
            or audio_path.is_symlink()
        ):
            raise FasterWhisperRuntimeError("faster_whisper_audio_invalid")
        try:
            audio = audio_path.resolve(strict=True)
            stat_result = audio.stat()
            if (
                not audio.is_file()
                or not 1 <= stat_result.st_size <= cls._MAX_AUDIO_BYTES
                or audio.suffix.lower() not in cls._AUDIO_SUFFIXES
            ):
                raise FasterWhisperRuntimeError("faster_whisper_audio_invalid")
            return audio
        except (OSError, RuntimeError, ValueError) as exc:
            raise FasterWhisperRuntimeError("faster_whisper_audio_invalid") from exc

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
                    raise FasterWhisperRuntimeError(
                        "faster_whisper_response_too_large"
                    )
                chunks.append(chunk)
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise TimeoutError
            if await asyncio.wait_for(process.wait(), timeout=remaining) != 0:
                raise FasterWhisperRuntimeError("faster_whisper_inference_failed")
            return b"".join(chunks)
        except TimeoutError as exc:
            if process is not None:
                await self._terminate(process)
            raise FasterWhisperRuntimeError(
                "faster_whisper_deadline_exceeded"
            ) from exc
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except FasterWhisperRuntimeError:
            raise
        except (OSError, ValueError, asyncio.SubprocessError) as exc:
            if process is not None:
                await self._terminate(process)
            raise FasterWhisperRuntimeError(
                "faster_whisper_process_start_failed"
            ) from exc

    async def health_check(self, *, executable: Path | None) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        try:
            interpreter = self._interpreter(executable)
            if (
                platform.system() != "Darwin"
                or platform.machine() not in {"arm64", "aarch64"}
            ):
                return RuntimeInferenceHealth(
                    self.runtime_id, False, False, "HOST_TARGET_UNSUPPORTED"
                )
            raw = await self._run(
                [str(interpreter), "-c", self._HEALTH_SCRIPT],
                executable=executable,
                timeout_seconds=10,
            )
            result = json.loads(raw.decode("utf-8"))
            healthy = (
                isinstance(result, dict)
                and result.get("system") == "Darwin"
                and result.get("machine") in {"arm64", "aarch64"}
                and isinstance(result.get("faster_whisper"), str)
                and isinstance(result.get("ctranslate2"), str)
                and "float32" in result.get("cpu_compute_types", [])
            )
            return RuntimeInferenceHealth(
                self.runtime_id,
                healthy,
                healthy,
                "FASTER_WHISPER_CPU_ENVIRONMENT_READY"
                if healthy else "FASTER_WHISPER_IMPORT_PROBE_FAILED",
            )
        except (
            FasterWhisperRuntimeError,
            UnicodeError,
            json.JSONDecodeError,
            TypeError,
        ):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "FASTER_WHISPER_HEALTH_PROBE_FAILED"
            )

    async def transcribe(
        self,
        *,
        executable: Path,
        model_path: Path,
        audio_path: Path,
        language: str = "auto",
        beam_size: int = 5,
        cpu_threads: int = 4,
        compute_type: str = "int8",
        timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        async with self._semaphore:
            return await self._transcribe_unlocked(
                executable=executable,
                model_path=model_path,
                audio_path=audio_path,
                language=language,
                beam_size=beam_size,
                cpu_threads=cpu_threads,
                compute_type=compute_type,
                timeout_seconds=timeout_seconds,
            )

    async def _transcribe_unlocked(
        self,
        *,
        executable: Path,
        model_path: Path,
        audio_path: Path,
        language: str,
        beam_size: int,
        cpu_threads: int,
        compute_type: str,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        interpreter = self._interpreter(executable)
        model = self._model_directory(model_path)
        audio = self._trusted_audio(audio_path)
        if (
            not isinstance(language, str)
            or not (
                language == "auto"
                or (len(language) in (2, 3) and language.isascii() and language.isalpha())
            )
        ):
            raise FasterWhisperRuntimeError("faster_whisper_language_invalid")
        if isinstance(beam_size, bool) or not isinstance(beam_size, int) or not 1 <= beam_size <= 10:
            raise FasterWhisperRuntimeError("faster_whisper_beam_size_invalid")
        if isinstance(cpu_threads, bool) or not isinstance(cpu_threads, int) or not 1 <= cpu_threads <= 32:
            raise FasterWhisperRuntimeError("faster_whisper_cpu_threads_invalid")
        if not isinstance(compute_type, str) or compute_type not in {"int8", "float32"}:
            raise FasterWhisperRuntimeError("faster_whisper_compute_type_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 1800
        ):
            raise FasterWhisperRuntimeError("faster_whisper_deadline_invalid")

        raw = await self._run(
            [
                str(interpreter),
                "-c",
                self._TRANSCRIBE_SCRIPT,
                str(model),
                str(audio),
                language,
                compute_type,
                str(cpu_threads),
                str(beam_size),
            ],
            executable=executable,
            timeout_seconds=float(timeout_seconds),
        )
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise FasterWhisperRuntimeError(
                "faster_whisper_response_invalid"
            ) from exc
        segments = payload.get("segments") if isinstance(payload, dict) else None
        if not isinstance(segments, list) or not segments or len(segments) > self._MAX_SEGMENTS:
            raise FasterWhisperRuntimeError("faster_whisper_response_invalid")
        normalized: list[dict[str, Any]] = []
        text_parts: list[str] = []
        for segment in segments:
            if (
                not isinstance(segment, dict)
                or not isinstance(segment.get("text"), str)
                or isinstance(segment.get("start"), bool)
                or not isinstance(segment.get("start"), (int, float))
                or isinstance(segment.get("end"), bool)
                or not isinstance(segment.get("end"), (int, float))
                or not math.isfinite(segment["start"])
                or not math.isfinite(segment["end"])
                or segment["start"] < 0
                or segment["end"] < segment["start"]
                or len(segment["text"]) > 100_000
            ):
                raise FasterWhisperRuntimeError("faster_whisper_response_invalid")
            text_parts.append(segment["text"])
            normalized.append({
                "text": segment["text"],
                "start": float(segment["start"]),
                "end": float(segment["end"]),
            })
        transcript = "".join(text_parts).strip()
        if not transcript:
            raise FasterWhisperRuntimeError("faster_whisper_empty_transcription")
        language_result = payload.get("language")
        probability = payload.get("language_probability")
        if (
            not isinstance(language_result, str)
            or isinstance(probability, bool)
            or not isinstance(probability, (int, float))
            or not 0 <= probability <= 1
        ):
            raise FasterWhisperRuntimeError("faster_whisper_response_invalid")
        return {
            "status": "completed",
            "text": transcript,
            "segments": normalized,
            "language": language_result,
            "language_probability": float(probability),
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
        raise FasterWhisperRuntimeError("faster_whisper_audio_input_required")
