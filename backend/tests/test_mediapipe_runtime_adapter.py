import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agent.inference.mediapipe_runtime_adapter import (
    MediaPipeManagedInferenceAdapter,
    MediaPipeRuntimeError,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    classify_runtime_inference_failure,
)


class MediaPipeManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / ".venv"
        self.bin_dir = self.venv / "bin"
        self.bin_dir.mkdir(parents=True)
        self.executable = self.bin_dir / "python"
        self.executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.executable.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "model.tflite").write_bytes(b"\x00\x00\x00\x00TFL3model")
        self.adapter = MediaPipeManagedInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_tflite_embeddings_on_macos_arm64_cpu(self):
        self.assertTrue(
            self.adapter.supports(model_format="tflite", task="embeddings")
        )
        self.assertFalse(
            self.adapter.supports(model_format="tflite", task="object_detection")
        )
        self.assertFalse(
            self.adapter.supports(model_format="onnx", task="embeddings")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )

    def test_requires_app_managed_virtual_environment(self):
        outside = self.root / "python3"
        outside.write_text("not a venv", encoding="utf-8")
        outside.chmod(0o755)
        with self.assertRaisesRegex(
            MediaPipeRuntimeError, "mediapipe_isolated_interpreter_required"
        ):
            self.adapter._interpreter(outside)

    def test_model_preflight_accepts_directory_and_selected_tflite_file(self):
        self.assertEqual(
            self.adapter._model_file(self.model),
            (self.model / "model.tflite").resolve(),
        )
        self.assertEqual(
            self.adapter._model_file(self.model / "model.tflite"),
            (self.model / "model.tflite").resolve(),
        )

    def test_model_preflight_rejects_missing_empty_oversized_and_symlinked_files(self):
        model_file = self.model / "model.tflite"
        model_file.unlink()
        with self.assertRaisesRegex(
            MediaPipeRuntimeError, "mediapipe_model_artifact_invalid"
        ):
            self.adapter._model_file(self.model)
        model_file.write_bytes(b"")
        with self.assertRaisesRegex(
            MediaPipeRuntimeError, "mediapipe_model_artifact_invalid"
        ):
            self.adapter._model_file(self.model)
        model_file.write_bytes(b"\x00\x00\x00\x00TFL3model")
        with (
            patch.object(MediaPipeManagedInferenceAdapter, "_MAX_MODEL_BYTES", 8),
            self.assertRaisesRegex(
                MediaPipeRuntimeError, "mediapipe_model_artifact_invalid"
            ),
        ):
            self.adapter._model_file(self.model)
        model_file.write_bytes(b"not-a-tflite")
        with self.assertRaisesRegex(
            MediaPipeRuntimeError, "mediapipe_model_artifact_invalid"
        ):
            self.adapter._model_file(self.model)
        model_file.write_bytes(b"\x00\x00\x00\x00TFL3model")
        outside = self.root / "outside.tflite"
        outside.write_bytes(b"\x00\x00\x00\x00TFL3model")
        model_file.unlink()
        model_file.symlink_to(outside)
        with self.assertRaisesRegex(
            MediaPipeRuntimeError, "mediapipe_model_artifact_invalid"
        ):
            self.adapter._model_file(self.model)

    async def test_generate_runs_offline_cpu_text_embedder_contract(self):
        captured = {}

        async def fake_run(argv, *, executable, timeout_seconds):
            captured.update(argv=argv, executable=executable, timeout=timeout_seconds)
            return json.dumps({"embedding": [0.25, -0.5, 1.0]}).encode()

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="semantic search query",
                options={"timeout_seconds": 45},
            )

        self.assertEqual(
            result,
            {"embedding": [0.25, -0.5, 1.0], "runtime_id": "mediapipe"},
        )
        self.assertEqual(captured["timeout"], 45.0)
        self.assertEqual(captured["argv"][1:3], ["-c", self.adapter._SCRIPT])
        self.assertEqual(
            captured["argv"][3:],
            [str((self.model / "model.tflite").resolve()), "semantic search query"],
        )
        self.assertIn("TextEmbedder.create_from_options", self.adapter._SCRIPT)
        self.assertIn("BaseOptions.Delegate.CPU", self.adapter._SCRIPT)
        self.assertIn("embedder.embed(prompt)", self.adapter._SCRIPT)
        self.assertIn("HF_HUB_OFFLINE", self.adapter._environment(self.executable))

    async def test_generate_accepts_managed_route_default_options(self):
        async def fake_run(argv, *, executable, timeout_seconds):
            return json.dumps({"embedding": [0.1, 0.2]}).encode()

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model / "model.tflite",
                prompt="managed route request",
                options={
                    "max_tokens": 512,
                    "threads": 4,
                    "gpu_layers": 0,
                    "context_size": 4096,
                },
            )
        self.assertEqual(result["embedding"], [0.1, 0.2])

    async def test_rejects_generation_only_options_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                MediaPipeRuntimeError,
                "mediapipe_generation_options_unsupported",
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": 128},
            )
        run.assert_not_awaited()

    async def test_rejects_gpu_request_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                MediaPipeRuntimeError, "mediapipe_generation_options_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"gpu_layers": 1},
            )
        run.assert_not_awaited()

    async def test_rejects_invalid_prompt_and_response(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(MediaPipeRuntimeError, "mediapipe_prompt_invalid"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt=" ",
                options={},
            )
        run.assert_not_awaited()

        async def invalid_response(argv, *, executable, timeout_seconds):
            return b'{"embedding":[NaN]}'

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=invalid_response),
            self.assertRaisesRegex(MediaPipeRuntimeError, "mediapipe_response_invalid"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    async def test_rejects_unsupported_host_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=False),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(MediaPipeRuntimeError, "mediapipe_host_unsupported"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )
        run.assert_not_awaited()

    async def test_health_probe_checks_text_embedder_and_cpu_delegate(self):
        output = json.dumps(
            {
                "system": "Darwin",
                "machine": "arm64",
                "mediapipe": "test",
                "text_embedder": True,
                "cpu_delegate": True,
            }
        ).encode()
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock(return_value=output)),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "MEDIAPIPE_ENVIRONMENT_READY")

    def test_failure_taxonomy_maps_timeout_and_invalid_response(self):
        self.assertEqual(
            classify_runtime_inference_failure(
                MediaPipeRuntimeError("mediapipe_timeout_exceeded")
            ),
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED,
        )
        self.assertEqual(
            classify_runtime_inference_failure(
                MediaPipeRuntimeError("mediapipe_response_too_large")
            ),
            RuntimeInferenceFailureCode.RESPONSE_INVALID,
        )


if __name__ == "__main__":
    unittest.main()
