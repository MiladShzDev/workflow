import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from agent.inference.bentoml_runtime_adapter import (
    BentoMLManagedInferenceAdapter,
    BentoMLRuntimeError,
)


class BentoMLManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def test_support_is_limited_to_torchscript_embeddings(self):
        adapter = BentoMLManagedInferenceAdapter()
        self.assertTrue(adapter.supports(model_format="pytorch", task="embeddings"))
        self.assertFalse(adapter.supports(model_format="pytorch", task="text_generation"))
        self.assertFalse(adapter.supports(model_format="onnx", task="embeddings"))

    def test_service_source_is_fixed_and_does_not_import_user_service(self):
        source = BentoMLManagedInferenceAdapter._SERVICE_SOURCE
        self.assertIn("@bentoml.service", source)
        self.assertIn("class MyAgentEmbeddingService", source)
        self.assertIn("@bentoml.api", source)
        self.assertIn("torch.jit.load", source)
        self.assertNotIn("importlib", source)
        self.assertNotIn("exec(", source)
        self.assertNotIn("__import__", source)
        self.assertNotIn("trust_remote_code", source)

    def test_model_preflight_accepts_bounded_torchscript_layout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "model"
            root.mkdir()
            with zipfile.ZipFile(root / "model.pt", "w") as archive:
                archive.writestr("model/data.pkl", b"p" * 64)
                archive.writestr("model/constants.pkl", b"c" * 16)
                archive.writestr("model/code/__torch__.py", b"class Model: pass")
            (root / "config.json").write_text(
                json.dumps({"max_position_embeddings": 128, "hidden_size": 16}),
                encoding="utf-8",
            )
            (root / "tokenizer.json").write_text(
                json.dumps({"version": "1.0", "model": {"type": "WordPiece"}}),
                encoding="utf-8",
            )
            model, config, tokenizer = BentoMLManagedInferenceAdapter._model_artifacts(root)
            self.assertEqual(model.name, "model.pt")
            self.assertEqual(config.name, "config.json")
            self.assertEqual(tokenizer.name, "tokenizer.json")

    def test_model_preflight_rejects_symlinked_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "target"
            (target / "model").mkdir(parents=True)
            alias = Path(temporary) / "alias"
            alias.symlink_to(target, target_is_directory=True)
            with self.assertRaises(BentoMLRuntimeError):
                BentoMLManagedInferenceAdapter._model_artifacts(alias / "model")

    def test_model_preflight_rejects_non_object_json_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "model"
            root.mkdir()
            with zipfile.ZipFile(root / "model.pt", "w") as archive:
                archive.writestr("model/data.pkl", b"p" * 64)
                archive.writestr("model/constants.pkl", b"c" * 16)
                archive.writestr("model/code/__torch__.py", b"class Model: pass")
            (root / "config.json").write_text("[]", encoding="utf-8")
            (root / "tokenizer.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(
                BentoMLRuntimeError, "bentoml_model_artifacts_invalid"
            ):
                BentoMLManagedInferenceAdapter._model_artifacts(root)

    def test_model_preflight_rejects_symlink_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "model"
            root.mkdir()
            target = Path(temporary) / "target"
            target.write_text("not a model", encoding="utf-8")
            (root / "model.pt").symlink_to(target)
            (root / "config.json").write_text("{}", encoding="utf-8")
            (root / "tokenizer.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(BentoMLRuntimeError):
                BentoMLManagedInferenceAdapter._model_artifacts(root)

    async def test_generic_generation_fails_closed(self):
        with self.assertRaises(BentoMLRuntimeError) as raised:
            await BentoMLManagedInferenceAdapter().generate(
                executable=Path("/venv/bin/python"),
                model_path=Path("/approved/model"),
                prompt="hello",
                options={},
            )
        self.assertEqual(raised.exception.code, "TASK_UNSUPPORTED")

    async def test_embedding_rejects_empty_text_before_runtime_access(self):
        with self.assertRaises(BentoMLRuntimeError):
            await BentoMLManagedInferenceAdapter().embed_text(
                executable=Path("/not-used"),
                model_path=Path("/not-used"),
                text=" ",
            )
