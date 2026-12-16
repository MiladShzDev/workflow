import asyncio.subprocess as asyncio_subprocess
import base64
import json
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from agent.inference.piper_runtime_adapter import (
    PiperManagedRuntimeInferenceAdapter,
    PiperRuntimeError,
)


class _Process:
    def __init__(self, callback=None, returncode=0):
        self.callback = callback
        self.returncode = returncode
        self.pid = 12345

    async def communicate(self, data=None):
        if self.callback:
            self.callback(data)
        return b"", b""

    async def wait(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0

    def kill(self):
        self.returncode = -9


class PiperManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.executable = self.root / "piper"
        self.executable.write_bytes(b"piper-test-binary")
        self.executable.chmod(0o755)
        self.model = self.root / "voice.onnx"
        self.model.write_bytes(b"onnx-model")
        self.config = self.root / "voice.onnx.json"
        self.config.write_text(
            json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8"
        )
        self.adapter = PiperManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_onnx_tts_on_linux_x86_64_cpu(self):
        self.assertTrue(
            self.adapter.supports(model_format="onnx", task="text_to_speech")
        )
        self.assertFalse(
            self.adapter.supports(model_format="onnx", task="text_generation")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cpu"),
        )

    async def test_synthesize_uses_fixed_cli_and_parses_wav_output(self):
        captured = {}

        def write_wav(data):
            captured["input"] = data
            with wave.open(str(captured["output"]), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(22050)
                output.writeframes(b"\x00\x00" * 16)

        async def spawn(*args, **kwargs):
            captured["argv"] = args
            captured["output"] = args[args.index("--output_file") + 1]
            self.assertEqual(kwargs["stdin"], asyncio_subprocess.PIPE)
            self.assertEqual(kwargs["start_new_session"], True)
            return _Process(write_wav)

        with (
            patch(
                "agent.inference.piper_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.piper_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.piper_runtime_adapter.asyncio.create_subprocess_exec",
                new=spawn,
            ),
        ):
            audio = await self.adapter.synthesize(
                executable=self.executable,
                model_path=self.model,
                text="Hello from Piper",
                speaker_id=2,
                timeout_seconds=30,
            )

        self.assertTrue(audio.startswith(b"RIFF"))
        self.assertEqual(captured["input"], b"Hello from Piper")
        self.assertEqual(captured["argv"][1:5], (
            "--model", str(self.model.resolve()), "--output_file", captured["output"]
        ))
        self.assertEqual(captured["argv"][-2:], ("--speaker", "2"))

    async def test_generate_returns_bounded_wav_payload_contract(self):
        audio = b"RIFF" + b"\\x00" * 4 + b"WAVE" + b"payload"

        async def synthesize(**kwargs):
            self.assertEqual(kwargs["text"], "hello")
            return audio

        with patch.object(self.adapter, "synthesize", new=synthesize):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"speaker_id": 1},
            )

        self.assertEqual(result["task"], "text_to_speech")
        self.assertEqual(result["runtime_id"], "piper")
        self.assertEqual(base64.b64decode(result["audio_base64"]), audio)

    async def test_rejects_missing_config_before_process_start(self):
        self.config.unlink()
        with (
            patch(
                "agent.inference.piper_runtime_adapter.asyncio.create_subprocess_exec"
            ) as spawn,
            self.assertRaisesRegex(PiperRuntimeError, "piper_model_config_invalid"),
        ):
            await self.adapter.synthesize(
                executable=self.executable, model_path=self.model, text="hello"
            )
        spawn.assert_not_called()

    async def test_rejects_unsupported_host_and_invalid_text(self):
        with (
            patch(
                "agent.inference.piper_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.piper_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            self.assertRaisesRegex(PiperRuntimeError, "piper_host_unsupported"),
        ):
            await self.adapter.synthesize(
                executable=self.executable, model_path=self.model, text="hello"
            )
        with self.assertRaisesRegex(PiperRuntimeError, "piper_text_invalid"):
            await self.adapter.synthesize(
                executable=self.executable, model_path=self.model, text="  "
            )

    async def test_health_probe_is_bounded_and_does_not_claim_model_readiness(self):
        async def spawn(*args, **kwargs):
            self.assertEqual(args, (str(self.executable.resolve()), "--help"))
            return _Process()

        with (
            patch(
                "agent.inference.piper_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.piper_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.piper_runtime_adapter.asyncio.create_subprocess_exec",
                new=spawn,
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)

        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "RUNTIME_HEALTHY_MODEL_NOT_PROBED")


if __name__ == "__main__":
    unittest.main()
