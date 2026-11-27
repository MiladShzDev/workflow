import asyncio
import contextlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.deepspeed_runtime_adapter import (
    DeepSpeedManagedRuntimeInferenceAdapter,
    DeepSpeedRuntimeError,
)
from agent.inference.transformers_runtime_adapter import TransformersRuntimeError


class DeepSpeedManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / ".venv"
        self.bin_dir = self.venv / "bin"
        self.bin_dir.mkdir(parents=True)
        self.executable = self.bin_dir / "python"
        self.executable.write_text("#!/bin/sh\\nexit 0\\n", encoding="utf-8")
        self.executable.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text("home = /usr/bin\\n", encoding="utf-8")
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "config.json").write_text(
            json.dumps({"model_type": "gpt2", "architectures": ["GPT2LMHeadModel"]}),
            encoding="utf-8",
        )
        (self.model / "tokenizer.json").write_text(
            json.dumps({"version": "1.0", "model": {}}), encoding="utf-8"
        )
        self.weights = self.model / "model.safetensors"
        self.weights.write_bytes(b"safe-weights")
        self.adapter = DeepSpeedManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    @contextlib.contextmanager
    def _linux_cuda_host(self):
        with (
            patch(
                "agent.inference.deepspeed_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.deepspeed_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
        ):
            yield

    def test_declares_only_safetensors_text_generation_on_linux_x86_64_cuda(self):
        self.assertTrue(self.adapter.supports(model_format="safetensors", task="text_generation"))
        self.assertFalse(self.adapter.supports(model_format="pytorch", task="text_generation"))
        self.assertFalse(self.adapter.supports(model_format="safetensors", task="training"))
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cuda"),
        )

    def test_requires_app_managed_venv_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            TransformersRuntimeError, "transformers_isolated_interpreter_required"
        ):
            self.adapter._interpreter(system_python)

    def test_accepts_only_explicitly_supported_kernel_injection_architectures(self):
        self.assertEqual(self.adapter._model_directory(self.model), self.model.resolve())
        config = self.model / "config.json"
        config.write_text(
            json.dumps({"model_type": "llama", "architectures": ["LlamaForCausalLM"]}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(
            DeepSpeedRuntimeError, "deepspeed_model_architecture_unsupported"
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_missing_safetensors_weights(self):
        self.weights.unlink()
        with self.assertRaisesRegex(
            DeepSpeedRuntimeError, "transformers_safetensors_weights_required"
        ):
            self.adapter._model_directory(self.model)

    def test_rejects_pickle_weights_and_symlinked_artifacts(self):
        (self.model / "pytorch_model.bin").write_bytes(b"pickle")
        with self.assertRaisesRegex(
            DeepSpeedRuntimeError, "transformers_pickle_weights_rejected"
        ):
            self.adapter._model_directory(self.model)
        (self.model / "pytorch_model.bin").unlink()
        outside = self.root / "outside.safetensors"
        outside.write_bytes(b"outside")
        self.weights.unlink()
        self.weights.symlink_to(outside)
        with self.assertRaisesRegex(
            DeepSpeedRuntimeError, "transformers_model_symlink_rejected"
        ):
            self.adapter._model_directory(self.model)

    def test_options_are_bounded_and_reject_unknown_fields(self):
        for options, expected in (
            ({"max_tokens": True}, "deepspeed_max_tokens_invalid"),
            ({"max_tokens": 2049}, "deepspeed_max_tokens_invalid"),
            ({"temperature": float("nan")}, "deepspeed_temperature_invalid"),
            ({"top_p": 0}, "deepspeed_top_p_invalid"),
            ({"timeout_seconds": 1801}, "deepspeed_timeout_seconds_invalid"),
            ({"unexpected": 1}, "deepspeed_options_invalid"),
        ):
            with self.subTest(options=options), self.assertRaisesRegex(
                DeepSpeedRuntimeError, expected
            ):
                self.adapter._options(options)

    async def test_rejects_invalid_options_before_process_creation(self):
        with (
            self._linux_cuda_host(),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(DeepSpeedRuntimeError, "deepspeed_max_tokens_invalid"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": True},
            )
        create.assert_not_awaited()

    async def test_rejects_unsupported_host_before_process_creation(self):
        with (
            patch("agent.inference.deepspeed_runtime_adapter.platform.system", return_value="Darwin"),
            patch("agent.inference.deepspeed_runtime_adapter.platform.machine", return_value="arm64"),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(DeepSpeedRuntimeError, "deepspeed_host_unsupported"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )
        create.assert_not_awaited()

    async def test_uses_deepspeed_inference_api_and_returns_text(self):
        output = json.dumps({"text": "hello from DeepSpeed"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            self._linux_cuda_host(),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec",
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
            result, {"text": "hello from DeepSpeed", "runtime_id": "deepspeed"}
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._SCRIPT))
        self.assertEqual(args[3:5], (str(self.model.resolve()), "say hello"))
        self.assertIn("deepspeed.init_inference", self.adapter._SCRIPT)
        self.assertIn("tensor_parallel={'tp_size':1}", self.adapter._SCRIPT)
        self.assertIn("replace_with_kernel_inject=True", self.adapter._SCRIPT)
        self.assertIn("trust_remote_code=False", self.adapter._SCRIPT)
        self.assertIn("use_safetensors=True", self.adapter._SCRIPT)
        self.assertIn("local_files_only=True", self.adapter._SCRIPT)
        self.assertIn("torch.cuda.is_available()", self.adapter._SCRIPT)
        self.assertIn("deepspeed_context_window_exceeded", self.adapter._SCRIPT)
        self.assertEqual(self.adapter._MAX_PROMPT_TOKENS, 8192)
        self.assertIn("import accelerate", self.adapter._HEALTH_SCRIPT)
        self.assertTrue(kwargs["start_new_session"])
        self.assertNotIn("shell", kwargs)
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["TRANSFORMERS_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")

    def test_preserves_explicitly_empty_cuda_visible_devices(self):
        with patch.dict(os.environ, {"CUDA_VISIBLE_DEVICES": ""}, clear=False):
            env = self.adapter._environment(self.executable)
        self.assertIn("CUDA_VISIBLE_DEVICES", env)
        self.assertEqual(env["CUDA_VISIBLE_DEVICES"], "")

    async def test_cancellation_reaps_owned_process_group(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=asyncio.CancelledError())),
            wait=AsyncMock(return_value=0),
            returncode=None,
            pid=123,
        )
        with (
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            patch.object(self.adapter, "_terminate", new=AsyncMock()) as terminate,
            self.assertRaises(asyncio.CancelledError),
        ):
            await self.adapter._run(
                ["python", "-c", "pass"],
                executable=self.executable,
                timeout_seconds=10,
            )
        terminate.assert_awaited_once_with(process)

    async def test_rejects_invalid_json_response(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[b"not-json", b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            self._linux_cuda_host(),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            self.assertRaisesRegex(DeepSpeedRuntimeError, "deepspeed_response_invalid"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    async def test_maps_subprocess_deadline_failure(self):
        with (
            self._linux_cuda_host(),
            patch.object(
                self.adapter, "_run",
                new=AsyncMock(side_effect=TransformersRuntimeError("transformers_deadline_exceeded")),
            ),
            self.assertRaisesRegex(DeepSpeedRuntimeError, "transformers_deadline_exceeded"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )

    async def test_health_probe_reports_cuda_environment_not_model_readiness(self):
        output = json.dumps(
            {
                "system": "Linux",
                "machine": "x86_64",
                "deepspeed": "test",
                "transformers": "test",
                "accelerate": "test",
                "torch": "test",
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
            self._linux_cuda_host(),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "DEEPSPEED_CUDA_ENVIRONMENT_READY")

    async def test_health_probe_fails_closed_without_cuda(self):
        output = json.dumps(
            {
                "system": "Linux",
                "machine": "x86_64",
                "deepspeed": "test",
                "transformers": "test",
                "accelerate": "test",
                "torch": "test",
                "cuda_available": False,
                "device_count": 0,
            }
        ).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            self._linux_cuda_host(),
            patch(
                "agent.inference.transformers_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertFalse(health.healthy)
        self.assertFalse(health.ready)
        self.assertEqual(health.reason_code, "DEEPSPEED_CUDA_ENVIRONMENT_UNAVAILABLE")

    async def test_health_probe_requires_executable(self):
        health = await self.adapter.health_check(executable=None)
        self.assertFalse(health.healthy)
        self.assertFalse(health.ready)
        self.assertEqual(health.reason_code, "RUNTIME_EXECUTABLE_UNAVAILABLE")

    async def test_health_probe_rejects_unsupported_host(self):
        with (
            patch("agent.inference.deepspeed_runtime_adapter.platform.system", return_value="Darwin"),
            patch("agent.inference.deepspeed_runtime_adapter.platform.machine", return_value="arm64"),
        ):
            health = await self.adapter.health_check(executable=self.executable)
        self.assertFalse(health.healthy)
        self.assertEqual(health.reason_code, "HOST_TARGET_UNSUPPORTED")


if __name__ == "__main__":
    unittest.main()
