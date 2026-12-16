import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.tensorflow_runtime_adapter import (
    TensorFlowLiteManagedInferenceAdapter,
    TensorFlowLiteRuntimeError,
)


class TensorFlowLiteManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        (self.model / "model.tflite").write_bytes(b"\x00\x00\x00\x00TFL3")
        (self.model / "config.json").write_text(
            json.dumps({"max_position_embeddings": 32, "pad_token_id": 0, "hidden_size": 3}),
            encoding="utf-8",
        )
        (self.model / "tokenizer.json").write_text(
            json.dumps({"version": "1.0", "model": {}}), encoding="utf-8"
        )
        self.adapter = TensorFlowLiteManagedInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_tflite_embeddings_on_macos_arm64_cpu(self):
        self.assertTrue(
            self.adapter.supports(model_format="tflite", task="embeddings")
        )
        self.assertFalse(
            self.adapter.supports(model_format="tflite", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="saved_model", task="embeddings")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )

    def test_requires_app_managed_virtual_environment(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            TensorFlowLiteRuntimeError,
            "tensorflow_isolated_interpreter_required",
        ):
            self.adapter._interpreter(system_python)

    def test_model_preflight_accepts_local_tflite_bundle(self):
        model, config, tokenizer = self.adapter._model_artifacts(self.model)
        self.assertEqual(model, (self.model / "model.tflite").resolve())
        self.assertEqual(config, (self.model / "config.json").resolve())
        self.assertEqual(tokenizer, (self.model / "tokenizer.json").resolve())

    def test_model_preflight_rejects_bad_flatbuffer_and_missing_artifacts(self):
        model_file = self.model / "model.tflite"
        model_file.write_bytes(b"not a flatbuffer")
        with self.assertRaisesRegex(
            TensorFlowLiteRuntimeError, "tensorflow_model_artifact_invalid"
        ):
            self.adapter._model_artifacts(self.model)
        model_file.write_bytes(b"\x00\x00\x00\x00TFL3")
        (self.model / "tokenizer.json").unlink()
        with self.assertRaisesRegex(
            TensorFlowLiteRuntimeError, "tensorflow_model_artifacts_invalid"
        ):
            self.adapter._model_artifacts(self.model)

    def test_model_preflight_rejects_symlinks_and_invalid_config(self):
        tokenizer = self.model / "tokenizer.json"
        outside = self.root / "outside.json"
        outside.write_text("{}", encoding="utf-8")
        tokenizer.unlink()
        tokenizer.symlink_to(outside)
        with self.assertRaisesRegex(
            TensorFlowLiteRuntimeError, "tensorflow_model_symlink_rejected"
        ):
            self.adapter._model_artifacts(self.model)
        tokenizer.unlink()
        tokenizer.write_text("{}", encoding="utf-8")
        (self.model / "config.json").write_text(
            json.dumps({"max_position_embeddings": True}), encoding="utf-8"
        )
        with self.assertRaisesRegex(
            TensorFlowLiteRuntimeError, "tensorflow_model_artifacts_invalid"
        ):
            self.adapter._model_artifacts(self.model)

    async def test_runs_offline_tflite_cpu_embedding_contract(self):
        output = json.dumps({"embedding": [0.1, 0.2, 0.3]}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter."
                "asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ) as create,
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="semantic search query",
                options={"threads": 2},
            )
        self.assertEqual(
            result,
            {
                "embedding": [0.1, 0.2, 0.3],
                "runtime_id": "tensorflow",
            },
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._SCRIPT))
        self.assertEqual(args[3], str((self.model / "model.tflite").resolve()))
        self.assertEqual(args[4], str((self.model / "config.json").resolve()))
        self.assertEqual(args[5], str((self.model / "tokenizer.json").resolve()))
        self.assertEqual(args[6], "semantic search query")
        self.assertEqual(args[7], "2")
        self.assertIn("tf.lite.Interpreter", self.adapter._SCRIPT)
        self.assertIn("interpreter.allocate_tensors()", self.adapter._SCRIPT)
        self.assertIn("interpreter.invoke()", self.adapter._SCRIPT)
        self.assertIn("tflite_embedding_dimension_invalid", self.adapter._SCRIPT)
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["CUDA_VISIBLE_DEVICES"], "")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")
        self.assertTrue(kwargs["start_new_session"])
        self.assertNotIn("shell", kwargs)

    async def test_rejects_generation_only_options_before_process_creation(self):
        with (
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter."
                "asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                TensorFlowLiteRuntimeError,
                "tensorflow_generation_options_unsupported",
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": 128},
            )
        create.assert_not_awaited()

    async def test_rejects_invalid_prompt_and_response(self):
        with (
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter."
                "asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                TensorFlowLiteRuntimeError, "tensorflow_prompt_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="   ",
                options={},
            )
        create.assert_not_awaited()

    async def test_health_probe_checks_tensorflow_cpu_interpreter_import(self):
        output = json.dumps(
            {
                "system": "Darwin",
                "machine": "arm64",
                "tensorflow": "2.21.0",
                "interpreter": True,
                "cpu": True,
            }
        ).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter."
                "asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "TENSORFLOW_ENVIRONMENT_READY")

    async def test_rejects_unsupported_host_before_process_creation(self):
        with (
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.tensorflow_runtime_adapter."
                "asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                TensorFlowLiteRuntimeError, "tensorflow_host_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )
        create.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
