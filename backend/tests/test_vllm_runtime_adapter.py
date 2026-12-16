import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    classify_runtime_inference_failure,
)
from agent.inference.vllm_runtime_adapter import (
    VllmManagedRuntimeInferenceAdapter,
    VllmRuntimeError,
)


class VllmManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        self.weights = self.model / "model.safetensors"
        self.weights.write_bytes(b"safe-weights")
        self.adapter = VllmManagedRuntimeInferenceAdapter()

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
                model_format="pytorch", task="text_generation"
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
        error = VllmRuntimeError("vllm_timeout")
        self.assertEqual(
            classify_runtime_inference_failure(error),
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED,
        )

    def test_preserves_explicit_empty_cuda_visibility_mask(self):
        with patch.dict("os.environ", {"CUDA_VISIBLE_DEVICES": ""}, clear=True):
            environment = self.adapter._environment(self.executable)
        self.assertIn("CUDA_VISIBLE_DEVICES", environment)
        self.assertEqual(environment["CUDA_VISIBLE_DEVICES"], "")

    def test_requires_managed_venv_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            VllmRuntimeError, "vllm_isolated_interpreter_required"
        ):
            self.adapter._interpreter(system_python)

    def test_requires_local_safetensors_and_tokenizer_artifacts(self):
        self.weights.unlink()
        with self.assertRaisesRegex(
            VllmRuntimeError, "vllm_safetensors_weights_required"
        ):
            self.adapter._model_directory(self.model)
        self.weights.write_bytes(b"safe-weights")
        (self.model / "tokenizer.json").unlink()
        with self.assertRaisesRegex(
            VllmRuntimeError, "vllm_model_artifacts_invalid"
        ):
            self.adapter._model_directory(self.model)

    def test_supports_valid_sharded_safetensors_index(self):
        self.weights.unlink()
        shard_one = self.model / "model-00001-of-00002.safetensors"
        shard_two = self.model / "model-00002-of-00002.safetensors"
        shard_one.write_bytes(b"shard-one")
        shard_two.write_bytes(b"shard-two")
        (self.model / "model.safetensors.index.json").write_text(
            json.dumps(
                {"weight_map": {"layer.a": shard_one.name, "layer.b": shard_two.name}}
            ),
            encoding="utf-8",
        )
        self.assertEqual(
            self.adapter._model_directory(self.model), self.model.resolve()
        )

    def test_rejects_pickle_weights_and_symlinked_artifacts(self):
        (self.model / "pytorch_model.bin").write_bytes(b"pickle")
        with self.assertRaisesRegex(
            VllmRuntimeError, "vllm_pickle_weights_rejected"
        ):
            self.adapter._model_directory(self.model)
        (self.model / "pytorch_model.bin").unlink()
        outside = self.root / "outside.safetensors"
        outside.write_bytes(b"outside")
        self.weights.unlink()
        self.weights.symlink_to(outside)
        with self.assertRaisesRegex(
            VllmRuntimeError, "vllm_model_symlink_rejected"
        ):
            self.adapter._model_directory(self.model)

    async def test_rejects_invalid_options_before_process_creation(self):
        with (
            patch(
                "agent.inference.vllm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                VllmRuntimeError, "vllm_max_tokens_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": True},
            )
        create.assert_not_awaited()

    async def test_timeout_terminates_owned_process_group(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock()),
            wait=AsyncMock(return_value=0),
            returncode=None,
            pid=123,
        )
        with (
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.wait_for",
                side_effect=TimeoutError,
            ),
            patch.object(
                self.adapter, "_terminate", new=AsyncMock()
            ) as terminate,
            self.assertRaisesRegex(VllmRuntimeError, "vllm_timeout"),
        ):
            await self.adapter._run(
                ["python", "-c", "pass"],
                executable=self.executable,
                timeout_seconds=1,
            )
        terminate.assert_awaited_once_with(process)

    async def test_cancellation_terminates_owned_process_group(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(
                read=AsyncMock(side_effect=asyncio.CancelledError)
            ),
            wait=AsyncMock(return_value=0),
            returncode=None,
            pid=123,
        )
        with (
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch.object(
                self.adapter, "_terminate", new=AsyncMock()
            ) as terminate,
            self.assertRaises(asyncio.CancelledError),
        ):
            await self.adapter._run(
                ["python", "-c", "pass"],
                executable=self.executable,
                timeout_seconds=1,
            )
        terminate.assert_awaited_once_with(process)

    async def test_uses_offline_vllm_api_and_parses_generation(self):
        output = json.dumps({"text": "hello from vLLM"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.vllm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ) as create,
        ):
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="say hello",
                options={"max_tokens": 32},
            )

        self.assertEqual(
            result, {"text": "hello from vLLM", "runtime_id": "vllm"}
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._SCRIPT))
        self.assertEqual(args[3], str(self.model.resolve()))
        self.assertEqual(args[4], "say hello")
        self.assertIn("from vllm import LLM,SamplingParams", self.adapter._SCRIPT)
        self.assertIn("trust_remote_code=False", self.adapter._SCRIPT)
        self.assertIn("load_format='safetensors'", self.adapter._SCRIPT)
        self.assertIn("generation_config='vllm'", self.adapter._SCRIPT)
        self.assertIn(
            "llm.generate([prompt],params,use_tqdm=False)",
            self.adapter._SCRIPT,
        )
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["TRANSFORMERS_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["VLLM_USE_MODELSCOPE"], "0")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")
        self.assertTrue(kwargs["start_new_session"])
        self.assertNotIn("shell", kwargs)

    async def test_health_probe_checks_cuda_without_claiming_model_readiness(self):
        output = json.dumps(
            {
                "system": "Linux",
                "machine": "x86_64",
                "vllm": "test",
                "torch": "test",
                "cuda_runtime": "12.8",
                "cuda_available": True,
                "device_count": 1,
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
                "agent.inference.vllm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "VLLM_CUDA_ENVIRONMENT_READY")

    async def test_rejects_unsupported_host_before_process_start(self):
        with (
            patch(
                "agent.inference.vllm_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.vllm_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                VllmRuntimeError, "vllm_host_unsupported"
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
