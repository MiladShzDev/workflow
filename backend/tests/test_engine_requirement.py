import json
import struct
import tempfile
import unittest
from pathlib import Path

from agent.inference.engine_requirement import (
    annotate_required_engines,
    required_engine_id,
    resolve_required_engine,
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

    def test_task_is_read_from_safetensors_tensor_names(self):
        import struct
        for tensors, expected in (
            (["model.embed_tokens.weight", "lm_head.weight"], "text_generation"),
            (["down_blocks.0.conv.weight", "conv_in.weight"], "image_generation"),
        ):
            with self.subTest(expected=expected):
                header = json.dumps({name: {"dtype": "F16", "shape": [1], "data_offsets": [0, 2]}
                                     for name in tensors}).encode()
                root = self._package("weights.safetensors")
                (root / "weights.safetensors").write_bytes(
                    struct.pack("<Q", len(header)) + header + b"xx")
                resolution = resolve_required_engine({}, files_root=root)
                self.assertEqual(resolution.evidence["task"], expected)
        root = self._package("w.safetensors", config={"model_type": "qwen2"})
        self.assertEqual(
            resolve_required_engine({}, files_root=root).evidence["task"], "text_generation")

    def test_weights_are_identified_by_content_not_by_name(self):
        import struct
        for payload, expected in (
            (b"GGUF" + b"\x03\x00\x00\x00" + b"x" * 80, "gguf"),
            (struct.pack("<Q", 20) + b"{" + b" " * 19 + b"}" + b"x" * 64, "safetensors"),
            (b"PK\x03\x04" + b"x" * 80, "pytorch"),
        ):
            with self.subTest(expected=expected):
                root = self._package("blob-without-extension")
                (root / "blob-without-extension").write_bytes(payload)
                resolution = resolve_required_engine({}, files_root=root)
                self.assertEqual(resolution.evidence["format"], expected)

    def test_unusual_weight_suffix_or_hub_tags_still_select_a_format(self):
        for files, library, tags, expected in (
            (["model.ckpt"], "", [], "pytorch"),
            (["weights.bin", "config.json"], "", [], "pytorch"),
            (["notes.txt"], "", ["onnx"], "onnx"),
            (["notes.txt"], "transformers", [], "pytorch"),
        ):
            with self.subTest(files=files):
                entry = {"model_metadata": {"library_name": library, "tags": tags,
                                            "pipeline_tag": "text_generation"}}
                root = self._package(*files)
                resolution = resolve_required_engine(entry, files_root=root)
                self.assertEqual(resolution.evidence["format"], expected)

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

    def test_unresolved_models_report_the_exact_reason(self):
        unknown = self.root / "unknown-arch.gguf"
        _gguf(unknown, general__architecture="zimage")
        unserved = self.root / "cog.gguf"
        _gguf(unserved, general__architecture="cogvideo")
        cases = (
            ({"path": str(unknown)}, "GGUF_ARCHITECTURE_UNRECOGNIZED", "zimage"),
            ({"path": str(unserved)}, "GGUF_ARCHITECTURE_NOT_SERVED", "cogvideo"),
            ({"path": str(unknown), "task": "text_to_speech"}, "GGUF_TASK_NOT_SERVED", "zimage"),
            ({"path": str(self._package("model.safetensors"))}, "MODEL_TASK_UNDETERMINED", None),
            ({"path": str(self._package("readme.txt"))}, "MODEL_FORMAT_UNDETECTED", None),
            ({"model_id": "no-path"}, "MODEL_PATH_UNAVAILABLE", None),
        )
        for entry, reason, architecture in cases:
            with self.subTest(reason=reason):
                resolution = resolve_required_engine(entry)
                self.assertIsNone(resolution.engine_id)
                self.assertEqual(resolution.reason_code, reason)
                payload = resolution.to_payload()
                self.assertEqual(payload["status"], "unresolved")
                self.assertNotEqual(payload["message"], reason)
                if architecture:
                    self.assertEqual(payload["evidence"]["architecture"], architecture)
                    if reason != "GGUF_TASK_NOT_SERVED":
                        self.assertIn(architecture, payload["message"])
                else:
                    self.assertIsNone(payload["evidence"].get("architecture"))
                if reason == "GGUF_TASK_NOT_SERVED":
                    self.assertIn("text_to_speech", payload["message"])

    def test_inspection_envelope_is_used_when_files_are_not_listable(self):
        entry = {"inspection": {"format": "gguf", "architecture": "llama", "task": None}}
        resolution = resolve_required_engine(entry)
        self.assertEqual(resolution.engine_id, "llama.cpp-cli")
        self.assertEqual(resolution.reason_code, "ENGINE_RESOLVED")
        onnx = {"format": "onnx", "inspection": {"task": "feature-extraction"}}
        self.assertEqual(resolve_required_engine(onnx).engine_id, "onnxruntime")
        # Unknown architecture evidence from the envelope is still not guessed.
        self.assertIsNone(
            resolve_required_engine({"inspection": {"format": "gguf", "architecture": "zimage"}}).engine_id
        )

    def test_config_architectures_and_sentence_transformers_files_declare_the_task(self):
        for architecture in ("GPT2LMHeadModel", "T5ForConditionalGeneration", "BertForMaskedLM"):
            with self.subTest(architecture=architecture):
                folder = self._package("model.safetensors", config={"architectures": [architecture]})
                self.assertEqual(self._resolve(folder), "transformers")
        embedding = self._package(
            "model.safetensors", "modules.json", config={"architectures": ["BertModel"]}
        )
        self.assertEqual(self._resolve(embedding), "pytorch")

    def test_annotation_publishes_the_resolution_for_every_entry(self):
        chat = self.root / "chat.gguf"
        _gguf(chat, general__architecture="llama", tokenizer__ggml__model="gpt2")
        mystery = self.root / "mystery.gguf"
        _gguf(mystery, general__architecture="zimage")
        entries = [
            {"path": str(chat), "format": "gguf"},
            {"path": str(mystery), "format": "gguf"},
            {"model_id": "no-path"},
        ]
        annotate_required_engines(entries, model_root=self.root)
        self.assertEqual(entries[0]["required_engine_id"], "llama.cpp-cli")
        self.assertEqual(entries[0]["engine_resolution"]["status"], "resolved")
        self.assertEqual(entries[0]["engine_resolution"]["engine_id"], "llama.cpp-cli")
        self.assertIsNone(entries[1]["required_engine_id"])
        self.assertEqual(entries[1]["engine_resolution"]["reason_code"], "GGUF_ARCHITECTURE_UNRECOGNIZED")
        self.assertEqual(entries[2]["engine_resolution"]["reason_code"], "MODEL_PATH_UNAVAILABLE")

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
