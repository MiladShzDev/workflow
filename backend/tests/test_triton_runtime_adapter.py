import tempfile
import unittest
from pathlib import Path

from agent.inference.runtime_inference_adapters import (
    ManagedRuntimeInferenceAdapterRegistry,
)
from agent.inference.triton_runtime_adapter import (
    TritonManagedInferenceAdapter,
    TritonRuntimeError,
)


class TritonManagedInferenceAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.adapter = TritonManagedInferenceAdapter()

    def test_supports_only_onnx_embeddings_on_linux_cpu(self):
        self.assertTrue(self.adapter.supports(model_format="onnx", task="embeddings"))
        self.assertFalse(self.adapter.supports(model_format="pytorch", task="embeddings"))
        self.assertFalse(self.adapter.supports(model_format="onnx", task="text_generation"))
        registry = ManagedRuntimeInferenceAdapterRegistry()
        registry.register(self.adapter)
        self.assertIs(
            registry.resolve_for_host(
                "triton-inference-server", model_format="onnx", task="embeddings",
                os_name="linux", architecture="x86_64", abi="generic", backend="cpu",
            ),
            self.adapter,
        )
        self.assertIsNone(
            registry.resolve_for_host(
                "triton-inference-server", model_format="onnx", task="embeddings",
                os_name="darwin", architecture="arm64", abi="macos-arm64", backend="cpu",
            )
        )

    async def test_health_check_requires_managed_server_and_onnx_backend(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            binary = root / "bin" / "tritonserver"
            backend = root / "backends" / "onnxruntime" / "libtriton_onnxruntime.so"
            binary.parent.mkdir(parents=True)
            backend.parent.mkdir(parents=True)
            binary.write_bytes(b"server")
            binary.chmod(0o755)
            backend.write_bytes(b"backend")
            with (
                patch(
                    "agent.inference.triton_runtime_adapter.platform.system",
                    return_value="Linux",
                ),
                patch(
                    "agent.inference.triton_runtime_adapter.platform.machine",
                    return_value="x86_64",
                ),
            ):
                health = await self.adapter.health_check(executable=binary)
            self.assertTrue(health.healthy)
            self.assertTrue(health.ready)
            self.assertEqual(health.reason_code, "TRITON_ONNX_CPU_BACKEND_AVAILABLE")

            backend.unlink()
            with (
                patch(
                    "agent.inference.triton_runtime_adapter.platform.system",
                    return_value="Linux",
                ),
                patch(
                    "agent.inference.triton_runtime_adapter.platform.machine",
                    return_value="x86_64",
                ),
            ):
                unavailable = await self.adapter.health_check(executable=binary)
            self.assertFalse(unavailable.ready)

    def test_model_requires_one_local_onnx_graph(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            graph = root / "model.onnx"
            graph.write_bytes(b"onnx-placeholder")
            self.assertEqual(self.adapter._model_file(root), graph.resolve())
            self.assertEqual(self.adapter._model_file(graph), graph.resolve())
            (root / "extra.py").write_text("not admitted", encoding="utf-8")
            self.assertEqual(self.adapter._model_file(graph), graph.resolve())
            alternate = root / "encoder-export.onnx"
            alternate.write_bytes(b"onnx-placeholder")
            self.assertEqual(self.adapter._model_file(alternate), alternate.resolve())
            with self.assertRaises(TritonRuntimeError):
                self.adapter._model_file(root)

    def test_model_symlinks_and_non_onnx_layout_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            graph = root / "model.onnx"
            graph.write_bytes(b"onnx-placeholder")
            link = root / "link"
            link.symlink_to(graph)
            with self.assertRaises(TritonRuntimeError):
                self.adapter._model_file(link)
            other = root / "other"
            other.mkdir()
            (other / "model.onnx").write_bytes(b"onnx-placeholder")
            (other / "config.pbtxt").write_text("backend: \"python\"", encoding="utf-8")
            with self.assertRaises(TritonRuntimeError):
                self.adapter._model_file(other)

    def test_model_rejects_symlinked_parent_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            target.mkdir()
            (target / "model.onnx").write_bytes(b"onnx-placeholder")
            linked = root / "linked"
            linked.symlink_to(target, target_is_directory=True)
            with self.assertRaises(TritonRuntimeError):
                self.adapter._model_file(linked / "model.onnx")

    def test_token_inputs_are_bounded_and_deterministic(self):
        ids, mask = self.adapter._tokens([101, 10, 102], [1, 1, 0])
        self.assertEqual(ids, [101, 10, 102])
        self.assertEqual(mask, [1, 1, 0])
        self.assertEqual(self.adapter._tokens([1], None), ([1], [1]))
        for ids_value, mask_value in (
            ([], None), ([True], None), ([1.5], None),
            ([1], [0]), ([1, 2], [1]), ([1], [1, 2]),
        ):
            with self.subTest(ids=ids_value, mask=mask_value), self.assertRaises(TritonRuntimeError):
                self.adapter._tokens(ids_value, mask_value)

    def test_model_config_accepts_only_onnx_bert_encoder_contract(self):
        config = {
            "name": "encoder",
            "platform": "onnxruntime_onnx",
            "max_batch_size": 0,
            "input": [
                {"name": "input_ids", "data_type": "TYPE_INT64", "dims": [-1, -1]},
                {"name": "attention_mask", "data_type": "TYPE_INT64", "dims": [-1, -1]},
            ],
            "output": [
                {"name": "last_hidden_state", "data_type": "TYPE_FP32", "dims": [-1, -1, 768]}
            ],
        }
        self.adapter._validate_model_config(config)
        invalid = (
            {**config, "platform": "python"},
            {**config, "max_batch_size": 8},
            {**config, "input": config["input"] + [{"name": "extra", "data_type": "TYPE_INT64", "dims": [-1, -1]}]},
            {**config, "output": [{"name": "scores", "data_type": "TYPE_FP32", "dims": [-1, 768]}]},
        )
        for candidate in invalid:
            with self.subTest(candidate=candidate), self.assertRaises(TritonRuntimeError):
                self.adapter._validate_model_config(candidate)

    def test_pooling_uses_attention_mask_and_rejects_invalid_values(self):
        response = {
            "outputs": [{
                "name": "last_hidden_state",
                "datatype": "FP32",
                "shape": [1, 3, 2],
                "data": [1.0, 3.0, 5.0, 7.0, 100.0, 100.0],
            }]
        }
        self.assertEqual(
            self.adapter._pool_response(
                response, sequence_length=3, attention_mask=[1, 1, 0]
            ),
            [3.0, 5.0],
        )
        invalid = {
            "outputs": [{
                "name": "last_hidden_state", "datatype": "FP32",
                "shape": [1, 3, 2], "data": [1.0, 2.0, 3.0, 4.0, float("nan"), 6.0],
            }]
        }
        with self.assertRaises(TritonRuntimeError):
            self.adapter._pool_response(
                invalid, sequence_length=3, attention_mask=[1, 1, 1]
            )

    async def test_generic_generation_fails_closed(self):
        with self.assertRaises(TritonRuntimeError) as raised:
            await self.adapter.generate(
                executable=Path("/unused"), model_path=Path("/unused"),
                prompt="not supported", options={},
            )
        self.assertEqual(raised.exception.code, "TASK_UNSUPPORTED")


if __name__ == "__main__":
    unittest.main()
