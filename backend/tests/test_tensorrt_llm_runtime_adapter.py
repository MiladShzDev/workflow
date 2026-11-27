import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    classify_runtime_inference_failure,
)
from agent.inference.tensorrt_llm_runtime_adapter import (
    TensorRtLlmManagedRuntimeInferenceAdapter,
    TensorRtLlmRuntimeError,
)


class TensorRtLlmManagedRuntimeInferenceAdapterTests(
    unittest.IsolatedAsyncioTestCase
):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / ".venv"
        self.bin_dir = self.venv / "bin"
        self.bin_dir.mkdir(parents=True)
        self.executable = self.bin_dir / "python"
        self.executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.executable.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text(
            "home = /usr/bin\n", encoding="utf-8"
        )
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "config.json").write_text(
            json.dumps({"model_type": "test-causal-lm"}), encoding="utf-8"
        )
        (self.model / "tokenizer.json").write_text(
            json.dumps({"version": "1.0", "model": {}}), encoding="utf-8"
        )
        (self.model / "model.safetensors").write_bytes(b"safe-weights")
        self.adapter = TensorRtLlmManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_safetensors_text_generation_on_linux_cuda(self):
        self.assertTrue(
            self.adapter.supports(
                model_format="safetensors", task="text_generation"
            )
        )
        self.assertFalse(
            self.adapter.supports(
                model_format="tensorrt", task="text_generation"
            )
        )
        self.assertFalse(
            self.adapter.supports(
                model_format="safetensors", task="embeddings"
            )
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cuda"),
        )

    def test_timeout_error_maps_to_shared_deadline_failure(self):
        self.assertEqual(
            classify_runtime_inference_failure(
                TensorRtLlmRuntimeError("tensorrt_llm_timeout")
            ),
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED,
        )

    def test_environment_is_offline_and_disables_telemetry(self):
        with patch.dict(
            "os.environ", {"CUDA_VISIBLE_DEVICES": ""}, clear=True
        ):
            environment = self.adapter._environment(self.executable)
        self.assertEqual(environment["HF_HUB_OFFLINE"], "1")
        self.assertEqual(environment["TRANSFORMERS_OFFLINE"], "1")
        self.assertEqual(environment["TRTLLM_NO_USAGE_STATS"], "1")
        self.assertEqual(environment["DO_NOT_TRACK"], "1")
        self.assertEqual(environment["TELEMETRY_DISABLED"], "true")
        self.assertIn("CUDA_VISIBLE_DEVICES", environment)
        self.assertEqual(environment["CUDA_VISIBLE_DEVICES"], "")

    def test_requires_managed_venv_interpreter(self):
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "isolated_interpreter_required"
        ):
            self.adapter._interpreter(Path("/usr/bin/python3"))

    def test_accepts_local_safetensors_model(self):
        self.assertEqual(
            self.adapter._model_directory(self.model), self.model.resolve()
        )

    def test_rejects_pickle_weights(self):
        (self.model / "pytorch_model.bin").write_bytes(b"pickle")
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "pickle_weights_rejected"
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_missing_safetensors_weights(self):
        (self.model / "model.safetensors").unlink()
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "safetensors_weights_required"
        ):
            self.adapter._model_directory(self.model)

    def test_accepts_valid_sharded_safetensors_index(self):
        (self.model / "model.safetensors").unlink()
        (self.model / "model-00001-of-00002.safetensors").write_bytes(b"a")
        (self.model / "model-00002-of-00002.safetensors").write_bytes(b"b")
        (self.model / "model.safetensors.index.json").write_text(
            json.dumps(
                {
                    "weight_map": {
                        "layer.0": "model-00001-of-00002.safetensors",
                        "layer.1": "model-00002-of-00002.safetensors",
                    }
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(
            self.adapter._model_directory(self.model), self.model.resolve()
        )

    def test_rejects_shard_path_traversal(self):
        (self.model / "model.safetensors").unlink()
        (self.model / "model.safetensors.index.json").write_text(
            json.dumps({"weight_map": {"layer.0": "../escape.safetensors"}}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "model_index_invalid"
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_symlinked_model_artifacts(self):
        (self.model / "model.safetensors").unlink()
        outside = self.root / "outside.safetensors"
        outside.write_bytes(b"weights")
        (self.model / "model.safetensors").symlink_to(outside)
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "model_symlink_rejected"
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_non_object_model_metadata(self):
        (self.model / "config.json").write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(
            TensorRtLlmRuntimeError, "model_artifacts_invalid"
        ):
            self.adapter._model_directory(self.model)

    def test_options_are_bounded_and_reject_unknown_fields(self):
        self.assertEqual(
            self.adapter._options(
                {"max_tokens": 64, "temperature": 0.2, "top_p": 0.8}
            ),
            (64, 0.2, 0.8, 300.0),
        )
        for options in (
            {"max_tokens": True},
            {"max_tokens": 8193},
            {"temperature": float("nan")},
            {"top_p": 0},
            {"timeout_seconds": 1801},
            {"gpu_memory_utilization": 0.5},
        ):
            with self.subTest(options=options), self.assertRaises(
                TensorRtLlmRuntimeError
            ):
                self.adapter._options(options)

    async def test_generate_uses_current_llm_api_and_local_model(self):
        raw = json.dumps({"text": "generated"}).encode()
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(
                self.adapter, "_run", new=AsyncMock(return_value=raw)
            ) as run,
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": 12},
            )
        self.assertEqual(
            result, {"text": "generated", "runtime_id": "tensorrt-llm"}
        )
        argv = run.await_args.args[0]
        script = argv[2]
        self.assertIn("from tensorrt_llm import LLM,SamplingParams", script)
        self.assertIn("trust_remote_code=False", script)
        self.assertIn("with LLM(", script)
        self.assertIn("SamplingParams(max_tokens=max_tokens", script)
        self.assertEqual(argv[3], str(self.model.resolve()))
        self.assertEqual(argv[4], "hello")

    async def test_generate_rejects_unsupported_host(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=False),
            self.assertRaisesRegex(
                TensorRtLlmRuntimeError, "host_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    async def test_generate_rejects_empty_prompt(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            self.assertRaisesRegex(
                TensorRtLlmRuntimeError, "prompt_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt=" ",
                options={},
            )

    async def test_generate_rejects_invalid_response(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(
                self.adapter,
                "_run",
                new=AsyncMock(return_value=b'{"wrong":true}'),
            ),
            self.assertRaisesRegex(
                TensorRtLlmRuntimeError, "response_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    async def test_health_check_requires_executable(self):
        health = await self.adapter.health_check(executable=None)
        self.assertFalse(health.runtime_ready)
        self.assertEqual(
            health.reason, "TENSORRT_LLM_EXECUTABLE_REQUIRED"
        )

    async def test_health_check_reports_cuda_environment_not_model_readiness(self):
        payload = {
            "system": "Linux",
            "machine": "x86_64",
            "tensorrt_llm": "1.2.0",
            "torch": "2.10.0",
            "cuda_runtime": "13.0",
            "cuda_available": True,
            "device_count": 1,
        }
        with patch.object(
            self.adapter,
            "_run",
            new=AsyncMock(return_value=json.dumps(payload).encode()),
        ):
            health = await self.adapter.health_check(
                executable=self.executable
            )
        self.assertTrue(health.runtime_ready)
        self.assertTrue(health.healthy)
        self.assertEqual(
            health.reason, "TENSORRT_LLM_CUDA_ENVIRONMENT_READY"
        )

    async def test_health_check_fails_closed_without_cuda(self):
        payload = {
            "system": "Linux",
            "machine": "x86_64",
            "tensorrt_llm": "1.2.0",
            "torch": "2.10.0",
            "cuda_runtime": None,
            "cuda_available": False,
            "device_count": 0,
        }
        with patch.object(
            self.adapter,
            "_run",
            new=AsyncMock(return_value=json.dumps(payload).encode()),
        ):
            health = await self.adapter.health_check(
                executable=self.executable
            )
        self.assertFalse(health.runtime_ready)
        self.assertFalse(health.healthy)

    async def test_terminate_reaps_process_after_sigterm(self):
        process = AsyncMock()
        process.returncode = None
        process.pid = 123
        process.wait = AsyncMock(return_value=0)
        with patch(
            "agent.inference.tensorrt_llm_runtime_adapter.os.killpg"
        ) as killpg:
            await self.adapter._terminate(process)
        killpg.assert_called_once()
        process.wait.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
