import json
import struct
import tempfile
import unittest
from pathlib import Path

from agent.inference.engine_requirement import (
    annotate_required_engines,
    required_engine_id,
)


def _string(value: str) -> bytes:
    raw = value.encode()
    return struct.pack("<Q", len(raw)) + raw


def _gguf(path: Path, **values: str) -> None:
    body = b"".join(
        _string(key.replace("__", ".")) + struct.pack("<I", 8) + _string(value)
        for key, value in values.items()
    )
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, len(values)) + body)


class RequiredEngineTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.counter = 0

    def _package(self, *names: str, **documents: dict) -> Path:
        self.counter += 1
        folder = self.root / f"package-{self.counter}"
        folder.mkdir()
        for name in names:
            (folder / name).write_bytes(b"x" * 32)
        for name, document in documents.items():
            (folder / f"{name}.json").write_text(json.dumps(document), "utf-8")
        return folder

    def _resolve(self, path: Path, **metadata):
        return required_engine_id({"path": str(path), "model_metadata": metadata})

    def test_gguf_language_model_with_tokenizer_uses_llama_cpp(self):
        path = self.root / "chat.gguf"
        _gguf(path, general__architecture="newarch", tokenizer__ggml__model="gpt2")
        self.assertEqual(self._resolve(path), "llama.cpp-cli")

    def test_wan_video_gguf_without_architecture_or_metadata(self):
        path = self.root / "Wan2.2-TI2V-5B-Q4_K_S.gguf"
        _gguf(path)
        self.assertEqual(self._resolve(path), "stable-diffusion.cpp")

    def test_diffusion_gguf_is_recognized_by_header_or_task(self):
        header = self.root / "a.gguf"
        _gguf(header, general__architecture="flux")
        self.assertEqual(self._resolve(header), "stable-diffusion.cpp")
        task = self.root / "b.gguf"
        _gguf(task)
        for tag in ("text-to-video", "image-to-video", "text-to-image"):
            self.assertEqual(self._resolve(task, pipeline_tag=tag), "stable-diffusion.cpp")

    def test_diffusion_gguf_gets_generation_specialty(self):
        video = self.root / "Wan2.2-TI2V-5B-Q4_K_S.gguf"
        _gguf(video, general__architecture="wan")
        image = self.root / "flux.1-dev.gguf"
        _gguf(image, general__architecture="flux")
        chat = self.root / "chat.gguf"
        _gguf(chat, general__architecture="llama", tokenizer__ggml__model="gpt2")
        entries = [{"path": str(item), "format": "gguf"} for item in (video, image, chat)]
        annotate_required_engines(entries, model_root=self.root)
        self.assertEqual(entries[0]["detected_capabilities"], ["video-generation"])
        self.assertEqual(entries[1]["detected_capabilities"], ["image-generation"])
        self.assertNotIn("detected_capabilities", entries[2])

    def test_unknown_gguf_is_not_guessed(self):
        path = self.root / "mystery.gguf"
        _gguf(path)
        self.assertIsNone(self._resolve(path))
        self.assertIsNone(self._resolve(path, pipeline_tag="text-to-speech"))
        _gguf(path, general__architecture="cogvideo")
        self.assertIsNone(self._resolve(path, pipeline_tag="text-to-video"))

    def test_specialties_map_to_their_engines(self):
        cases = (
            (("model.safetensors",), {"pipeline_tag": "text-generation"}, "transformers"),
            (("model.safetensors",), {"pipeline_tag": "text-to-image"}, "diffusers"),
            (("model.safetensors",), {"pipeline_tag": "sentence-similarity"}, "pytorch"),
            (("model.safetensors",), {"library_name": "mlx", "pipeline_tag": "text-generation"}, "mlx-lm"),
            (("model.onnx",), {"pipeline_tag": "text-to-speech"}, "piper"),
            (("model.onnx",), {"pipeline_tag": "feature-extraction"}, "onnxruntime"),
            (("model.onnx", "genai_config.json"), {}, "onnxruntime-genai"),
            (("model.bin", "vocabulary.txt"), {}, "faster-whisper"),
            (("ggml-base.bin",), {}, "whisper.cpp"),
            (("model.nemo",), {}, "nemo-speech"),
            (("model.pte",), {}, "executorch"),
            (("openvino_model.xml",), {}, "openvino"),
        )
        for names, metadata, expected in cases:
            with self.subTest(names=names, metadata=metadata):
                self.assertEqual(self._resolve(self._package(*names), **metadata), expected)

    def test_local_folders_are_classified_from_their_config_files(self):
        diffusers = self._package("model.safetensors", model_index={"_class_name": "WanPipeline"})
        self.assertEqual(self._resolve(diffusers), "diffusers")
        llm = self._package("model.safetensors", config={"architectures": ["NewForCausalLM"]})
        self.assertEqual(self._resolve(llm), "transformers")
        self.assertIsNone(self._resolve(self._package("model.safetensors")))
        self.assertIsNone(self._resolve(self._package("readme.txt")))

    def test_annotation_covers_packages_without_a_primary_artifact(self):
        folder = self._package("model.onnx")
        entries = [{
            "source_kind": "managed_model_package",
            "package_id": folder.name,
            "format": "onnx",
            "task": "feature_extraction",
        }]
        annotate_required_engines(entries, model_root=self.root)
        self.assertEqual(entries[0]["required_engine_id"], "onnxruntime")

    def test_every_returned_engine_has_a_bundled_engine_card(self):
        source = (Path(__file__).resolve().parents[1] / "agent/inference/engine_requirement.py").read_text("utf-8")
        catalog = json.loads(
            (Path(__file__).resolve().parents[2]
             / "desktop/assets/inference_engines/runtime_engine_catalog.json").read_text("utf-8")
        )
        known = {rid for item in catalog["sources"] for rid in item["managed_runtime_ids"]}
        for engine in (
            "llama.cpp-cli", "stable-diffusion.cpp", "transformers", "diffusers",
            "pytorch", "mlx-lm", "mlc-llm", "onnxruntime", "onnxruntime-genai",
            "piper", "faster-whisper", "whisper.cpp", "nemo-speech", "executorch",
            "openvino", "tensorflow", "mediapipe", "paddlepaddle", "paddlenlp",
            "tensorrt", "speechbrain", "espnet", "ollama",
        ):
            self.assertIn(f'"{engine}"', source)
            self.assertIn(engine, known)


if __name__ == "__main__":
    unittest.main()
