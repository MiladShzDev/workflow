"""Explicit GGUF prompt execution using an already-configured llama.cpp CLI.

The selected model path is treated as untrusted input. No shell is used and this
adapter never downloads, installs, or activates a runtime.
"""
from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path
from typing import Any

from agent.inference.runtime import RuntimeRegistry
from agent.inference.gguf_artifacts import is_auxiliary_gguf_artifact


class GGUFInferenceError(RuntimeError):
    """A local GGUF model could not be loaded or run safely."""


_MAX_MODEL_BYTES = 64 * 1024**3
_MAX_PROMPT_CHARS = 100_000
_MAX_GENERATION_TOKENS = 2048
_MAX_OUTPUT_CHARS = 2_000_000


class GGUFInferenceService:
    def __init__(self, registry: RuntimeRegistry, *, timeout_seconds: float = 600.0):
        if not 1 <= timeout_seconds <= 1800:
            raise ValueError("timeout_seconds must be between 1 and 1800")
        self._registry = registry
        self._timeout_seconds = timeout_seconds

    @staticmethod
    def _validate_model_path(value: Any) -> tuple[Path, int]:
        if not isinstance(value, str) or not value.strip() or len(value) > 4096:
            raise GGUFInferenceError("invalid_model_path")
        raw = Path(value).expanduser()
        if not raw.is_absolute() or raw.is_symlink():
            raise GGUFInferenceError("model_path_must_be_absolute_and_not_symlink")
        try:
            resolved = raw.resolve(strict=True)
            stat = resolved.stat()
        except (OSError, RuntimeError, ValueError) as exc:
            raise GGUFInferenceError("model_file_unavailable") from exc
        if not resolved.is_file() or not os.access(resolved, os.R_OK):
            raise GGUFInferenceError("model_file_not_readable")
        if resolved.suffix.lower() != ".gguf":
            raise GGUFInferenceError("unsupported_model_format")
        if is_auxiliary_gguf_artifact(resolved.name):
            raise GGUFInferenceError("auxiliary_gguf_artifact_not_runnable")
        if stat.st_size <= 0 or stat.st_size > _MAX_MODEL_BYTES:
            raise GGUFInferenceError("model_file_size_out_of_bounds")
        return resolved, stat.st_size

    @staticmethod
    def _extract_response(stdout: str, prompt: str) -> str:
        """Return only generated text, excluding llama-cli terminal framing."""
        normalized = stdout.replace("\r\n", "\n").replace("\r", "\n")
        marker = re.compile(
            r"(?:^|\n)>\s*" + re.escape(prompt) + r"\s*\n"
        )
        matches = list(marker.finditer(normalized))
        if matches:
            output = normalized[matches[-1].end():]
        else:
            output = normalized
            # Some builds suppress the prompt echo but still prefix the answer
            # with the interactive Assistant role after their startup banner.
            assistant_marker = re.search(
                r"(?im)^\\s*Assistant\\s*:\\s*", output
            )
            if assistant_marker:
                output = output[assistant_marker.end():]

        # llama-cli prints timing and interactive shutdown markers after output.
        output = re.split(r"\n\s*\[\s*Prompt\s*:", output, maxsplit=1)[0]
        output = re.sub(r"\n>\s*(?:\n|$)", "", output)
        output = re.sub(r"\nExiting\.\.\.\s*$", "", output)

        # Conversation-style prompts can make the model repeat its role label.
        output = re.sub(
            r"^\s*Assistant\s*:\s*", "", output, count=1, flags=re.IGNORECASE
        )
        output = output.strip()

        # Never expose a startup banner as if it were a model answer when the
        # CLI did not emit a recognizable prompt boundary.
        if not matches and (
            "Loading model..." in output
            or "available commands:" in output
            or re.search(r"(?m)^build\s*:", output)
        ):
            return ""
        return output

    async def generate(
        self, *, model_path: Any, prompt: Any, max_tokens: Any = 512,
        threads: Any = 4, gpu_layers: Any = 0, context_size: Any = 4096
    ) -> dict[str, Any]:
        if not isinstance(prompt, str):
            raise GGUFInferenceError("invalid_prompt")
        prompt = prompt.strip()
        if not prompt or len(prompt) > _MAX_PROMPT_CHARS or "\x00" in prompt:
            raise GGUFInferenceError("invalid_prompt")
        if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= _MAX_GENERATION_TOKENS:
            raise GGUFInferenceError("invalid_max_tokens")

        if isinstance(threads, bool) or not isinstance(threads, int) or not 1 <= threads <= 64:
            raise GGUFInferenceError("invalid_threads")
        if isinstance(gpu_layers, bool) or not isinstance(gpu_layers, int) or not 0 <= gpu_layers <= 999:
            raise GGUFInferenceError("invalid_gpu_layers")
        if isinstance(context_size, bool) or not isinstance(context_size, int) or not 512 <= context_size <= 32768:
            raise GGUFInferenceError("invalid_context_size")

        model, model_size = self._validate_model_path(model_path)
        executable = self._registry.executable_path
        if executable is None:
            raise GGUFInferenceError("llama_cpp_runtime_not_configured")

        try:
            process = await asyncio.create_subprocess_exec(
                str(executable),
                "--model", str(model),
                "--prompt", prompt,
                "--n-predict", str(max_tokens),
                "--threads", str(threads),
                "--n-gpu-layers", str(gpu_layers),
                "--ctx-size", str(context_size),
                "--no-display-prompt",
                "--no-conversation",
                "--simple-io",
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, "NO_COLOR": "1"},
            )
        except (OSError, ValueError) as exc:
            raise GGUFInferenceError("llama_cpp_process_start_failed") from exc

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=self._timeout_seconds
            )
        except asyncio.TimeoutError as exc:
            process.kill()
            await process.communicate()
            raise GGUFInferenceError("inference_timeout") from exc
        except asyncio.CancelledError:
            # HTTP request cancellation must not orphan the model process.
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await process.communicate()
            raise

        raw_output = stdout.decode("utf-8", errors="replace")
        output = self._extract_response(raw_output, prompt)
        if process.returncode != 0:
            # Avoid returning arbitrary stderr to the UI; it may contain local paths.
            raise GGUFInferenceError(f"llama_cpp_exit_{process.returncode}")
        if not output:
            detail = stderr.decode("utf-8", errors="replace")[:2000].lower()
            if "out of memory" in detail or "failed to allocate" in detail:
                raise GGUFInferenceError("insufficient_memory_for_model")
            raise GGUFInferenceError("empty_model_response")
        if len(output) > _MAX_OUTPUT_CHARS:
            output = output[:_MAX_OUTPUT_CHARS]
        return {
            "status": "completed",
            "model_id": model.name,
            "model_path": str(model),
            "model_size_bytes": model_size,
            "response": output,
            "generation_enabled": True,
            "model_loaded": True,
            "runtime_id": "llama.cpp-cli",
            "runtime_acquisition_enabled": False,
            "max_tokens": max_tokens,
            "inference_settings": {"threads": threads, "gpu_layers": gpu_layers, "context_size": context_size},
        }
