import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from agent.inference.gguf_vision_inference import (
    GGUFVisionInferenceError,
    GGUFVisionInferenceService,
)


class _FakeProcess:
    def __init__(self):
        self.returncode = None
        self.terminate = Mock(side_effect=self._terminate)
        self.kill = Mock(side_effect=self._kill)
        self.wait = AsyncMock(side_effect=self._wait)

    def _terminate(self):
        self.returncode = 0

    def _kill(self):
        self.returncode = -9

    async def _wait(self):
        return self.returncode


class _FakeResponse:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return {"choices": [{"message": {"content": "The image shows a mountain."}}]}


class _FakeHttpClient:
    def __init__(self, *args, **kwargs):
        self.post_payload = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def get(self, url):
        self.health_url = url
        return SimpleNamespace(status_code=200)

    async def post(self, url, *, json, timeout):
        self.post_payload = json
        self.post_url = url
        return _FakeResponse()


class GGUFVisionInferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.model = root / "gemma-3-4b-it-q4_0.gguf"
        self.projector = root / "mmproj-model-f16-4B.gguf"
        self.executable = root / "llama-server"
        self.model.write_bytes(b"model")
        self.projector.write_bytes(b"projector")
        self.executable.write_bytes(b"executable")
        self.executable.chmod(0o755)
        self.image = b"\xff\xd8\xff\xc0\x00\x11\x08\x00\x01\x00\x01\x03\x01\x11\x00\x02\x11\x00\x03\x11\x00\xff\xd9"

    def tearDown(self):
        self.temp.cleanup()

    def test_runs_server_with_main_model_and_projector_and_posts_image_data_url(self):
        process = _FakeProcess()
        client = _FakeHttpClient()
        with patch(
            "agent.inference.gguf_vision_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as spawn, patch(
            "agent.inference.gguf_vision_inference.httpx.AsyncClient",
            return_value=client,
        ):
            result = asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                    max_tokens=64,
                )
            )

        args = spawn.await_args.args
        self.assertEqual(Path(args[0]).resolve(), self.executable.resolve())
        self.assertIn("--model", args)
        model_arg = Path(args[args.index("--model") + 1])
        self.assertEqual(model_arg, self.model.resolve())
        self.assertIn("--mmproj", args)
        projector_arg = Path(args[args.index("--mmproj") + 1])
        self.assertEqual(projector_arg, self.projector.resolve())
        self.assertIn("127.0.0.1", args)
        self.assertIn("--api-key", args)
        self.assertNotIn("HF_TOKEN", spawn.await_args.kwargs["env"])
        image_part = client.post_payload["messages"][0]["content"][1]
        self.assertTrue(image_part["image_url"]["url"].startswith("data:image/jpeg;base64,"))
        self.assertEqual(result["response"], "The image shows a mountain.")
        self.assertTrue(result["generation_enabled"])
        process.terminate.assert_called_once()

    def test_discovers_unique_projector_in_nested_package_directory(self):
        self.projector.unlink()
        nested = Path(self.temp.name) / "vision"
        nested.mkdir()
        projector = nested / "visionmmprojf16.gguf"
        projector.write_bytes(b"nested projector")

        process = _FakeProcess()
        client = _FakeHttpClient()
        with patch(
            "agent.inference.gguf_vision_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as spawn, patch(
            "agent.inference.gguf_vision_inference.httpx.AsyncClient",
            return_value=client,
        ):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                )
            )
        args = spawn.await_args.args
        projector_arg = Path(args[args.index("--mmproj") + 1])
        self.assertEqual(projector_arg, projector.resolve())

    def test_uses_the_explicit_projector_when_package_contains_multiple_sidecars(self):
        selected = Path(self.temp.name) / "mmproj-qwen-vision.gguf"
        selected.write_bytes(b"selected projector")
        (Path(self.temp.name) / "mmproj-other-vision.gguf").write_bytes(b"other projector")

        process = _FakeProcess()
        client = _FakeHttpClient()
        with patch(
            "agent.inference.gguf_vision_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as spawn, patch(
            "agent.inference.gguf_vision_inference.httpx.AsyncClient",
            return_value=client,
        ):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    mmproj_path=str(selected),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                )
            )
        args = spawn.await_args.args
        self.assertEqual(
            Path(args[args.index("--mmproj") + 1]),
            selected.resolve(),
        )

    def test_rejects_explicit_projector_outside_model_package(self):
        outside_temp = tempfile.TemporaryDirectory()
        outside = Path(outside_temp.name) / "outside-mmproj.gguf"
        outside.write_bytes(b"outside")
        try:
            with self.assertRaisesRegex(GGUFVisionInferenceError, "mmproj_path_unsafe"):
                asyncio.run(
                    GGUFVisionInferenceService(self.executable).generate(
                        model_path=str(self.model),
                        mmproj_path=str(outside),
                        prompt="Describe this",
                        image=self.image,
                        image_media_type="image/jpeg",
                    )
                )
        finally:
            outside_temp.cleanup()

    def test_rejects_images_above_pixel_budget(self):
        png = (
            b"\x89PNG\r\n\x1a\n"
            + (13).to_bytes(4, "big")
            + b"IHDR"
            + (4097).to_bytes(4, "big")
            + (1025).to_bytes(4, "big")
            + b"\x08\x02\x00\x00\x00"
        )
        with self.assertRaisesRegex(GGUFVisionInferenceError, "image_dimensions_out_of_bounds"):
            GGUFVisionInferenceService._validate_image(png, "image/png")

    def test_rejects_images_without_readable_dimensions(self):
        png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
        with self.assertRaisesRegex(GGUFVisionInferenceError, "invalid_image_dimensions"):
            GGUFVisionInferenceService._validate_image(png, "image/png")

    def test_terminates_server_when_request_is_cancelled(self):
        class CancelClient(_FakeHttpClient):
            async def post(self, url, *, json, timeout):
                raise asyncio.CancelledError()

        process = _FakeProcess()
        with patch(
            "agent.inference.gguf_vision_inference.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ), patch(
            "agent.inference.gguf_vision_inference.httpx.AsyncClient",
            return_value=CancelClient(),
        ):
            with self.assertRaises(asyncio.CancelledError):
                asyncio.run(
                    GGUFVisionInferenceService(self.executable).generate(
                        model_path=str(self.model),
                        prompt="Describe this",
                        image=self.image,
                        image_media_type="image/jpeg",
                    )
                )
        process.terminate.assert_called_once()
        process.wait.assert_awaited_once()

    def test_rejects_missing_projector(self):
        self.projector.unlink()
        with self.assertRaisesRegex(GGUFVisionInferenceError, "mmproj_not_found"):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                )
            )

    def test_rejects_ambiguous_projector_inventory(self):
        (Path(self.temp.name) / "mmproj-another.gguf").write_bytes(b"other")
        with self.assertRaisesRegex(GGUFVisionInferenceError, "mmproj_ambiguous"):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                )
            )

    def test_rejects_image_media_type_mismatch(self):
        with self.assertRaisesRegex(GGUFVisionInferenceError, "image_content_type_mismatch"):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.model),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/png",
                )
            )

    def test_rejects_projector_as_primary_model(self):
        with self.assertRaisesRegex(GGUFVisionInferenceError, "auxiliary_gguf_artifact_not_runnable"):
            asyncio.run(
                GGUFVisionInferenceService(self.executable).generate(
                    model_path=str(self.projector),
                    prompt="Describe this",
                    image=self.image,
                    image_media_type="image/jpeg",
                )
            )


if __name__ == "__main__":
    unittest.main()
