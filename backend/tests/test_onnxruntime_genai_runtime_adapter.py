import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.onnxruntime_genai_runtime_adapter import (
    OnnxRuntimeGenAiManagedInferenceAdapter,
    OnnxRuntimeGenAiError,
)


class OnnxRuntimeGenAiManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        for name in ("genai_config.json", "model.onnx", "tokenizer.json"):
            (self.model / name).write_text("{}", encoding="utf-8")
        self.adapter = OnnxRuntimeGenAiManagedInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_onnx_genai_text_generation_on_apple_silicon_cpu(self):
        self.assertTrue(
            self.adapter.supports(
                model_format="onnx-genai", task="text_generation"
            )
        )
        self.assertFalse(
            self.adapter.supports(model_format="onnx", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(
                model_format="onnx-genai", task="image_classification"
            )
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(target.os_name, "darwin")
        self.assertEqual(target.architecture, "arm64")
        self.assertEqual(target.abi, "macos-arm64")
        self.assertEqual(target.backend, "cpu")

    def test_requires_an_app_managed_virtual_environment_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_isolated_interpreter_required",
        ):
            self.adapter._interpreter(system_python)

    def test_rejects_model_directory_without_genai_artifacts(self):
        incomplete = self.root / "incomplete"
        incomplete.mkdir()
        (incomplete / "model.onnx").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_artifacts_invalid",
        ):
            self.adapter._model_directory(incomplete)

    def test_rejects_required_artifacts_nested_below_model_root(self):
        nested = self.root / "nested-model"
        nested.mkdir()
        subdirectory = nested / "artifacts"
        subdirectory.mkdir()
        for name in ("genai_config.json", "model.onnx", "tokenizer.json"):
            (subdirectory / name).write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_artifacts_invalid",
        ):
            self.adapter._model_directory(nested)

    def test_rejects_malformed_root_model_metadata(self):
        (self.model / "genai_config.json").write_text(
            "not-json", encoding="utf-8"
        )
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

        (self.model / "genai_config.json").write_text("{}", encoding="utf-8")
        (self.model / "tokenizer.json").write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_oversized_model_metadata_before_json_parsing(self):
        config = self.model / "genai_config.json"
        with config.open("wb") as stream:
            stream.truncate(self.adapter._MAX_CONFIG_BYTES + 1)
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_symlinked_model_artifact(self):
        link = self.model / "linked.onnx"
        link.symlink_to(self.model / "model.onnx")
        with self.assertRaisesRegex(
            OnnxRuntimeGenAiError,
            "onnxruntime_genai_model_symlink_rejected",
        ):
            self.adapter._model_directory(self.model)

    async def test_rejects_invalid_generation_options_before_process_creation(self):
        with (
            patch(
                "agent.inference.onnxruntime_genai_runtime_adapter."
                "asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                OnnxRuntimeGenAiError,
                "onnxruntime_genai_max_tokens_invalid",
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": True},
            )
        create.assert_not_awaited()

    async def test_uses_fixed_python_entrypoint_and_returns_text(self):
        output = json.dumps({"text": "hello from ONNX Runtime GenAI"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with patch(
            "agent.inference.onnxruntime_genai_runtime_adapter."
            "asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as create:
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="say hello",
                options={
                    "max_tokens": 32,
                    "temperature": 0.2,
                    "top_p": 0.9,
                },
            )
        self.assertEqual(
            result,
            {
                "status": "completed",
                "text": "hello from ONNX Runtime GenAI",
                "response": "hello from ONNX Runtime GenAI",
                "runtime_id": "onnxruntime-genai",
                "device": "CPU",
            },
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(
            args[1:3], ("-c", self.adapter._SCRIPT)
        )
        self.assertEqual(args[3], str(self.model.resolve()))
        self.assertEqual(args[4:], ("say hello", "32", "0.2", "0.9"))
        self.assertNotIn("shell", kwargs)
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")

    async def test_rejects_invalid_json_response(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[b"not-json", b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.onnxruntime_genai_runtime_adapter."
                "asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            self.assertRaisesRegex(
                OnnxRuntimeGenAiError,
                "onnxruntime_genai_response_invalid",
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )


if __name__ == "__main__":
    unittest.main()
