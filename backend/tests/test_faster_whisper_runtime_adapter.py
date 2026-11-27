import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.faster_whisper_runtime_adapter import (
    FasterWhisperManagedRuntimeInferenceAdapter,
    FasterWhisperRuntimeError,
)


class FasterWhisperManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if os.name == "nt":
            self.skipTest("faster-whisper driver currently declares macOS arm64 CPU only")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / "venv"
        self.bin = self.venv / "bin"
        self.bin.mkdir(parents=True)
        self.interpreter = self.bin / "python3"
        self.interpreter.write_bytes(b"python-test-fixture")
        self.interpreter.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text("home = /managed/python\n", encoding="utf-8")
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "model.bin").write_bytes(b"model")
        (self.model / "config.json").write_text('{"model_type":"whisper"}', encoding="utf-8")
        (self.model / "vocabulary.json").write_text('{"hello":1}', encoding="utf-8")
        self.audio = self.root / "sample.wav"
        self.audio.write_bytes(b"audio")
        self.adapter = FasterWhisperManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_ct2_asr_on_macos_arm64_cpu(self):
        self.assertTrue(self.adapter.supports(
            model_format="ctranslate2",
            task="automatic_speech_recognition",
        ))
        self.assertFalse(self.adapter.supports(
            model_format="ctranslate2",
            task="text_generation",
        ))
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )

    async def test_transcribe_uses_local_cpu_model_and_parses_segments(self):
        payload = {
            "segments": [
                {"start": 0.0, "end": 1.25, "text": " Hello"},
                {"start": 1.25, "end": 2.0, "text": " world."},
            ],
            "language": "en",
            "language_probability": 0.98,
        }
        captured = {}

        async def fake_run(argv, *, executable, timeout_seconds):
            captured.update(argv=argv, executable=executable, timeout=timeout_seconds)
            return json.dumps(payload).encode("utf-8")

        with patch.object(self.adapter, "_run", new=fake_run):
            result = await self.adapter.transcribe(
                executable=self.interpreter,
                model_path=self.model,
                audio_path=self.audio,
                language="en",
                beam_size=3,
                cpu_threads=2,
                compute_type="int8",
                timeout_seconds=30,
            )

        self.assertEqual(result["text"], "Hello world.")
        self.assertEqual(result["task"], "automatic_speech_recognition")
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["runtime_id"], "faster-whisper")
        self.assertEqual(captured["argv"][1:3], ["-c", self.adapter._TRANSCRIBE_SCRIPT])
        self.assertIn("device='cpu'", self.adapter._TRANSCRIBE_SCRIPT)
        self.assertIn("local_files_only=True", self.adapter._TRANSCRIBE_SCRIPT)
        self.assertEqual(captured["argv"][3:7], [
            str(self.model.resolve()), str(self.audio.resolve()), "en", "int8"
        ])
        self.assertEqual(captured["argv"][7:], ["2", "3"])
        self.assertEqual(captured["timeout"], 30.0)

    async def test_health_probe_checks_imports_and_cpu_compute_types(self):
        async def fake_run(argv, *, executable, timeout_seconds):
            self.assertIn(self.adapter._HEALTH_SCRIPT, argv)
            self.assertEqual(timeout_seconds, 10)
            return json.dumps({
                "system": "Darwin",
                "machine": "arm64",
                "ctranslate2": "4.9.1",
                "faster_whisper": "1.2.0",
                "cpu_compute_types": ["float32", "int8"],
            }).encode("utf-8")

        with (
            patch("agent.inference.faster_whisper_runtime_adapter.platform.system", return_value="Darwin"),
            patch("agent.inference.faster_whisper_runtime_adapter.platform.machine", return_value="arm64"),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            health = await self.adapter.health_check(executable=self.interpreter)

        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "FASTER_WHISPER_CPU_ENVIRONMENT_READY")

    async def test_rejects_nested_only_model_artifacts_before_execution(self):
        nested = self.model / "nested"
        nested.mkdir()
        for name in ("model.bin", "config.json", "vocabulary.json"):
            (self.model / name).unlink()
            (nested / name).write_bytes(b"not-root")
        with (
            patch.object(self.adapter, "_run") as run,
            self.assertRaisesRegex(
                FasterWhisperRuntimeError,
                "faster_whisper_model_artifacts_invalid",
            ),
        ):
            await self.adapter.transcribe(
                executable=self.interpreter,
                model_path=self.model,
                audio_path=self.audio,
            )
        run.assert_not_called()

    async def test_rejects_symlinked_audio_and_unsupported_compute_type(self):
        link = self.root / "linked.wav"
        try:
            link.symlink_to(self.audio)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaisesRegex(
            FasterWhisperRuntimeError, "faster_whisper_audio_invalid"
        ):
            await self.adapter.transcribe(
                executable=self.interpreter,
                model_path=self.model,
                audio_path=link,
            )
        with self.assertRaisesRegex(
            FasterWhisperRuntimeError, "faster_whisper_compute_type_invalid"
        ):
            await self.adapter.transcribe(
                executable=self.interpreter,
                model_path=self.model,
                audio_path=self.audio,
                compute_type="float16",
            )

    async def test_real_model_backed_transcription_when_artifacts_are_preprovisioned(self):
        interpreter_value = os.environ.get("MYAGENT_FASTER_WHISPER_PYTHON")
        model_value = os.environ.get("MYAGENT_FASTER_WHISPER_MODEL")
        audio_value = os.environ.get("MYAGENT_FASTER_WHISPER_AUDIO")
        if not all((interpreter_value, model_value, audio_value)):
            self.skipTest(
                "set MYAGENT_FASTER_WHISPER_PYTHON, "
                "MYAGENT_FASTER_WHISPER_MODEL and MYAGENT_FASTER_WHISPER_AUDIO "
                "to use already-provisioned artifacts; this test never downloads"
            )
        interpreter = Path(interpreter_value)
        model = Path(model_value)
        audio = Path(audio_value)
        if not interpreter.is_file() or not model.is_dir() or not audio.is_file():
            self.skipTest("pre-provisioned faster-whisper artifacts are unavailable")

        result = await self.adapter.transcribe(
            executable=interpreter,
            model_path=model,
            audio_path=audio,
            timeout_seconds=1800,
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["task"], "automatic_speech_recognition")
        self.assertTrue(result["text"].strip())
        self.assertTrue(result["segments"])

    async def test_rejects_non_venv_python(self):
        outside = self.root / "python3"
        outside.write_bytes(b"python")
        outside.chmod(0o755)
        # A decoy config at the old parent.parent lookup must not make this
        # non-venv interpreter appear to belong to an isolated environment.
        (self.root.parent / "pyvenv.cfg").write_text(
            "home = /managed/python\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            FasterWhisperRuntimeError,
            "faster_whisper_isolated_interpreter_required",
        ):
            await self.adapter.health_check(executable=outside)


if __name__ == "__main__":
    unittest.main()
