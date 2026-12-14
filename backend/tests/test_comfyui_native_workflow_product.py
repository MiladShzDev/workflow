from __future__ import annotations

import hashlib
import unittest
from unittest.mock import patch

from agent.inference.comfyui_execution_api import ComfyUIExecutionArtifact
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductError,
    ComfyUINativeWorkflowProductService,
)


class FakeExecutionClient:
    def __init__(self, artifacts):
        self.artifacts = artifacts
        self.calls = []

    async def execute_prompt_graph(
        self, graph, *, task, output_node_ids, timeout_seconds,
        poll_interval_seconds=0.5,
    ):
        self.calls.append({
            "graph": graph,
            "task": task,
            "output_node_ids": output_node_ids,
            "timeout_seconds": timeout_seconds,
        })
        return self.artifacts

    async def close(self):
        self.closed = True


class ComfyUINativeWorkflowProductTests(unittest.IsolatedAsyncioTestCase):
    @staticmethod
    def _artifact(kind="image", node_id="9"):
        data = b"bounded-native-output-bytes"
        media_type = "image/png" if kind == "image" else "video/mp4"
        return ComfyUIExecutionArtifact(
            node_id=node_id,
            kind=kind,
            filename="result.png" if kind == "image" else "result.mp4",
            media_type=media_type,
            data=data,
            sha256=hashlib.sha256(data).hexdigest(),
        )

    @staticmethod
    def _graph():
        return {
            "1": {
                "class_type": "Community.CustomModelLoader",
                "inputs": {"model_name": "user-selected-model.safetensors"},
            },
            "9": {
                "class_type": "Community.CustomImageOrVideoSave",
                "inputs": {"source": ["1", 0]},
            },
        }

    async def test_native_graph_executes_without_template_or_node_catalog(self):
        client = FakeExecutionClient((self._artifact(),))
        service = ComfyUINativeWorkflowProductService(execution_client=client)

        result = await service.execute(
            graph=self._graph(),
            task="image",
            output_node_ids=("9",),
            timeout_seconds=30,
        )

        self.assertEqual(result.task, "image")
        self.assertEqual(len(result.graph_fingerprint), 64)
        self.assertEqual(result.artifacts[0].node_id, "9")
        self.assertEqual(client.calls[0]["graph"], self._graph())
        self.assertEqual(client.calls[0]["task"], "image")

    async def test_video_graph_returns_decoded_contract_metadata(self):
        client = FakeExecutionClient((self._artifact(kind="video"),))
        service = ComfyUINativeWorkflowProductService(execution_client=client)
        metadata = {
            "container": "mp4",
            "media_type": "video/mp4",
            "extension": ".mp4",
            "codec": "avc1",
            "width": 640,
            "height": 480,
            "frame_count": 24,
            "fps": 24.0,
            "duration_seconds": 1.0,
            "inspection_level": "container_and_timing",
            "frame_decode_status": "unavailable_no_approved_video_decoder",
        }

        with patch(
            "agent.inference.comfyui_native_workflow_product.inspect_video_output",
            return_value=metadata,
        ):
            result = await service.execute(
                graph=self._graph(),
                task="video",
                output_node_ids=("9",),
                timeout_seconds=30,
            )

        self.assertEqual(len(result.video_output_inspections), 1)
        self.assertEqual(result.video_output_inspections[0].media_type, "video/mp4")

    async def test_output_must_belong_to_declared_node_and_task(self):
        client = FakeExecutionClient((self._artifact(node_id="8"),))
        service = ComfyUINativeWorkflowProductService(execution_client=client)

        with self.assertRaisesRegex(
            ComfyUINativeWorkflowProductError,
            "COMFYUI_NATIVE_WORKFLOW_OUTPUT_INVALID",
        ):
            await service.execute(
                graph=self._graph(),
                task="image",
                output_node_ids=("9",),
                timeout_seconds=30,
            )

    async def test_task_and_graph_bounds_are_enforced_before_dispatch(self):
        client = FakeExecutionClient((self._artifact(),))
        service = ComfyUINativeWorkflowProductService(execution_client=client)

        with self.assertRaises(ComfyUINativeWorkflowProductError):
            await service.execute(
                graph=self._graph(),
                task="audio",
                output_node_ids=("9",),
                timeout_seconds=30,
            )
        self.assertEqual(client.calls, [])

    async def test_close_delegates_to_execution_client(self):
        client = FakeExecutionClient(())
        service = ComfyUINativeWorkflowProductService(execution_client=client)
        await service.close()
        self.assertTrue(client.closed)


if __name__ == "__main__":
    unittest.main()
