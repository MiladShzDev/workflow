import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.inference.openvino_runtime_adapter import (
    OpenVinoManagedRuntimeInferenceAdapter,
    OpenVinoRuntimeError,
)


class OpenVinoManagedRuntimeInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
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
        (self.model / "openvino_model.xml").write_text("<net/>", encoding="utf-8")
        (self.model / "openvino_model.bin").write_bytes(b"weights")
        self.adapter = OpenVinoManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_openvino_text_generation_and_apple_silicon_cpu(self):
        self.assertTrue(
            self.adapter.supports(model_format="openvino", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="onnx", task="text_generation")
        )
        self.assertFalse(
            self.adapter.supports(model_format="openvino", task="embeddings")
        )
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(target.os_name, "darwin")
        self.assertEqual(target.architecture, "arm64")
        self.assertEqual(target.abi, "macos-arm64")
        self.assertEqual(target.backend, "cpu")
        self.assertEqual(self.adapter.supported_devices, ("CPU",))

    def test_requires_an_app_managed_virtual_environment_interpreter(self):
        system_python = self.root / "python3"
        system_python.write_text("not a venv", encoding="utf-8")
        system_python.chmod(0o755)
        with self.assertRaisesRegex(
            OpenVinoRuntimeError, "openvino_isolated_interpreter_required"
        ):
            self.adapter._interpreter(system_python)

    def test_rejects_model_directory_without_openvino_ir_and_config(self):
        incomplete = self.root / "incomplete"
        incomplete.mkdir()
        (incomplete / "config.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(
            OpenVinoRuntimeError, "openvino_model_artifacts_invalid"
        ):
            self.adapter._model_directory(incomplete)

    def test_rejects_symlinked_model_artifact(self):
        link = self.model / "linked.bin"
        link.symlink_to(self.model / "openvino_model.bin")
        with self.assertRaisesRegex(
            OpenVinoRuntimeError, "openvino_model_symlink_rejected"
        ):
            self.adapter._model_directory(self.model)

    async def test_rejects_unsupported_device_before_process_creation(self):
        with (
            patch(
                "agent.inference.openvino_runtime_adapter."
                "asyncio.create_subprocess_exec"
            ) as create,
            self.assertRaisesRegex(OpenVinoRuntimeError, "openvino_device_unsupported"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={"device": "GPU.0"},
            )
        create.assert_not_awaited()

    async def test_uses_fixed_genai_entrypoint_and_returns_text(self):
        output = json.dumps({"text": "hello from OpenVINO", "device": "CPU"}).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with patch(
            "agent.inference.openvino_runtime_adapter.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as create:
            result = await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="say hello",
                options={
                    "max_tokens": 32,
                    "threads": 4,
                    "gpu_layers": 0,
                    "context_size": 4096,
                },
            )
        self.assertEqual(
            result,
            {
                "status": "completed",
                "text": "hello from OpenVINO",
                "response": "hello from OpenVINO",
                "runtime_id": "openvino",
                "device": "CPU",
            },
        )
        args, kwargs = create.await_args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertEqual(args[1:3], ("-c", self.adapter._GENERATION_SCRIPT))
        self.assertIn("result.texts[0]", self.adapter._GENERATION_SCRIPT)
        self.assertEqual(args[3], str(self.model.resolve()))
        self.assertEqual(args[4:], ("CPU", "say hello", "32"))
        self.assertNotIn("shell", kwargs)
        self.assertEqual(kwargs["env"]["HF_HUB_OFFLINE"], "1")
        self.assertEqual(kwargs["env"]["PYTHONNOUSERSITE"], "1")

    async def test_device_inventory_uses_openvino_core_plugin_enumeration(self):
        output = json.dumps({
            "devices": ["CPU", "GPU.0"],
            "openvino_version": "2026.4.1",
        }).encode()
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[output, b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.openvino_runtime_adapter."
                "asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ) as create,
            patch(
                "agent.inference.openvino_runtime_adapter.platform.system",
                return_value="Darwin",
            ),
            patch(
                "agent.inference.openvino_runtime_adapter.platform.machine",
                return_value="arm64",
            ),
        ):
            inventory = await self.adapter.device_inventory(
                executable=self.executable
            )
        self.assertEqual(inventory["devices"], ["CPU", "GPU.0"])
        self.assertEqual(inventory["supported_devices"], ["CPU"])
        self.assertEqual(inventory["openvino_version"], "2026.4.1")
        self.assertIn(self.adapter._DEVICE_SCRIPT, create.await_args.args)

    async def test_rejects_invalid_json_generation_response(self):
        process = SimpleNamespace(
            stdout=SimpleNamespace(read=AsyncMock(side_effect=[b"not-json", b""])),
            wait=AsyncMock(return_value=0),
            returncode=0,
            pid=123,
        )
        with (
            patch(
                "agent.inference.openvino_runtime_adapter."
                "asyncio.create_subprocess_exec",
                new=AsyncMock(return_value=process),
            ),
            self.assertRaisesRegex(OpenVinoRuntimeError, "openvino_response_invalid"),
        ):
            await self.adapter.generate(
                executable=self.executable,
                model_path=self.model,
                prompt="hello",
                options={},
            )


if __name__ == "__main__":
    unittest.main()
