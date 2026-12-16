import tempfile
import unittest
from pathlib import Path

from agent.inference.comfyui_runtime_adapter import (
    ComfyUIManagedInferenceAdapter,
    ComfyUIRuntimeError,
)
from agent.inference.runtime_inference_adapters import RuntimeInferenceFailureCode


class ComfyUIManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adapter = ComfyUIManagedInferenceAdapter()

    def test_supports_only_safetensors_text_to_image(self):
        self.assertTrue(self.adapter.supports(model_format="safetensors", task="text_to_image"))
        self.assertFalse(self.adapter.supports(model_format="diffusers", task="text_to_image"))
        self.assertFalse(self.adapter.supports(model_format="safetensors", task="image_to_image"))
        self.assertFalse(self.adapter.supports(model_format="safetensors", task="video_generation"))

    def test_request_defaults_and_bounds(self):
        value = self.adapter._request("  a lighthouse  ", {})
        self.assertEqual(value["prompt"], "a lighthouse")
        self.assertEqual((value["width"], value["height"], value["steps"]), (512, 512, 20))
        for options in (
            {"width": 255}, {"width": 1025}, {"width": 513},
            {"height": 2048}, {"steps": 0}, {"steps": 51},
            {"cfg": float("nan")}, {"seed": -1},
            {"custom_workflow": {}}, {"negative_prompt": "x" * 4001},
        ):
            with self.subTest(options=options), self.assertRaises(ComfyUIRuntimeError):
                self.adapter._request("valid prompt", options)

    def test_empty_prompt_and_non_mapping_options_rejected(self):
        with self.assertRaises(ComfyUIRuntimeError):
            self.adapter._request("  ", {})
        with self.assertRaises(ComfyUIRuntimeError):
            self.adapter._request("prompt", [])

    def test_model_must_be_regular_safetensors_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            invalid = root / "model.ckpt"
            invalid.write_bytes(b"x" * 2048)
            with self.assertRaises(ComfyUIRuntimeError):
                self.adapter._model_file(invalid)
            valid = root / "model.safetensors"
            valid.write_bytes(b"x" * 2048)
            self.assertEqual(self.adapter._model_file(valid), valid.resolve())

    def test_model_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "model.safetensors"
            target.write_bytes(b"x" * 2048)
            link = root / "link.safetensors"
            link.symlink_to(target)
            with self.assertRaises(ComfyUIRuntimeError):
                self.adapter._model_file(link)

    def test_model_symlinked_parent_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target_dir = root / "target"
            target_dir.mkdir()
            target = target_dir / "model.safetensors"
            target.write_bytes(b"x" * 2048)
            linked_dir = root / "linked"
            linked_dir.symlink_to(target_dir, target_is_directory=True)
            with self.assertRaises(ComfyUIRuntimeError):
                self.adapter._model_file(linked_dir / "model.safetensors")

    async def test_generic_generate_fails_closed(self):
        with self.assertRaises(ComfyUIRuntimeError) as raised:
            await self.adapter.generate(
                executable=Path("/unused"), model_path=Path("/unused"),
                prompt="prompt", options={},
            )
        self.assertEqual(
            raised.exception.code,
            RuntimeInferenceFailureCode.TASK_UNSUPPORTED.value,
        )

    def test_fixed_script_uses_only_core_nodes_and_no_workflow_input(self):
        script = self.adapter._SCRIPT
        self.assertIn('"--disable-all-custom-nodes"', script)
        self.assertIn('"--offline"', script)
        self.assertIn("nodes.CheckpointLoaderSimple()", script)
        self.assertIn("nodes.KSampler()", script)
        self.assertNotIn("workflow_json", script)
        self.assertNotIn("init_external_custom_nodes", script)


if __name__ == "__main__":
    unittest.main()
