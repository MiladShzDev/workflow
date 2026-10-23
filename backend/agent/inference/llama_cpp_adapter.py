"""Bounded llama.cpp CLI adapter; no shell, implicit downloads, or workspace access."""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
from pathlib import Path

from agent.inference.gguf_planning import GGUFPlanningService
from agent.inference.gguf_parser import GGUFParseError
from agent.inference.models import SystemProfile


class RuntimeAdapterError(RuntimeError):
    """A stable, user-safe native runtime failure."""


class LlamaCppCliAdapter:
    """Run an explicitly configured llama.cpp CLI against an approved GGUF model.

    This adapter is intentionally synchronous: callers should invoke it from a
    worker thread, not an async event loop. Cancellation terminates the one
    active child process; process exit releases runtime-owned model resources.
    """

    RUNTIME_ID = "llama.cpp-cli"
    MAX_PROMPT_CHARS = 100_000
    MAX_GENERATION_TOKENS = 4096
    MAX_CAPTURE_BYTES = 2 * 1024 * 1024

    def __init__(
        self,
        executable_path: str | Path,
        planning_service: GGUFPlanningService,
        *,
        timeout_seconds: float = 120.0,
    ) -> None:
        executable = Path(executable_path).expanduser()
        if not executable.is_absolute():
            raise ValueError("llama.cpp executable path must be absolute")
        try:
            executable = executable.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise ValueError("llama.cpp executable does not exist") from exc
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise ValueError("llama.cpp executable must be a runnable regular file")
        if isinstance(timeout_seconds, bool) or timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self._executable = executable
        self._planning_service = planning_service
        self._timeout_seconds = timeout_seconds
        self._lock = threading.Lock()
        self._active: tuple[subprocess.Popen[bytes], threading.Event] | None = None

    def generate(
        self,
        model_path: str | Path,
        prompt: str,
        profile: SystemProfile,
        *,
        max_tokens: int = 256,
    ) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        if len(prompt) > self.MAX_PROMPT_CHARS:
            raise ValueError("prompt exceeds the configured character limit")
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= self.MAX_GENERATION_TOKENS:
            raise ValueError("max_tokens must be between 1 and 4096")

        try:
            plan = self._planning_service.inspect_and_estimate(str(model_path), profile)
        except (GGUFParseError, OSError, ValueError) as exc:
            raise RuntimeAdapterError("Model inspection, metadata parsing, or planning was rejected") from exc
        if not plan.estimate.fits_available_ram:
            raise RuntimeAdapterError("Insufficient available RAM according to the advisory resource estimate")

        command = [
            str(self._executable), "-m", plan.inspection.path,
            "-p", prompt, "-n", str(max_tokens), "--no-display-prompt",
        ]
        with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
            with self._lock:
                if self._active is not None:
                    raise RuntimeAdapterError("A generation is already active")
                try:
                    process = subprocess.Popen(
                        command, stdin=subprocess.DEVNULL, stdout=stdout_file,
                        stderr=stderr_file, shell=False, close_fds=True,
                    )
                except OSError as exc:
                    raise RuntimeAdapterError("Could not start the configured llama.cpp executable") from exc
                cancellation = threading.Event()
                self._active = (process, cancellation)

            try:
                try:
                    return_code = process.wait(timeout=self._timeout_seconds)
                except subprocess.TimeoutExpired as exc:
                    self._stop_process(process)
                    raise RuntimeAdapterError("llama.cpp generation timed out") from exc
                cancelled = cancellation.is_set()
                stdout_file.seek(0)
                stderr_file.seek(0)
                stdout = stdout_file.read(self.MAX_CAPTURE_BYTES + 1)
                stderr = stderr_file.read(self.MAX_CAPTURE_BYTES + 1)
                if len(stdout) > self.MAX_CAPTURE_BYTES or len(stderr) > self.MAX_CAPTURE_BYTES:
                    raise RuntimeAdapterError("llama.cpp output exceeded the capture limit")
                if cancelled:
                    raise RuntimeAdapterError("llama.cpp generation was cancelled")
                if return_code != 0:
                    # Do not expose arbitrary runtime stderr in the exception.
                    raise RuntimeAdapterError(f"llama.cpp exited with status {return_code}")
                try:
                    return stdout.decode("utf-8").strip()
                except UnicodeDecodeError as exc:
                    raise RuntimeAdapterError("llama.cpp returned non-UTF-8 output") from exc
            finally:
                with self._lock:
                    if self._active is not None and self._active[0] is process:
                        self._active = None

    def cancel(self) -> bool:
        """Terminate the active generation; return False when none is active."""
        with self._lock:
            active = self._active
            if active is None:
                return False
            process, cancellation = active
            cancellation.set()
            self._active = None
        self._stop_process(process)
        return True

    @staticmethod
    def _stop_process(process: subprocess.Popen[bytes]) -> None:
        if process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2.0)
