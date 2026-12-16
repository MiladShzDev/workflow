import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agent.inference.onnxruntime_runtime_adapter import (
    OnnxRuntimeError,
    OnnxRuntimeManagedInferenceAdapter,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    classify_runtime_inference_failure,
)


class OnnxRuntimeManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if os.name == "nt":
            self.skipTest(
                "ONNX Runtime adapter currently declares Linux x86_64 CPU only"
            )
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
        (self.model / "model.onnx").write_bytes(b"onnx-graph")
        (self.model / "tokenizer.json").write_text(
            json.dumps({"version": "1.0", "model": {}}), encoding="utf-8"
        )
        (self.model / "config.json").write_text(
            json.dumps({"model_type": "bert", "max_position_embeddings": 512}),
            encoding="utf-8",
        )
        self.adapter = OnnxRuntimeManagedInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_onnx_embeddings_on_linux_x86_64_cpu(self):
        self.assertTrue(self.adapter.supports(model_format="onnx", task="embeddings"))
        self.assertTrue(
            self.adapter.supports(model_format="onnx", task="feature_extraction")
        )
        self.assertFalse(
            self.adapter.supports(model_format="onnx", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="safetensors", task="embeddings")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cpu"),
        )

    def test_requires_app_managed_virtual_environment(self):
        outside = self.root / "python3"
        outside.write_text("not a venv", encoding="utf-8")
        outside.chmod(0o755)
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_isolated_interpreter_required"
        ):
            self.adapter._interpreter(outside)

    def test_model_preflight_accepts_root_level_onnx_tokenizer_and_config(self):
        model, graph, tokenizer, max_positions = self.adapter._model_directory(
            self.model
        )
        self.assertEqual(model, self.model.resolve())
        self.assertEqual(graph, (self.model / "model.onnx").resolve())
        self.assertEqual(tokenizer, (self.model / "tokenizer.json").resolve())
        self.assertEqual(max_positions, 512)

    def test_model_preflight_accepts_selected_root_graph_file(self):
        model, graph, tokenizer, max_positions = self.adapter._model_directory(
            self.model / "model.onnx"
        )
        self.assertEqual(model, self.model.resolve())
        self.assertEqual(graph.name, "model.onnx")
        self.assertEqual(tokenizer.name, "tokenizer.json")
        self.assertEqual(max_positions, 512)

    def test_model_preflight_rejects_missing_or_empty_graph(self):
        graph = self.model / "model.onnx"
        graph.unlink()
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_model_artifacts_invalid"
        ):
            self.adapter._model_directory(self.model)
        graph.write_bytes(b"")
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_model_artifacts_invalid"
        ):
            self.adapter._model_directory(self.model)

    def test_model_preflight_rejects_invalid_tokenizer_and_config(self):
        tokenizer = self.model / "tokenizer.json"
        tokenizer.write_text("{not-json", encoding="utf-8")
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_model_artifacts_invalid"
        ):
            self.adapter._model_directory(self.model)
        tokenizer.write_text('{"version":"1.0"}', encoding="utf-8")
        (self.model / "config.json").write_text(
            json.dumps({"model_type": "bert", "max_position_embeddings": True}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_model_config_invalid"
        ):
            self.adapter._model_directory(self.model)

    def test_model_preflight_rejects_symlinked_artifacts(self):
        outside = self.root / "outside.onnx"
        outside.write_bytes(b"graph")
        graph = self.model / "model.onnx"
        graph.unlink()
        graph.symlink_to(outside)
        with self.assertRaisesRegex(
            OnnxRuntimeError, "onnxruntime_model_symlink_rejected"
        ):
            self.adapter._model_directory(self.model)

    async def test_generate_runs_offline_cpu_embedding_contract(self):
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
                options={"max_length": 128, "timeout_seconds": 45},
            )

        self.assertEqual(
            result,
            {
                "embedding": [0.25, -0.5, 1.0],
                "runtime_id": "onnxruntime",
            },
        )
        self.assertEqual(captured["timeout"], 45.0)
        self.assertEqual(captured["argv"][1:3], ["-c", self.adapter._SCRIPT])
        self.assertEqual(
            captured["argv"][3:],
            [
                str((self.model / "model.onnx").resolve()),
                str((self.model / "tokenizer.json").resolve()),
                "semantic search query",
                "128",
                "4",
            ],
        )
        self.assertIn("CPUExecutionProvider", self.adapter._SCRIPT)
        self.assertIn("Tokenizer.from_file", self.adapter._SCRIPT)
        self.assertIn("last_hidden_state", self.adapter._SCRIPT)
        self.assertIn(
            "TRANSFORMERS_OFFLINE", self.adapter._environment(self.executable)
        )

    async def test_generate_accepts_managed_route_option_shape(self):
        captured = {}

        async def fake_run(argv, *, executable, timeout_seconds):
            captured["argv"] = argv
            return json.dumps({"embedding": [0.1, 0.2]}).encode()

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model / "model.onnx",
                prompt="managed route request",
                options={
                    "max_tokens": 512,
                    "threads": 4,
                    "gpu_layers": 0,
                    "context_size": 4096,
                },
            )

        self.assertEqual(result["embedding"], [0.1, 0.2])
        self.assertEqual(captured["argv"][-2:], ["256", "4"])

    async def test_rejects_gpu_request_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                OnnxRuntimeError, "onnxruntime_gpu_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"gpu_layers": 1},
            )
        run.assert_not_awaited()

    async def test_rejects_invalid_options_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                OnnxRuntimeError, "onnxruntime_max_length_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_length": True},
            )
        run.assert_not_awaited()

    async def test_rejects_invalid_prompt_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                OnnxRuntimeError, "onnxruntime_prompt_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt=" ",
                options={},
            )
        run.assert_not_awaited()

    async def test_rejects_unsupported_host_before_process_creation(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=False),
            patch.object(self.adapter, "_run", new=AsyncMock()) as run,
            self.assertRaisesRegex(
                OnnxRuntimeError, "onnxruntime_host_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )
        run.assert_not_awaited()

    async def test_rejects_non_finite_embedding_response(self):
        async def fake_run(argv, *, executable, timeout_seconds):
            return b'{"embedding":[NaN]}'

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
            self.assertRaisesRegex(
                OnnxRuntimeError, "onnxruntime_response_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    def test_failure_taxonomy_maps_timeout_and_invalid_response(self):
        self.assertEqual(
            classify_runtime_inference_failure(
                OnnxRuntimeError("onnxruntime_timeout_exceeded")
            ),
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED,
        )
        self.assertEqual(
            classify_runtime_inference_failure(
                OnnxRuntimeError("onnxruntime_response_too_large")
            ),
            RuntimeInferenceFailureCode.RESPONSE_INVALID,
        )
        self.assertEqual(
            classify_runtime_inference_failure(
                OnnxRuntimeError("onnxruntime_model_format_unsupported")
            ),
            RuntimeInferenceFailureCode.MODEL_FORMAT_UNSUPPORTED,
        )

    async def test_health_probe_checks_imports_and_cpu_provider(self):
        output = json.dumps(
            {
                "system": "Linux",
                "machine": "x86_64",
                "onnxruntime": "test",
                "tokenizers": "test",
                "numpy": "test",
                "cpu_provider": True,
            }
        ).encode()
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=AsyncMock(return_value=output)),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "ONNXRUNTIME_ENVIRONMENT_READY")


if __name__ == "__main__":
    unittest.main()
