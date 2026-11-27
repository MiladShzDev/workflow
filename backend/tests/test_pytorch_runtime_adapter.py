import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from agent.inference.pytorch_runtime_adapter import (
    PyTorchManagedInferenceAdapter,
    PyTorchRuntimeError,
)


class PyTorchManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        if os.name == "nt":
            self.skipTest("PyTorch driver currently declares macOS arm64 CPU only")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / "venv"
        self.bin = self.venv / "bin"
        self.bin.mkdir(parents=True)
        self.interpreter = self.bin / "python3"
        self.interpreter.write_bytes(b"python-test-fixture")
        self.interpreter.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text("home = /managed/python\n", encoding="utf-8")
        self.model = self.root / "model"
        self.model.mkdir()
        with zipfile.ZipFile(self.model / "model.pt", "w") as archive:
            archive.writestr("archive/data.pkl", b"data")
            archive.writestr("archive/constants.pkl", b"constants")
            archive.writestr("archive/code/__torch__.py", b"class Model: pass")
            archive.writestr("archive/version", b"1")
        (self.model / "config.json").write_text(
            json.dumps({
                "model_type": "bert",
                "max_position_embeddings": 128,
                "hidden_size": 8,
                "pad_token_id": 0,
            }),
            encoding="utf-8",
        )
        (self.model / "tokenizer.json").write_text(
            json.dumps({"version": "1.0", "model": {"type": "WordLevel"}}),
            encoding="utf-8",
        )
        self.adapter = PyTorchManagedInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_torchscript_embeddings_on_macos_arm64_cpu(self):
        self.assertTrue(self.adapter.supports(model_format="pytorch", task="embeddings"))
        self.assertFalse(self.adapter.supports(model_format="pytorch", task="text_generation"))
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("darwin", "arm64", "macos-arm64", "cpu"),
        )

    def test_requires_app_managed_virtual_environment(self):
        with self.assertRaisesRegex(PyTorchRuntimeError, "isolated_interpreter_required"):
            self.adapter._interpreter(self.root / "python3")

    def test_model_preflight_accepts_local_torchscript_bundle(self):
        model, config, tokenizer = self.adapter._model_artifacts(self.model)
        self.assertEqual(model.name, "model.pt")
        self.assertEqual(config.name, "config.json")
        self.assertEqual(tokenizer.name, "tokenizer.json")

    def test_model_preflight_rejects_invalid_torchscript_archive(self):
        (self.model / "model.pt").write_bytes(b"not-a-torchscript-archive")
        with self.assertRaisesRegex(PyTorchRuntimeError, "model_artifacts_invalid"):
            self.adapter._model_artifacts(self.model)

    def test_model_preflight_rejects_invalid_config_and_symlinks(self):
        (self.model / "config.json").write_text('{"hidden_size":0}', encoding="utf-8")
        with self.assertRaisesRegex(PyTorchRuntimeError, "model_artifacts_invalid"):
            self.adapter._model_artifacts(self.model)
        (self.model / "config.json").write_text('{"hidden_size":8}', encoding="utf-8")
        (self.model / "tokenizer.json").unlink()
        (self.model / "tokenizer.json").symlink_to(self.model / "config.json")
        with self.assertRaisesRegex(PyTorchRuntimeError, "symlink_rejected"):
            self.adapter._model_artifacts(self.model)

    async def test_generate_runs_offline_cpu_torchscript_embedding_contract(self):
        captured = {}

        async def fake_run(argv, *, executable, timeout_seconds):
            captured.update(argv=argv, executable=executable, timeout=timeout_seconds)
            return json.dumps({"embedding": [0.1, -0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]}).encode()

        with patch.object(self.adapter, "_run", side_effect=fake_run), patch.object(
            self.adapter, "_host_supported", return_value=True
        ):
            result = await self.adapter.generate(
                executable=self.interpreter,
                model_path=self.model,
                prompt="hello world",
                options={"threads": 2, "timeout_seconds": 30},
            )
        self.assertEqual(result["runtime_id"], "pytorch")
        self.assertEqual(len(result["embedding"]), 8)
        self.assertEqual(captured["argv"][0], str(self.interpreter.resolve()))
        self.assertIn("torch.jit.load", captured["argv"][2])
        self.assertEqual(captured["argv"][-1], "2")
        self.assertEqual(captured["timeout"], 30.0)

    async def test_generate_rejects_generation_only_options_before_process(self):
        async def fake_run(*args, **kwargs):
            self.fail("unsupported options must fail before subprocess creation")

        with patch.object(self.adapter, "_run", side_effect=fake_run), patch.object(
            self.adapter, "_host_supported", return_value=True
        ):
            with self.assertRaisesRegex(
                PyTorchRuntimeError, "generation_options_unsupported"
            ):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt="hello",
                    options={"max_tokens": 32},
                )

    async def test_generate_rejects_invalid_prompt_and_embedding_response(self):
        async def fake_run(*args, **kwargs):
            return b'{"embedding":[NaN]}'

        with patch.object(self.adapter, "_run", side_effect=fake_run), patch.object(
            self.adapter, "_host_supported", return_value=True
        ):
            with self.assertRaisesRegex(PyTorchRuntimeError, "prompt_invalid"):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt=" ",
                    options={},
                )
            with self.assertRaises(PyTorchRuntimeError):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt="hello",
                    options={},
                )

    async def test_health_probe_checks_torch_cpu_and_tokenizers_imports(self):
        async def fake_run(*args, **kwargs):
            return json.dumps({
                "system": "Darwin",
                "machine": "arm64",
                "torch": "2.14.0",
                "cpu": True,
                "jit_load": True,
                "inference_mode": True,
            }).encode()

        with patch.object(self.adapter, "_run", side_effect=fake_run), patch.object(
            self.adapter, "_host_supported", return_value=True
        ):
            health = await self.adapter.health_check(executable=self.interpreter)
        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)

    async def test_rejects_unsupported_host_before_process_creation(self):
        async def fake_run(*args, **kwargs):
            self.fail("unsupported host must not create a subprocess")

        with patch.object(self.adapter, "_run", side_effect=fake_run), patch.object(
            self.adapter, "_host_supported", return_value=False
        ):
            health = await self.adapter.health_check(executable=self.interpreter)
            self.assertFalse(health.healthy)
            with self.assertRaisesRegex(PyTorchRuntimeError, "host_unsupported"):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt="hello",
                    options={},
                )


if __name__ == "__main__":
    unittest.main()
