import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.gguf_inference import GGUFInferenceError, GGUFInferenceService
from agent.inference.runtime import RuntimeRegistry


class GGUFInferenceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.executable = root / "llama-cli"
        self.executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.executable.chmod(0o755)
        self.model = root / "model.gguf"
        self.model.write_bytes(b"GGUF-test-fixture")
        self.registry = RuntimeRegistry(str(self.executable))

    async def asyncTearDown(self):
        self.temp.cleanup()

    async def test_generates_prompt_with_selected_model_using_argument_list(self):
        process = AsyncMock()
        process.communicate.return_value = (b"model answer", b"")
        process.returncode = 0
        with patch("agent.inference.gguf_inference.asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)) as spawn:
            result = await GGUFInferenceService(self.registry).generate(
                model_path=str(self.model), prompt="Say hello", max_tokens=128
            )
        self.assertEqual(result["response"], "model answer")
        self.assertTrue(result["generation_enabled"])
        self.assertTrue(result["model_loaded"])
        args = spawn.await_args.args
        self.assertEqual(args[0], str(self.executable.resolve()))
        self.assertIn(str(self.model.resolve()), args)
        self.assertIn("--single-turn", args)
        self.assertNotIn("--no-conversation", args)
        self.assertEqual(spawn.await_args.kwargs["stdin"], asyncio.subprocess.DEVNULL)
        self.assertNotIn("shell", spawn.await_args.kwargs)

    async def test_applies_validated_hardware_tuning_arguments(self):
        process = AsyncMock()
        process.communicate.return_value = (b"model answer", b"")
        process.returncode = 0
        with patch("agent.inference.gguf_inference.asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)) as spawn:
            result = await GGUFInferenceService(self.registry).generate(
                model_path=str(self.model), prompt="hello", max_tokens=256,
                threads=6, gpu_layers=24, context_size=8192,
            )
        args = list(spawn.await_args.args)
        self.assertIn("--threads", args)
        self.assertEqual(args[args.index("--threads") + 1], "6")
        self.assertEqual(args[args.index("--n-gpu-layers") + 1], "24")
        self.assertEqual(args[args.index("--ctx-size") + 1], "8192")
        self.assertEqual(result["inference_settings"], {"threads": 6, "gpu_layers": 24, "context_size": 8192})

    async def test_rejects_out_of_range_hardware_tuning(self):
        service = GGUFInferenceService(self.registry)
        for key, value, reason in [
            ("threads", 0, "invalid_threads"),
            ("gpu_layers", -1, "invalid_gpu_layers"),
            ("context_size", 100, "invalid_context_size"),
        ]:
            with self.subTest(setting=key):
                with self.assertRaisesRegex(GGUFInferenceError, reason):
                    await service.generate(model_path=str(self.model), prompt="hello", **{key: value})

    async def test_extracts_answer_from_interactive_cli_output(self):
        prompt = "Reply with exactly: MYAGENT_NATIVE_OK"
        raw = """Loading model...

build      : b11669-620d2225c
available commands:
  /exit or Ctrl+C     stop or exit

> Reply with exactly: MYAGENT_NATIVE_OK
MYAGENT_NATIVE_OK

[ Prompt: 29.4 t/s | Generation: 3.7 t/s ]

>
Exiting..."""
        self.assertEqual(
            GGUFInferenceService._extract_response(raw, prompt),
            "MYAGENT_NATIVE_OK",
        )

    async def test_strips_assistant_role_label_from_generated_text(self):
        self.assertEqual(
            GGUFInferenceService._extract_response(
                "Assistant: The image shows a white M.\n", "Describe image"
            ),
            "The image shows a white M.",
        )

    async def test_extracts_assistant_answer_after_banner_when_prompt_echo_is_suppressed(self):
        raw = """Loading model...
build      : b11669-620d2225c
available commands:
  /exit or Ctrl+C     stop or exit

Assistant: The image shows a white M.
"""
        self.assertEqual(
            GGUFInferenceService._extract_response(raw, "Describe image"),
            "The image shows a white M.",
        )

    async def test_never_returns_cli_startup_banner_without_prompt_boundary(self):
        raw = """Loading model...
build      : b11669-620d2225c
available commands:
  /exit or Ctrl+C     stop or exit
"""
        self.assertEqual(
            GGUFInferenceService._extract_response(raw, "Describe image"),
            "",
        )

    async def test_preserves_plain_model_output(self):
        self.assertEqual(
            GGUFInferenceService._extract_response("model answer\n", "Say hello"),
            "model answer",
        )

    async def test_rejects_multimodal_projector_as_standalone_model(self):
        projector = Path(self.temp.name) / "mmproj-model-f16-4B.gguf"
        projector.write_bytes(b"GGUF-projector-fixture")
        with self.assertRaisesRegex(GGUFInferenceError, "auxiliary_gguf_artifact_not_runnable"):
            await GGUFInferenceService(self.registry).generate(
                model_path=str(projector), prompt="hello"
            )

    async def test_rejects_non_gguf_and_non_absolute_paths(self):
        service = GGUFInferenceService(self.registry)
        with self.assertRaisesRegex(GGUFInferenceError, "model_path_must_be_absolute"):
            await service.generate(model_path="relative/model.gguf", prompt="hello")
        with self.assertRaisesRegex(GGUFInferenceError, "unsupported_model_format"):
            await service.generate(model_path=str(self.executable), prompt="hello")

    async def test_requires_configured_runtime(self):
        with self.assertRaisesRegex(GGUFInferenceError, "llama_cpp_runtime_not_configured"):
            await GGUFInferenceService(RuntimeRegistry()).generate(
                model_path=str(self.model), prompt="hello"
            )

    async def test_rejects_invalid_prompt(self):
        with self.assertRaisesRegex(GGUFInferenceError, "invalid_prompt"):
            await GGUFInferenceService(self.registry).generate(
                model_path=str(self.model), prompt="  "
            )

    async def test_cancellation_kills_and_reaps_child_process(self):
        process = AsyncMock()
        process.communicate.side_effect = [
            asyncio.CancelledError(),
            (b"", b""),
        ]
        process.kill = Mock()
        with patch(
            "agent.inference.gguf_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await GGUFInferenceService(self.registry).generate(
                    model_path=str(self.model), prompt="hello"
                )
        process.kill.assert_called_once()
        self.assertEqual(process.communicate.await_count, 2)

    async def test_cancellation_reaps_child_when_process_already_exited(self):
        process = AsyncMock()
        process.communicate.side_effect = [
            asyncio.CancelledError(),
            (b"", b""),
        ]
        process.kill = Mock(side_effect=ProcessLookupError())
        with patch(
            "agent.inference.gguf_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await GGUFInferenceService(self.registry).generate(
                    model_path=str(self.model), prompt="hello"
                )
        process.kill.assert_called_once()
        self.assertEqual(process.communicate.await_count, 2)

    async def test_times_out_and_kills_process(self):
        process = AsyncMock()
        process.communicate.side_effect = [__import__("asyncio").TimeoutError(), (b"", b"")]
        process.kill = Mock()
        with patch("agent.inference.gguf_inference.asyncio.create_subprocess_exec", new=AsyncMock(return_value=process)):
            with self.assertRaisesRegex(GGUFInferenceError, "inference_timeout"):
                await GGUFInferenceService(self.registry, timeout_seconds=1).generate(
                    model_path=str(self.model), prompt="hello"
                )
        process.kill.assert_called_once()


if __name__ == "__main__":
    unittest.main()
