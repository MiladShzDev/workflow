import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
)
from agent.inference.tensorrt_runtime_adapter import (
    TensorRTManagedInferenceAdapter,
    TensorRTRuntimeError,
)


class TensorRTManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adapter = TensorRTManagedInferenceAdapter()
        self.manifest = {
            "input_name": "images",
            "output_name": "scores",
            "input_width": 224,
            "input_height": 224,
            "mean": [0.485, 0.456, 0.406],
            "std": [0.229, 0.224, 0.225],
            "scale": 255.0,
            "channel_order": "RGB",
            "output_activation": "probabilities",
            "layout": "NCHW",
            "labels": ["cat", "dog"],
        }

    def test_registers_only_linux_x86_64_cuda_image_classification(self):
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(self.adapter)
        self.assertIs(
            registry.resolve(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
            ),
            self.adapter,
        )
        self.assertIs(
            registry.resolve_for_host(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
                os_name="linux",
                architecture="x86_64",
                abi="generic",
                backend="cuda",
            ),
            self.adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "tensorrt",
                model_format="tensorrt",
                task="image_classification",
                os_name="darwin",
                architecture="arm64",
                abi="macos-arm64",
                backend="mps",
            )
        )
        self.assertFalse(
            self.adapter.supports(
                model_format="tensorrt",
                task="text_generation",
            )
        )

    def test_manifest_accepts_explicit_static_image_contract(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "myagent-tensorrt-inference.json"
            path.write_text(json.dumps(self.manifest), encoding="utf-8")
            parsed = self.adapter._manifest(path)
        self.assertEqual(parsed["input_name"], "images")
        self.assertEqual(parsed["layout"], "NCHW")

    def test_manifest_rejects_invalid_or_ambiguous_contracts(self):
        invalid = (
            {"input_width": 0},
            {"std": [0.0, 0.2, 0.3]},
            {"channel_order": "RGBA"},
            {"output_activation": "sigmoid"},
            {"layout": "NHWC8"},
            {"scale": float("nan")},
            {"unexpected": True},
            {"labels": ["cat", 1]},
        )
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "manifest.json"
            for override in invalid:
                path.write_text(
                    json.dumps({**self.manifest, **override}),
                    encoding="utf-8",
                )
                with self.subTest(override=override), self.assertRaises(
                    TensorRTRuntimeError
                ):
                    self.adapter._manifest(path)

    def test_requires_local_engine_plan_and_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary)
            (model / "model.plan").write_bytes(b"approved-plan-placeholder")
            (model / "myagent-tensorrt-inference.json").write_text(
                json.dumps(self.manifest),
                encoding="utf-8",
            )
            resolved, parsed = self.adapter._model_directory(model)
            self.assertEqual(resolved, model.resolve())
            self.assertEqual(parsed["output_name"], "scores")
            (model / "model.plan").unlink()
            with self.assertRaisesRegex(
                TensorRTRuntimeError,
                "tensorrt_model_layout_invalid",
            ):
                self.adapter._model_directory(model)

    def test_rejects_symlinked_engine_and_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            external = root / "external.plan"
            external.write_bytes(b"plan")
            model = root / "model"
            model.mkdir()
            (model / "model.plan").symlink_to(external)
            (model / "myagent-tensorrt-inference.json").write_text(
                json.dumps(self.manifest),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                TensorRTRuntimeError,
                "tensorrt_model_layout_invalid",
            ):
                self.adapter._model_directory(model)

    def test_rejects_unexpected_model_files_and_nested_plugin_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            model = Path(temporary)
            (model / "model.plan").write_bytes(b"approved-plan-placeholder")
            (model / "myagent-tensorrt-inference.json").write_text(
                json.dumps(self.manifest),
                encoding="utf-8",
            )
            (model / "custom_plugin.so").write_bytes(b"not-allowed")
            with self.assertRaisesRegex(
                TensorRTRuntimeError,
                "tensorrt_model_layout_invalid",
            ):
                self.adapter._model_directory(model)

    async def test_generic_text_generation_entrypoint_fails_closed(self):
        with self.assertRaisesRegex(
            TensorRTRuntimeError,
            "tensorrt_image_input_required",
        ):
            await self.adapter.generate(
                executable=Path("/not-installed/python"),
                model_path=Path("/not-installed/model"),
                prompt="not an image",
                options={},
            )

    async def test_classification_rejects_invalid_top_k_before_process_start(self):
        with self.assertRaisesRegex(
            TensorRTRuntimeError,
            "tensorrt_top_k_invalid",
        ):
            await self.adapter.classify_image(
                executable=Path("/not-installed/python"),
                model_path=Path("/not-installed/model"),
                image_bytes=b"image",
                top_k=0,
            )


if __name__ == "__main__":
    unittest.main()
