"""MYAGENT-owned Piper TTS driver for an already-managed CLI executable.

The adapter accepts only a local ONNX voice and its adjacent JSON config. It
uses Piper's documented stdin/--model/--output-file interface and never fetches
voices, installs packages, or invokes a shell.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import platform
import signal
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceHealth,
    RuntimeInferenceHostTarget,
)


class PiperRuntimeError(RuntimeError):
    """Stable failure raised by the Piper TTS adapter."""

    code = "PIPER_SYNTHESIS_FAILED"


class PiperManagedRuntimeInferenceAdapter:
    """Bounded text-to-speech execution through an existing Piper CLI."""

    runtime_id = "piper"
    source_repository = "OHF-Voice/piper1-gpl"
    runtime_capabilities = ("piper-text-to-speech",)
    supported_formats = ("onnx",)
    supported_tasks = ("text_to_speech",)
    declared_formats = supported_formats
    declared_tasks = supported_tasks
    # The upstream binary release documents desktop Linux amd64. Do not infer
    # macOS, Windows, ARM desktop, CUDA, or other accelerator support here.
    supported_host_targets = (
        RuntimeInferenceHostTarget("linux", "x86_64", "generic", "cpu"),
    )
    execution_ready = True

    _MAX_EXECUTABLE_BYTES = 256 * 1024 * 1024
    _MAX_MODEL_BYTES = 2 * 1024 * 1024 * 1024
    _MAX_CONFIG_BYTES = 4 * 1024 * 1024
    _MAX_TEXT_CHARS = 20_000
    _MAX_AUDIO_BYTES = 100 * 1024 * 1024

    def __init__(self) -> None:
        self._semaphore = asyncio.Semaphore(1)

    @staticmethod
    def _host_supported() -> bool:
        return (
            platform.system().lower() == "linux"
            and platform.machine().lower() in {"x86_64", "amd64"}
        )

    def supports(self, *, model_format: str, task: str) -> bool:
        return model_format == "onnx" and task == "text_to_speech"

    @staticmethod
    def _trusted_file(
        path: Path, *, code: str, maximum_bytes: int, executable: bool = False
    ) -> Path:
        if not isinstance(path, Path) or not path.is_absolute() or path.is_symlink():
            raise PiperRuntimeError(code)
        try:
            resolved = path.resolve(strict=True)
            stat_result = resolved.stat()
            if (
                not resolved.is_file()
                or stat_result.st_size < 1
                or stat_result.st_size > maximum_bytes
                or (executable and not os.access(resolved, os.X_OK))
            ):
                raise PiperRuntimeError(code)
            return resolved
        except (OSError, RuntimeError, ValueError) as exc:
            raise PiperRuntimeError(code) from exc

    def _model_files(self, model_path: Path) -> tuple[Path, Path]:
        model = self._trusted_file(
            model_path, code="piper_model_invalid", maximum_bytes=self._MAX_MODEL_BYTES
        )
        if model.suffix.lower() != ".onnx":
            raise PiperRuntimeError("piper_model_format_unsupported")
        config_path = model.with_suffix(model.suffix + ".json")
        config = self._trusted_file(
            config_path, code="piper_model_config_invalid",
            maximum_bytes=self._MAX_CONFIG_BYTES,
        )
        try:
            payload = json.loads(config.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise PiperRuntimeError("piper_model_config_invalid") from exc
        if not isinstance(payload, dict):
            raise PiperRuntimeError("piper_model_config_invalid")
        return model, config

    async def health_check(
        self, *, executable: Path | None
    ) -> RuntimeInferenceHealth:
        try:
            if not self._host_supported():
                raise PiperRuntimeError("piper_host_unsupported")
            if not isinstance(executable, Path):
                raise PiperRuntimeError("piper_executable_invalid")
            resolved = self._trusted_file(
                executable, code="piper_executable_invalid",
                maximum_bytes=self._MAX_EXECUTABLE_BYTES, executable=True,
            )
            process = await asyncio.create_subprocess_exec(
                str(resolved), "--help",
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                cwd=str(resolved.parent),
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                start_new_session=(os.name != "nt"),
            )
            try:
                await asyncio.wait_for(process.wait(), timeout=5.0)
            except TimeoutError:
                await self._terminate(process)
                raise PiperRuntimeError("piper_health_probe_timeout")
            if process.returncode not in (0,):
                raise PiperRuntimeError("piper_health_probe_failed")
        except asyncio.CancelledError:
            if "process" in locals():
                await self._terminate(process)
            raise
        except (OSError, ValueError, asyncio.SubprocessError, PiperRuntimeError):
            return RuntimeInferenceHealth(
                self.runtime_id, False, False, "PIPER_HEALTH_PROBE_FAILED"
            )
        return RuntimeInferenceHealth(
            self.runtime_id, True, True, "RUNTIME_HEALTHY_MODEL_NOT_PROBED"
        )

    @staticmethod
    async def _terminate(process: asyncio.subprocess.Process) -> None:
        if process.returncode is not None:
            return
        try:
            if os.name != "nt":
                os.killpg(process.pid, signal.SIGTERM)
            else:
                process.terminate()
        except ProcessLookupError:
            pass
        try:
            await asyncio.wait_for(process.wait(), timeout=2.0)
        except TimeoutError:
            try:
                if os.name != "nt":
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
            except ProcessLookupError:
                pass
            await process.wait()

    async def synthesize(
        self,
        *,
        executable: Path,
        model_path: Path,
        text: str,
        speaker_id: int | None = None,
        timeout_seconds: float = 600.0,
    ) -> bytes:
        if (
            not isinstance(text, str) or not text.strip()
            or len(text) > self._MAX_TEXT_CHARS or "\x00" in text
        ):
            raise PiperRuntimeError("piper_text_invalid")
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 1 <= timeout_seconds <= 1800
        ):
            raise PiperRuntimeError("piper_deadline_invalid")
        if speaker_id is not None and (
            isinstance(speaker_id, bool) or not isinstance(speaker_id, int)
            or not 0 <= speaker_id <= 4095
        ):
            raise PiperRuntimeError("piper_speaker_id_invalid")

        binary = self._trusted_file(
            executable, code="piper_executable_invalid",
            maximum_bytes=self._MAX_EXECUTABLE_BYTES, executable=True,
        )
        model, _ = self._model_files(model_path)
        if not self._host_supported():
            raise PiperRuntimeError("piper_host_unsupported")

        async with self._semaphore:
            with tempfile.TemporaryDirectory(prefix="myagent-piper-") as output_dir:
                output_path = Path(output_dir) / "speech.wav"
                argv = [
                    str(binary), "--model", str(model),
                    "--output_file", str(output_path),
                ]
                if speaker_id is not None:
                    argv.extend(["--speaker", str(speaker_id)])
                process = None
                try:
                    process = await asyncio.create_subprocess_exec(
                        *argv,
                        stdin=asyncio.subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        cwd=str(binary.parent),
                        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
                        start_new_session=(os.name != "nt"),
                    )
                    await asyncio.wait_for(
                        process.communicate(text.encode("utf-8")),
                        timeout=float(timeout_seconds),
                    )
                except TimeoutError as exc:
                    if process is not None:
                        await self._terminate(process)
                    raise PiperRuntimeError("piper_synthesis_timeout") from exc
                except asyncio.CancelledError:
                    if process is not None:
                        await self._terminate(process)
                    raise
                except (OSError, ValueError, asyncio.SubprocessError) as exc:
                    if process is not None and process.returncode is None:
                        await self._terminate(process)
                    raise PiperRuntimeError("piper_process_start_failed") from exc

                if process.returncode != 0:
                    raise PiperRuntimeError("piper_synthesis_failed")
                try:
                    if output_path.is_symlink() or not output_path.is_file():
                        raise PiperRuntimeError("piper_audio_output_invalid")
                    if not 44 <= output_path.stat().st_size <= self._MAX_AUDIO_BYTES:
                        raise PiperRuntimeError("piper_audio_output_invalid")
                    with wave.open(str(output_path), "rb") as wav_file:
                        if (
                            wav_file.getnchannels() != 1
                            or wav_file.getsampwidth() != 2
                            or wav_file.getframerate() <= 0
                            or wav_file.getnframes() <= 0
                        ):
                            raise PiperRuntimeError("piper_audio_format_invalid")
                    audio = output_path.read_bytes()
                except (OSError, EOFError, wave.Error) as exc:
                    raise PiperRuntimeError("piper_audio_output_invalid") from exc
                if not audio.startswith(b"RIFF") or audio[8:12] != b"WAVE":
                    raise PiperRuntimeError("piper_audio_output_invalid")
                return audio

    async def generate(
        self,
        *,
        executable: Path,
        model_path: Path,
        prompt: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        if (
            not isinstance(options, dict)
            or set(options) - {"speaker_id", "timeout_seconds"}
        ):
            raise PiperRuntimeError("piper_generation_options_invalid")
        audio = await self.synthesize(
            executable=executable,
            model_path=model_path,
            text=prompt,
            speaker_id=options.get("speaker_id"),
            timeout_seconds=options.get("timeout_seconds", 600),
        )
        return {
            "status": "completed",
            "audio_base64": base64.b64encode(audio).decode("ascii"),
            "audio_format": "wav",
            "task": "text_to_speech",
            "runtime_id": self.runtime_id,
            "transcription_enabled": False,
            "generation_enabled": True,
        }
