"""Bounded llama.cpp CLI adapter; no shell, implicit downloads, or workspace access."""

from __future__ import annotations

import math
import os
import subprocess
import threading
import time
from pathlib import Path
from typing import BinaryIO

from agent.inference.gguf_planning import GGUFPlanningService
from agent.inference.gguf_parser import GGUFParseError
from agent.inference.models import SystemProfile


class RuntimeAdapterError(RuntimeError):
    """A stable, user-safe native runtime failure."""


class LlamaCppCliAdapter:
    """Run an explicitly configured llama.cpp CLI against an approved GGUF model.

    This adapter is intentionally synchronous: callers should invoke it from a
    worker thread, not an async event loop. Output pipes are drained concurrently
    and only a bounded prefix is retained, preventing child output from consuming
    unbounded temporary-disk space. Cancellation terminates the active child;
    process exit releases runtime-owned model resources.
    """

    RUNTIME_ID = "llama.cpp-cli"
    MAX_PROMPT_CHARS = 100_000
    MAX_GENERATION_TOKENS = 4096
    MAX_CAPTURE_BYTES = 2 * 1024 * 1024
    _READ_CHUNK_BYTES = 64 * 1024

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
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
            raise ValueError("timeout_seconds must be a finite positive number")
        try:
            timeout_value = float(timeout_seconds)
        except (OverflowError, ValueError) as exc:
            raise ValueError("timeout_seconds must be a finite positive number") from exc
        if not math.isfinite(timeout_value) or timeout_value <= 0:
            raise ValueError("timeout_seconds must be a finite positive number")
        self._executable = executable
        self._planning_service = planning_service
        self._timeout_seconds = timeout_value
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
        with self._lock:
            if self._active is not None:
                raise RuntimeAdapterError("A generation is already active")
            try:
                process = subprocess.Popen(
                    command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, shell=False, close_fds=True,
                )
            except OSError as exc:
                raise RuntimeAdapterError("Could not start the configured llama.cpp executable") from exc
            cancellation = threading.Event()
            self._active = (process, cancellation)

        stdout_chunks: list[bytes] = []
        stderr_chunks: list[bytes] = []
        output_exceeded = threading.Event()
        stdout_reader = threading.Thread(
            target=self._drain_stream,
            args=(process.stdout, stdout_chunks, self.MAX_CAPTURE_BYTES, output_exceeded),
            daemon=True,
        )
        stderr_reader = threading.Thread(
            target=self._drain_stream,
            args=(process.stderr, stderr_chunks, self.MAX_CAPTURE_BYTES, output_exceeded),
            daemon=True,
        )
        stdout_reader.start()
        stderr_reader.start()

        try:
            deadline = time.monotonic() + self._timeout_seconds
            while True:
                if output_exceeded.is_set():
                    self._stop_process(process)
                    process.wait()
                    raise RuntimeAdapterError("llama.cpp output exceeded the capture limit")

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    self._stop_process(process)
                    process.wait()
                    # Drain both pipes before classifying the terminal condition.
                    # A child may have emitted over-limit output just before the
                    # deadline while the reader thread has not yet been scheduled.
                    stdout_reader.join()
                    stderr_reader.join()
                    if output_exceeded.is_set():
                        raise RuntimeAdapterError("llama.cpp output exceeded the capture limit")
                    raise RuntimeAdapterError("llama.cpp generation timed out")
                try:
                    return_code = process.wait(timeout=min(0.05, remaining))
                    break
                except subprocess.TimeoutExpired:
                    continue

            stdout_reader.join()
            stderr_reader.join()
            if output_exceeded.is_set():
                raise RuntimeAdapterError("llama.cpp output exceeded the capture limit")
            if cancellation.is_set():
                raise RuntimeAdapterError("llama.cpp generation was cancelled")
            if return_code != 0:
                # Do not expose arbitrary runtime stderr in the exception.
                raise RuntimeAdapterError(f"llama.cpp exited with status {return_code}")
            try:
                return b"".join(stdout_chunks).decode("utf-8").strip()
            except UnicodeDecodeError as exc:
                raise RuntimeAdapterError("llama.cpp returned non-UTF-8 output") from exc
        finally:
            if process.poll() is None:
                self._stop_process(process)
            stdout_reader.join()
            stderr_reader.join()
            with self._lock:
                if self._active is not None and self._active[0] is process:
                    self._active = None

    @classmethod
    def _drain_stream(
        cls,
        stream: BinaryIO | None,
        captured: list[bytes],
        limit: int,
        overflow: threading.Event,
    ) -> None:
        """Drain a child pipe fully while retaining at most limit + 1 bytes."""
        if stream is None:
            return
        retained = 0
        try:
            while True:
                # read1() performs at most one raw read, avoiding BufferedReader.read()
                # waiting to fill a large buffer when the child emits a short output burst.
                chunk = stream.read1(cls._READ_CHUNK_BYTES)
                if not chunk:
                    return
                remaining = limit + 1 - retained
                if remaining > 0:
                    kept = chunk[:remaining]
                    captured.append(kept)
                    retained += len(kept)
                if len(chunk) > max(remaining, 0) or retained > limit:
                    overflow.set()
        finally:
            stream.close()

    def cancel(self) -> bool:
        """Terminate the active generation; return False when none is active."""
        with self._lock:
            active = self._active
            if active is None:
                return False
            process, cancellation = active
            cancellation.set()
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
