import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.executorch_runtime_adapter import (
    ExecuTorchManagedRuntimeInferenceAdapter,
    ExecuTorchRuntimeError,
)
from agent.inference.runtime_inference_adapters import (
    RuntimeInferenceFailureCode,
    classify_runtime_inference_failure,
)


class ExecuTorchManagedRuntimeInferenceAdapterTests(
    unittest.IsolatedAsyncioTestCase
):
    def setUp(self):
        if os.name == "nt":
            self.skipTest("ExecuTorch driver currently declares Linux x86_64 CPU only")
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.venv = self.root / "venv"
        self.bin = self.venv / "bin"
        self.bin.mkdir(parents=True)
        self.interpreter = self.bin / "python"
        self.interpreter.write_bytes(b"python-test-fixture")
        self.interpreter.chmod(0o755)
        (self.venv / "pyvenv.cfg").write_text(
            "home = /managed/python\n", encoding="utf-8"
        )
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "model.pte").write_bytes(b"pte-model")
        (self.model / "tokenizer.json").write_text(
            '{"version":"1.0"}', encoding="utf-8"
        )
        self.adapter = ExecuTorchManagedRuntimeInferenceAdapter()

    def tearDown(self):
        self.temp.cleanup()

    def test_declares_only_executorch_text_generation_on_linux_cpu(self):
        self.assertTrue(self.adapter.supports(
            model_format="executorch", task="text_generation"
        ))
        self.assertFalse(self.adapter.supports(
            model_format="pytorch", task="text_generation"
        ))
        self.assertFalse(self.adapter.supports(
            model_format="executorch", task="image_classification"
        ))
        target = self.adapter.supported_host_targets[0]
        self.assertEqual(
            (target.os_name, target.architecture, target.abi, target.backend),
            ("linux", "x86_64", "generic", "cpu"),
        )

    def test_model_preflight_accepts_one_root_tokenizer_and_pte(self):
        model, tokenizer = self.adapter._model_directory(self.model)
        self.assertEqual(model, self.model.resolve())
        self.assertEqual(tokenizer, (self.model / "tokenizer.json").resolve())

    def test_model_preflight_accepts_sentencepiece_tokenizer(self):
        (self.model / "tokenizer.json").unlink()
        (self.model / "tokenizer.model").write_bytes(b"sentencepiece")
        model, tokenizer = self.adapter._model_directory(self.model)
        self.assertEqual(model, self.model.resolve())
        self.assertEqual(tokenizer.name, "tokenizer.model")

    def test_model_preflight_rejects_ambiguous_or_missing_tokenizer(self):
        (self.model / "tokenizer.model").write_bytes(b"sentencepiece")
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_tokenizer_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)
        (self.model / "tokenizer.json").unlink()
        (self.model / "tokenizer.model").unlink()
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_tokenizer_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

    def test_model_preflight_rejects_malformed_json_tokenizer(self):
        (self.model / "tokenizer.json").write_text(
            "{not-json", encoding="utf-8"
        )
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_tokenizer_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

    def test_model_preflight_rejects_missing_or_empty_pte(self):
        (self.model / "model.pte").unlink()
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_model_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)
        (self.model / "model.pte").write_bytes(b"")
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_model_artifacts_invalid",
        ):
            self.adapter._model_directory(self.model)

    def test_model_preflight_rejects_symlinked_artifacts(self):
        linked = self.root / "linked-model"
        linked.mkdir()
        (linked / "model.pte").write_bytes(b"pte")
        (linked / "tokenizer.json").symlink_to(self.model / "tokenizer.json")
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_model_symlink_rejected",
        ):
            self.adapter._model_directory(linked)

    def test_interpreter_requires_app_managed_virtual_environment(self):
        outside = self.root / "python"
        outside.write_bytes(b"python")
        outside.chmod(0o755)
        with self.assertRaisesRegex(
            ExecuTorchRuntimeError,
            "executorch_isolated_interpreter_required",
        ):
            self.adapter._interpreter(outside)

    async def test_generate_uses_documented_local_llm_runner_api(self):
        captured = {}

        async def fake_run(argv, *, executable, timeout_seconds):
            captured.update(
                argv=argv,
                executable=executable,
                timeout=timeout_seconds,
            )
            return json.dumps({"text": "hello from executorch"}).encode()

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            result = await self.adapter.generate(
                executable=self.interpreter,
                model_path=self.model,
                prompt="hello",
                options={"max_tokens": 64, "temperature": 0.25, "timeout_seconds": 30},
            )

        self.assertEqual(result, {
            "text": "hello from executorch",
            "runtime_id": "executorch",
        })
        self.assertEqual(captured["timeout"], 30.0)
        self.assertEqual(captured["argv"][1:3], ["-c", self.adapter._SCRIPT])
        self.assertEqual(
            captured["argv"][3:],
            [
                str(self.model.resolve()),
                str((self.model / "tokenizer.json").resolve()),
                "hello",
                "64",
                "0.25",
            ],
        )
        self.assertIn("MultimodalRunner", self.adapter._SCRIPT)
        self.assertIn("generate_text", self.adapter._SCRIPT)
        self.assertIn("echo=False", self.adapter._SCRIPT)

    async def test_generate_rejects_invalid_options_before_process_launch(self):
        invalid_options = (
            {"max_tokens": True},
            {"max_tokens": 0},
            {"temperature": float("nan")},
            {"temperature": 2.1},
            {"timeout_seconds": 0},
            {"unexpected": True},
        )
        for options in invalid_options:
            with (
                self.subTest(options=options),
                patch.object(self.adapter, "_host_supported", return_value=True),
                patch.object(self.adapter, "_run") as run,
                self.assertRaises(ExecuTorchRuntimeError),
            ):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt="hello",
                    options=options,
                )
                run.assert_not_called()

    async def test_generate_rejects_empty_or_oversized_prompt(self):
        for prompt in (
            " ",
            "x" * (self.adapter._MAX_PROMPT_BYTES + 1),
            "🙂" * (self.adapter._MAX_PROMPT_BYTES // 4 + 1),
        ):
            with (
                self.subTest(length=len(prompt)),
                patch.object(self.adapter, "_host_supported", return_value=True),
                patch.object(self.adapter, "_run") as run,
                self.assertRaisesRegex(
                    ExecuTorchRuntimeError, "executorch_prompt_invalid"
                ),
            ):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt=prompt,
                    options={},
                )
                run.assert_not_called()

    async def test_generate_rejects_invalid_json_or_non_text_response(self):
        for payload in (b"not-json", b'{"text":null}', b'[]'):
            async def fake_run(argv, *, executable, timeout_seconds, payload=payload):
                return payload

            with (
                self.subTest(payload=payload),
                patch.object(self.adapter, "_host_supported", return_value=True),
                patch.object(self.adapter, "_run", new=fake_run),
                self.assertRaisesRegex(
                    ExecuTorchRuntimeError, "executorch_response_invalid"
                ),
            ):
                await self.adapter.generate(
                    executable=self.interpreter,
                    model_path=self.model,
                    prompt="hello",
                    options={},
                )

    async def test_health_probe_reports_import_readiness_not_model_readiness(self):
        async def fake_run(argv, *, executable, timeout_seconds):
            self.assertIn(self.adapter._HEALTH_SCRIPT, argv)
            self.assertEqual(timeout_seconds, 15)
            return json.dumps({
                "system": "Linux",
                "machine": "x86_64",
                "runner": True,
                "generation_config": True,
                "text_input": True,
            }).encode()

        with (
            patch.object(self.adapter, "_host_supported", return_value=True),
            patch.object(self.adapter, "_run", new=fake_run),
        ):
            health = await self.adapter.health_check(executable=self.interpreter)

        self.assertTrue(health.healthy)
        self.assertTrue(health.ready)
        self.assertEqual(
            health.reason_code, "EXECUTORCH_RUNNER_ENVIRONMENT_READY"
        )

    async def test_health_probe_reports_missing_interpreter_before_host_check(self):
        health = await self.adapter.health_check(executable=None)
        self.assertFalse(health.healthy)
        self.assertEqual(
            health.reason_code, "RUNTIME_EXECUTABLE_UNAVAILABLE"
        )

    def test_timeout_and_output_failures_use_shared_failure_taxonomy(self):
        self.assertEqual(
            classify_runtime_inference_failure(
                ExecuTorchRuntimeError("executorch_timeout")
            ),
            RuntimeInferenceFailureCode.DEADLINE_EXCEEDED,
        )
        self.assertEqual(
            classify_runtime_inference_failure(
                ExecuTorchRuntimeError("executorch_response_too_large")
            ),
            RuntimeInferenceFailureCode.RESPONSE_INVALID,
        )

    async def test_generation_rejects_unsupported_host(self):
        with (
            patch.object(self.adapter, "_host_supported", return_value=False),
            self.assertRaisesRegex(
                ExecuTorchRuntimeError, "executorch_host_unsupported"
            ),
        ):
            await self.adapter.generate(
                executable=self.interpreter,
                model_path=self.model,
                prompt="hello",
                options={},
            )


if __name__ == "__main__":
    unittest.main()
