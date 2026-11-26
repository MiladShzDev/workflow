import asyncio
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.whisper_cpp_runtime_adapter import (
    WhisperCppManagedRuntimeInferenceAdapter,
    WhisperCppRuntimeError,
)


class _Process:
    def __init__(self, *, returncode=None, wait_callback=None):
        self.pid = 12345
        self.returncode = returncode
        self._wait_callback = wait_callback

    async def wait(self):
        if self._wait_callback is not None:
            self._wait_callback()
        self.returncode = 0
        return 0


class WhisperCppManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if os.name == "nt":
            self.skipTest("whisper.cpp build target is not declared for Windows")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.executable = self.root / "whisper-cli"
        self.model = self.root / "ggml-base.bin"
        self.audio = self.root / "sample.wav"
        for path in (self.executable, self.model, self.audio):
            path.write_bytes(b"trusted-test-fixture")
        self.executable.chmod(0o755)
        self.adapter = WhisperCppManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_asr_and_pinned_macos_arm64_cpu_target(self):
        self.assertTrue(self.adapter.supports(
            model_format="whisper", task="automatic_speech_recognition"
        ))
        self.assertFalse(self.adapter.supports(
            model_format="whisper", task="text_generation"
        ))
        self.assertEqual(self.adapter.source_repository, "ggml-org/whisper.cpp")
        self.assertEqual(self.adapter.supported_host_targets[0].os_name, "darwin")
        self.assertEqual(self.adapter.supported_host_targets[0].architecture, "arm64")
        self.assertEqual(self.adapter.supported_host_targets[0].backend, "cpu")

    async def test_transcribe_uses_fixed_cli_contract_and_parses_bounded_json(self):
        def write_result():
            prefix = Path(argv[argv.index("--output-file") + 1])
            prefix.with_suffix(".json").write_text(json.dumps({
                "transcription": [
                    {"text": " Hello", "timestamps": {"from": "00:00:00.000"}},
                    {"text": " world."},
                ]
            }), encoding="utf-8")

        argv = []

        async def spawn(*args, **kwargs):
            argv.extend(args)
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
            self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
            self.assertTrue(kwargs["start_new_session"])
            return _Process(wait_callback=write_result)

        with patch(
            "agent.inference.whisper_cpp_runtime_adapter.asyncio.create_subprocess_exec",
            new=spawn,
        ):
            result = await self.adapter.transcribe(
                executable=self.executable,
                model_path=self.model,
                audio_path=self.audio,
                language="en",
                threads=2,
                timeout_seconds=30,
            )

        self.assertEqual(result["text"], "Hello world.")
        self.assertEqual(result["task"], "automatic_speech_recognition")
        self.assertEqual(argv[1:3], ["--model", str(self.model.resolve())])
        self.assertIn("--output-json", argv)
        self.assertIn("--no-prints", argv)
        self.assertEqual(argv[argv.index("--language") + 1], "en")

    async def test_rejects_audio_format_before_process_start(self):
        unsupported = self.root / "sample.m4a"
        unsupported.write_bytes(b"audio")
        with (
            patch(
                "agent.inference.whisper_cpp_runtime_adapter.asyncio.create_subprocess_exec"
            ) as spawn,
            self.assertRaisesRegex(
                WhisperCppRuntimeError, "whisper_cpp_audio_format_unsupported"
            ),
        ):
            await self.adapter.transcribe(
                executable=self.executable,
                model_path=self.model,
                audio_path=unsupported,
            )
        spawn.assert_not_called()

    async def test_rejects_symlinked_model_and_invalid_limits(self):
        link = self.root / "model-link.bin"
        try:
            link.symlink_to(self.model)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaisesRegex(
            WhisperCppRuntimeError, "whisper_cpp_model_unavailable"
        ):
            await self.adapter.transcribe(
                executable=self.executable,
                model_path=link,
                audio_path=self.audio,
            )
        with self.assertRaisesRegex(
            WhisperCppRuntimeError, "whisper_cpp_thread_count_invalid"
        ):
            await self.adapter.transcribe(
                executable=self.executable,
                model_path=self.model,
                audio_path=self.audio,
                threads=0,
            )

    async def test_transcriptions_are_serialized_by_adapter_semaphore(self):
        active = 0
        maximum_active = 0

        async def fake_transcribe(**kwargs):
            nonlocal active, maximum_active
            del kwargs
            active += 1
            maximum_active = max(maximum_active, active)
            await asyncio.sleep(0.01)
            active -= 1
            return {"status": "completed", "text": "ok"}

        self.adapter._transcribe_unlocked = fake_transcribe
        await asyncio.gather(
            self.adapter.transcribe(
                executable=self.executable,
                model_path=self.model,
                audio_path=self.audio,
            ),
            self.adapter.transcribe(
                executable=self.executable,
                model_path=self.model,
                audio_path=self.audio,
            ),
        )
        self.assertEqual(maximum_active, 1)

    async def test_health_probe_uses_bounded_version_command(self):
        async def spawn(*args, **kwargs):
            self.assertEqual(args, (str(self.executable.resolve()), "--version"))
            self.assertEqual(kwargs["start_new_session"], True)
            return _Process()

        with patch(
            "agent.inference.whisper_cpp_runtime_adapter.asyncio.create_subprocess_exec",
            new=spawn,
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.runtime_id, "whisper.cpp")


if __name__ == "__main__":
    unittest.main()
