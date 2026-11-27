import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from agent.inference.ray_runtime_adapter import (
    RayManagedInferenceAdapter,
    RayRuntimeError,
)


class RayManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def test_support_is_limited_to_torchscript_embeddings(self):
        adapter = RayManagedInferenceAdapter()
        self.assertTrue(adapter.supports(model_format="pytorch", task="embeddings"))
        self.assertFalse(adapter.supports(model_format="pytorch", task="text_generation"))
        self.assertFalse(adapter.supports(model_format="safetensors", task="embeddings"))

    def test_fixed_actor_entrypoint_does_not_accept_user_worker_code(self):
        script = RayManagedInferenceAdapter._EMBED_SCRIPT
        self.assertIn("class MyAgentEmbeddingActor", script)
        self.assertIn("ray.remote(MyAgentEmbeddingActor)", script)
        self.assertIn("address='local'", script)
        self.assertIn("_node_ip_address='127.0.0.1'", script)
        self.assertIn("max_restarts=0,max_task_retries=0", script)
        self.assertNotIn("runtime_env", script)
        self.assertNotIn("sys.path", script)

    def test_model_preflight_accepts_only_bounded_torchscript_layout(self):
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
            model, config, tokenizer = RayManagedInferenceAdapter._model_artifacts(root)
            self.assertEqual(model.name, "model.pt")
            self.assertEqual(config.name, "config.json")
            self.assertEqual(tokenizer.name, "tokenizer.json")

    def test_model_preflight_rejects_symlinked_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "target"
            (target / "model").mkdir(parents=True)
            alias = Path(temporary) / "alias"
            alias.symlink_to(target, target_is_directory=True)
            with self.assertRaises(RayRuntimeError):
                RayManagedInferenceAdapter._model_artifacts(alias / "model")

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
                RayRuntimeError, "ray_model_artifacts_invalid"
            ):
                RayManagedInferenceAdapter._model_artifacts(root)

    def test_model_preflight_rejects_symlink_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "model"
            root.mkdir()
            target = Path(temporary) / "target"
            target.write_text("not a model", encoding="utf-8")
            (root / "model.pt").symlink_to(target)
            (root / "config.json").write_text("{}", encoding="utf-8")
            (root / "tokenizer.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(RayRuntimeError):
                RayManagedInferenceAdapter._model_artifacts(root)

    async def test_generic_generation_fails_closed(self):
        with self.assertRaises(RayRuntimeError) as raised:
            await RayManagedInferenceAdapter().generate(
                executable=Path("/venv/bin/python"),
                model_path=Path("/approved/model"),
                prompt="hello",
                options={},
            )
        self.assertEqual(raised.exception.code, "TASK_UNSUPPORTED")

    async def test_embedding_rejects_unbounded_or_empty_text_before_runtime_access(self):
        adapter = RayManagedInferenceAdapter()
        with self.assertRaises(RayRuntimeError):
            await adapter.embed_text(
                executable=Path("/not-used"),
                model_path=Path("/not-used"),
                text="  ",
            )
        with self.assertRaises(RayRuntimeError):
            await adapter.embed_text(
                executable=Path("/not-used"),
                model_path=Path("/not-used"),
                text="x" * (adapter._MAX_PROMPT_CHARS + 1),
            )
