"""MYAGENT-owned local ASR driver for the pinned whisper.cpp CLI.

The adapter accepts only app-resolved model/audio files and executes the exact
trusted active-runtime entrypoint with a fixed argv contract. It never downloads
models, invokes a shell, or exposes arbitrary CLI arguments.
"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any, ClassVar

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class WhisperCppRuntimeError(RuntimeError):
    """Stable failure raised by the whisper.cpp local ASR driver."""

    code = "WHISPER_CPP_EXECUTION_FAILED"


class WhisperCppManagedRuntimeInferenceAdapter:
    """Bounded speech-to-text execution through the pinned whisper.cpp CLI."""

    runtime_id = "whisper.cpp"
    source_repository = "ggml-org/whisper.cpp"
    runtime_capabilities = ("whisper-cpp-automatic-speech-recognition",)
    supported_formats = ("whisper",)
    supported_tasks = ("automatic_speech_recognition",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    # The checked-in build lock currently defines only this macOS target.
    # Do not advertise Windows or accelerator backends before build/smoke evidence.
    supported_host_targets = (
        RuntimeInferenceHostTarget("darwin", "arm64", "macos-arm64", "cpu"),
    )
    # Authenticated ASR dispatch is composed through the managed Runtime lease route.
    execution_ready = True
    _MAX_AUDIO_BYTES = 100 * 1024 * 1024
    _MAX_MODEL_BYTES = 10 * 1024 * 1024 * 1024
    _MAX_RESULT_BYTES = 10 * 1024 * 1024
    _AUDIO_SUFFIXES: ClassVar[frozenset[str]] = frozenset({".wav", ".mp3", ".flac", ".ogg"})

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    def supports(self, *, model_format: str, task: str) -> bool:
        return (
            model_format == "whisper"
            and task == "automatic_speech_recognition"
        )

    @staticmethod
    def _trusted_file(path: Path, *, code: str, maximum_bytes: int) -> Path:
        if (
            not isinstance(path, Path)
            or not path.is_absolute()
            or path.is_symlink()
        ):
            raise WhisperCppRuntimeError(code)
        try:
            resolved = path.resolve(strict=True)
            stat_result = resolved.stat()
            if (
                not resolved.is_file()
                or stat_result.st_size < 1
                or stat_result.st_size > maximum_bytes
            ):
                raise WhisperCppRuntimeError(code)
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise WhisperCppRuntimeError(code) from exc

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        if not isinstance(executable, Path):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        resolved = self._trusted_file(
            executable, code="whisper_cpp_executable_invalid", maximum_bytes=256 * 1024 * 1024
        )
        if os.name == "nt" or not os.access(resolved, os.X_OK):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "RUNTIME_EXECUTABLE_UNAVAILABLE"
            )
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                str(resolved), "--version",
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=str(resolved.parent),
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                start_new_session=True,
            )
            await asyncio.wait_for(process.wait(), timeout=5.0)
            if process.returncode != 0:
                raise WhisperCppRuntimeError("whisper_cpp_version_probe_failed")
        except TimeoutError:
            if process is not None:
                await self._terminate(process)
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HEALTH_CHECK_TIMEOUT"
            )
        except asyncio.CancelledError:
            if process is not None:
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError, WhisperCppRuntimeError):
            if process is not None and process.returncode is None:
                await self._terminate(process)
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "HEALTH_CHECK_FAILED"
            )
        return RuntimeInferenceHealth(
            self.runtime_id, True, True, "RUNTIME_HEALTHY_MODEL_NOT_PROBED"
        )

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

    async def transcribe(
        self,
        *,
        executable: Path,
        model_path: Path,
        audio_path: Path,
        language: str = "auto",
        threads: int = 4,
        timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        async with self._semaphore:
            return await self._transcribe_unlocked(
                executable=executable,
                model_path=model_path,
                audio_path=audio_path,
                language=language,
                threads=threads,
                timeout_seconds=timeout_seconds,
            )


    async def _transcribe_unlocked(
        self,
        *,
        executable: Path,
        model_path: Path,
        audio_path: Path,
        language: str = "auto",
        threads: int = 4,
        timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        executable_path = self._trusted_file(
            executable, code="whisper_cpp_executable_invalid",
            maximum_bytes=256 * 1024 * 1024,
        )
        model = self._trusted_file(
            model_path, code="whisper_cpp_model_unavailable",
            maximum_bytes=self._MAX_MODEL_BYTES,
        )
        audio = self._trusted_file(
            audio_path, code="whisper_cpp_audio_invalid",
            maximum_bytes=self._MAX_AUDIO_BYTES,
        )
        if model.suffix.lower() != ".bin":
            raise WhisperCppRuntimeError("whisper_cpp_model_format_unsupported")
        if os.name == "nt" or not os.access(executable_path, os.X_OK):
            raise WhisperCppRuntimeError("whisper_cpp_host_unsupported")
        if audio.suffix.lower() not in self._AUDIO_SUFFIXES:
            raise WhisperCppRuntimeError("whisper_cpp_audio_format_unsupported")
        if (
            not isinstance(language, str)
            or not (
                language == "auto"
                or (len(language) in (2, 3) and language.isascii() and language.isalpha())
            )
        ):
            raise WhisperCppRuntimeError("whisper_cpp_language_invalid")
        if isinstance(threads, bool) or not isinstance(threads, int) or not 1 <= threads <= 16:
            raise WhisperCppRuntimeError("whisper_cpp_thread_count_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 1800
        ):
            raise WhisperCppRuntimeError("whisper_cpp_deadline_invalid")

        with tempfile.TemporaryDirectory(prefix="myagent-whisper-") as output_dir:
            output_prefix = Path(output_dir) / "transcript"
            argv = [
                str(executable_path),
                "--model", str(model),
                "--file", str(audio),
                "--output-json",
                "--output-file", str(output_prefix),
                "--no-prints",
                "--threads", str(threads),
                "--language", language,
            ]
            process = None
            try:
                process = await asyncio.create_subprocess_exec(
                    *argv,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=str(executable_path.parent),
                    env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                    start_new_session=True,
                )
                await asyncio.wait_for(process.wait(), timeout=float(timeout_seconds))
            except TimeoutError as exc:
                if process is not None:
                    await self._terminate(process)
                raise WhisperCppRuntimeError("whisper_cpp_inference_timeout") from exc
            except asyncio.CancelledError:
                if process is not None:
                    await self._terminate(process)
                raise
            except (OSError, ValueError, asyncio.SubprocessError) as exc:
                if process is not None and process.returncode is None:
                    await self._terminate(process)
                raise WhisperCppRuntimeError("whisper_cpp_process_start_failed") from exc

            if process.returncode != 0:
                raise WhisperCppRuntimeError("whisper_cpp_inference_failed")
            result_path = output_prefix.with_suffix(".json")
            try:
                if result_path.is_symlink() or not result_path.is_file():
                    raise WhisperCppRuntimeError("whisper_cpp_response_invalid")
                if result_path.stat().st_size > self._MAX_RESULT_BYTES:
                    raise WhisperCppRuntimeError("whisper_cpp_response_too_large")
                payload = json.loads(result_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise WhisperCppRuntimeError("whisper_cpp_response_invalid") from exc
            transcription = payload.get("transcription") if isinstance(payload, dict) else None
            if not isinstance(transcription, list) or len(transcription) > 100_000:
                raise WhisperCppRuntimeError("whisper_cpp_response_invalid")
            segments = []
            text_parts = []
            for item in transcription:
                if not isinstance(item, dict) or not isinstance(item.get("text"), str):
                    raise WhisperCppRuntimeError("whisper_cpp_response_invalid")
                segment_text = item["text"]
                if len(segment_text) > 100_000:
                    raise WhisperCppRuntimeError("whisper_cpp_response_invalid")
                text_parts.append(segment_text)
                segments.append({
                    "text": segment_text,
                    "timestamps": item.get("timestamps")
                    if isinstance(item.get("timestamps"), dict) else {},
                })
            text = "".join(text_parts).strip()
            if not text:
                raise WhisperCppRuntimeError("whisper_cpp_empty_transcription")
            return {
                "status": "completed",
                "text": text,
                "segments": segments,
                "task": "automatic_speech_recognition",
                "runtime_id": self.runtime_id,
                "transcription_enabled": True,
                "generation_enabled": False,
            }

    async def generate(
        self, *, executable: Path, model_path: Path, prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        del executable, model_path, prompt, options
        raise WhisperCppRuntimeError("whisper_cpp_audio_input_required")
