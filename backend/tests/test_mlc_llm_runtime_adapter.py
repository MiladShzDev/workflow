import asyncio.subprocess as asyncio_subprocess
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.mlc_llm_runtime_adapter import (
    MlcLlmManagedRuntimeInferenceAdapter,
    MlcLlmRuntimeError,
)


class MlcLlmManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        (self.model / "mlc-chat-config.json").write_text(
            json.dumps({"model_type": "test"}), encoding="utf-8"
        )
        self.model_lib = self.model / "libmodel.so"
        self.model_lib.write_bytes(b"compiled-model-library")
        self.adapter = MlcLlmManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_mlc_text_generation_on_linux_x86_64_cpu(self):
        self.assertTrue(
            self.adapter.supports(model_format="mlc", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="mlc", task="image_generation")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cpu"),
        )

    def test_requires_managed_venv_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            MlcLlmRuntimeError, "mlc_llm_isolated_interpreter_required"
        ):
            self.adapter._interpreter(system_python)

    def test_requires_one_root_level_precompiled_shared_library(self):
        self.model_lib.unlink()
        nested = self.model / "lib" / "nested.so"
        nested.parent.mkdir()
        nested.write_bytes(b"nested")
        with self.assertRaisesRegex(
            MlcLlmRuntimeError, "mlc_llm_model_library_invalid"
        ):
            self.adapter._model_artifacts(self.model)

    def test_rejects_symlinked_model_artifacts(self):
        self.model_lib.unlink()
        target = self.root / "outside.so"
        target.write_bytes(b"outside")
        self.model_lib.symlink_to(target)
        with self.assertRaisesRegex(
            MlcLlmRuntimeError, "mlc_llm_model_symlink_rejected"
        ):
            self.adapter._model_artifacts(self.model)

    async def test_rejects_invalid_options_before_process_creation(self):
        with (
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(
                MlcLlmRuntimeError, "mlc_llm_max_tokens_invalid"
            ),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": True},
            )
        create.assert_not_awaited()

    async def test_uses_precompiled_model_library_and_parses_chat_response(self):
        output = json.dumps({"text": "hello from MLC"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.asyncio.create_subprocess_exec",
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
            result, {"text": "hello from MLC", "runtime_id": "mlc-llm"}
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._SCRIPT))
        self.assertEqual(args[3], str(self.model.resolve()))
        self.assertEqual(args[4], str(self.model_lib.resolve()))
        self.assertEqual(args[5], "say hello")
        self.assertIn("model_lib=model_lib", self.adapter._SCRIPT)
        self.assertIn("device='cpu'", self.adapter._SCRIPT)
        self.assertIn("engine.terminate()", self.adapter._SCRIPT)
        self.assertNotIn("shell", kwargs)
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")
        self.assertEqual(kwargs["start_new_session"], True)

    async def test_health_probe_checks_import_without_claiming_model_readiness(self):
        output = json.dumps(
            {
                "system": "Linux",
                "machine": "x86_64",
                "version": "test",
                "engine": True,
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
                "agent.inference.mlc_llm_runtime_adapter.platform.system",
                return_value="Linux",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.machine",
                return_value="x86_64",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
        ):
            health = await self.adapter.health_check(executable=self.executable)

        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(health.reason_code, "MLC_LLM_ENVIRONMENT_READY")

    async def test_rejects_unsupported_host_before_process_start(self):
        with (
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.mlc_llm_runtime_adapter.asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(MlcLlmRuntimeError, "mlc_llm_host_unsupported"),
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
