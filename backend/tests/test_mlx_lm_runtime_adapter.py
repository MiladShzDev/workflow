import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.mlx_lm_runtime_adapter import (
    MlxLmManagedRuntimeInferenceAdapter,
    MlxLmRuntimeError,
)


class MlxLmManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        (self.model / "config.json").write_text("{}", encoding="utf-8")
        self.adapter = MlxLmManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_mlx_text_generation_and_apple_silicon(self):
        self.assertTrue(self.adapter.supports(model_format="mlx", task="text_generation"))
        self.assertFalse(self.adapter.supports(model_format="mlx", task="embeddings"))
        self.assertEqual(self.adapter.supported_host_targets[0].os_name, "darwin")
        self.assertEqual(self.adapter.supported_host_targets[0].architecture, "arm64")
        self.assertEqual(self.adapter.supported_host_targets[0].backend, "metal")

    def test_requires_an_app_managed_virtual_environment_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(MlxLmRuntimeError, "mlx_lm_isolated_interpreter_required"):
            self.adapter._interpreter(system_python)

    def test_rejects_symlinked_model_root(self):
        link = self.root / "model-link"
        link.symlink_to(self.model, target_is_directory=True)
        with self.assertRaisesRegex(MlxLmRuntimeError, "mlx_lm_model_path_invalid"):
            self.adapter._model_directory(link)

    async def test_rejects_invalid_generation_options_before_process_creation(self):
        with (
            patch("agent.inference.mlx_lm_runtime_adapter.asyncio.create_subprocess_exec") as create,
            self.assertRaisesRegex(MlxLmRuntimeError, "mlx_lm_max_tokens_invalid"),
        ):
            await self.adapter.generate(
                    executable=self.executable, model_path=self.model,
                    prompt="hello", options={"max_tokens": True},
                )
        create.assert_not_awaited()

    async def test_uses_fixed_python_entrypoint_and_returns_json_text(self):
        output = json.dumps({"text": "hello from mlx"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with patch(
            "agent.inference.mlx_lm_runtime_adapter.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as create:
            result = await self.adapter.generate(
                executable=self.executable, model_path=self.model,
                prompt="say hello", options={"max_tokens": 32},
            )
        self.assertEqual(result, {"text": "hello from mlx", "runtime_id": "mlx-lm"})
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._SCRIPT))
        self.assertEqual(args[-4], "say hello")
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
                "agent.inference.mlx_lm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            self.assertRaisesRegex(MlxLmRuntimeError, "mlx_lm_response_invalid"),
        ):
            await self.adapter.generate(
                    executable=self.executable, model_path=self.model,
                    prompt="hello", options={},
                )


if __name__ == "__main__":
    unittest.main()
