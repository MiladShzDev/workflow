import os
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference import (
    LlamaCppCliAdapter, ModelInspector, RuntimeAdapterError,
    RuntimeRegistry, SystemProfile,
)
from agent.inference.gguf_planning import GGUFPlanningService


def _string(value):
    raw = value.encode("utf-8")
    return struct.pack("<Q", len(raw)) + raw


def _gguf():
    architecture = _string("general.architecture") + struct.pack("<I", 8) + _string("llama")
    context = _string("llama.context_length") + struct.pack("<I", 4) + struct.pack("<I", 4096)
    entries = architecture + context
    return b"GGUF" + struct.pack("<IQQ", 3, 0, 2) + entries


class LlamaCppAdapterTests(unittest.TestCase):
    def test_resolves_only_explicit_executable_path(self):
        with TemporaryDirectory() as temp:
            executable = Path(temp) / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            result = RuntimeRegistry(executable).resolve_runtime(
                type("Inspection", (), {
                    "format": __import__("agent.inference.models", fromlist=["ModelFormat"]).ModelFormat.GGUF,
                    "runnable_candidate": True,
                })(),
                "darwin",
            )
            self.assertTrue(result.supported)
            self.assertEqual(result.runtime_id, "llama.cpp-cli")
            self.assertEqual(RuntimeRegistry().resolve_runtime(
                type("Inspection", (), {
                    "format": __import__("agent.inference.models", fromlist=["ModelFormat"]).ModelFormat.GGUF,
                    "runnable_candidate": True,
                })(), "darwin").reason_code, "RUNTIME_NOT_INSTALLED")

    def test_runs_approved_model_without_shell_and_returns_stdout(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model = root / "tiny.gguf"
            model.write_bytes(_gguf())
            executable = Path(temp) / "llama-cli"
            executable.write_text(
                "#!/usr/bin/env python3\nimport sys\nprint('adapter-test-output')\n",
                encoding="utf-8",
            )
            executable.chmod(0o700)
            service = GGUFPlanningService(ModelInspector([root]))
            adapter = LlamaCppCliAdapter(executable, service, timeout_seconds=5)
            profile = SystemProfile("darwin", "arm64", 64 * 1024**3, 48 * 1024**3)
            self.assertEqual(adapter.generate(model, "Say hello", profile), "adapter-test-output")
            self.assertFalse(adapter.cancel())

    def test_rejects_insufficient_memory_before_launch(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model = root / "tiny.gguf"
            model.write_bytes(_gguf())
            executable = Path(temp) / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            adapter = LlamaCppCliAdapter(
                executable, GGUFPlanningService(ModelInspector([root]))
            )
            profile = SystemProfile("darwin", "arm64", 8 * 1024**3, 1)
            with self.assertRaisesRegex(RuntimeAdapterError, "Insufficient available RAM"):
                adapter.generate(model, "hello", profile)

    def test_validates_prompt_and_generation_limit(self):
        with TemporaryDirectory() as temp:
            executable = Path(temp) / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            adapter = LlamaCppCliAdapter(executable, object())
            profile = SystemProfile("darwin", "arm64", 8, 8)
            with self.assertRaises(ValueError):
                adapter.generate("unused.gguf", " ", profile)
            with self.assertRaises(ValueError):
                adapter.generate("unused.gguf", "hello", profile, max_tokens=5000)


if __name__ == "__main__":
    unittest.main()
