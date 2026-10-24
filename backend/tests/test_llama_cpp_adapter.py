import os
import platform
import struct
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from agent.inference import (
    LlamaCppCliAdapter, ModelFormat, ModelInspection, ModelInspector,
    RuntimeAdapterError, RuntimeRegistry, SystemProfile,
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
            inspection = ModelInspection(
                str(Path(temp) / "model.gguf"), ModelFormat.GGUF, 1024,
                True, True, "INSPECTION_OK", "test fixture",
            )
            result = RuntimeRegistry(executable).resolve_runtime(inspection, "darwin")
            self.assertTrue(result.supported)
            self.assertEqual(result.runtime_id, "llama.cpp-cli")
            self.assertEqual(
                RuntimeRegistry().resolve_runtime(inspection, "darwin").reason_code,
                "RUNTIME_NOT_INSTALLED",
            )

    def test_runs_approved_model_without_shell_and_returns_stdout(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model = root / "tiny.gguf"
            model.write_bytes(_gguf())
            executable = Path(temp) / "llama-cli"
            executable.write_text(
                "#!/bin/sh\nexec /bin/echo adapter-test-output\n",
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


    def test_rejects_output_larger_than_capture_limit(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "models"
            root.mkdir()
            model = root / "tiny.gguf"
            model.write_bytes(_gguf())
            executable = Path(temp) / "llama-cli"
            executable.write_text(
                "#!/bin/sh\nprintf '%s' 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'\nexec /bin/sleep 10\n",
                encoding="utf-8",
            )
            executable.chmod(0o700)
            adapter = LlamaCppCliAdapter(
                executable, GGUFPlanningService(ModelInspector([root])), timeout_seconds=5
            )
            adapter.MAX_CAPTURE_BYTES = 64
            profile = SystemProfile("darwin", "arm64", 64 * 1024**3, 48 * 1024**3)
            with self.assertRaisesRegex(RuntimeAdapterError, "output exceeded the capture limit"):
                adapter.generate(model, "hello", profile)

    def test_timeout_must_be_finite_positive_number(self):
        with TemporaryDirectory() as temp:
            executable = Path(temp) / "llama-cli"
            executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            executable.chmod(0o700)
            for timeout in (0, -1, float("nan"), float("inf"), True, "5"):
                with self.subTest(timeout=timeout):
                    with self.assertRaisesRegex(ValueError, "finite positive number"):
                        LlamaCppCliAdapter(executable, object(), timeout_seconds=timeout)



    @unittest.skipUnless(
        os.environ.get("MYAGENT_LLAMA_CPP_EXECUTABLE")
        and os.environ.get("MYAGENT_GGUF_MODEL")
        and os.environ.get("MYAGENT_SYSTEM_TOTAL_RAM_BYTES")
        and os.environ.get("MYAGENT_SYSTEM_AVAILABLE_RAM_BYTES"),
        "explicit local llama.cpp, GGUF, and RAM environment variables are required",
    )
    def test_real_runtime_smoke(self):
        """Opt-in real-model smoke test. Never downloads or installs anything."""
        executable = Path(os.environ["MYAGENT_LLAMA_CPP_EXECUTABLE"]).expanduser()
        model = Path(os.environ["MYAGENT_GGUF_MODEL"]).expanduser()
        self.assertTrue(executable.is_absolute())
        self.assertTrue(model.is_absolute())
        self.assertTrue(model.is_file())
        profile = SystemProfile(
            "darwin" if sys.platform == "darwin" else sys.platform,
            platform.machine(),
            int(os.environ["MYAGENT_SYSTEM_TOTAL_RAM_BYTES"]),
            int(os.environ["MYAGENT_SYSTEM_AVAILABLE_RAM_BYTES"]),
        )
        adapter = LlamaCppCliAdapter(
            executable,
            GGUFPlanningService(ModelInspector([model.parent])),
            timeout_seconds=180,
        )
        output = adapter.generate(model, "Reply briefly with a greeting.", profile, max_tokens=16)
        self.assertTrue(output.strip(), "real llama.cpp generation returned empty output")

if __name__ == "__main__":
    unittest.main()
