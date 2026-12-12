from __future__ import annotations

import asyncio
import unittest

from agent.inference.comfyui_execution_api import (
    ComfyUIExecutionApiClient,
    ComfyUIExecutionError,
)
from agent.inference.comfyui_workflow_compiler import (
    ComfyUIOutputLink,
    CompiledComfyUIWorkflow,
)


class ComfyUIExecutionApiTests(unittest.IsolatedAsyncioTestCase):
    def _workflow(self):
        return CompiledComfyUIWorkflow(
            workflow_id="test.image.v1",
            task="image",
            fingerprint="a" * 64,
            package_fingerprints=("b" * 64,),
            output_node_ids=("9",),
            managed_reference_fingerprint=None,
            _nodes=(
                ("1", "CheckpointLoaderSimple", (("ckpt_name", "model.safetensors"),)),
                ("9", "SaveImage", (("images", ComfyUIOutputLink("1", 0)),)),
            ),
        )

    def test_remote_and_non_loopback_endpoints_are_rejected(self):
        for endpoint in (
            "https://127.0.0.1:8188",
            "http://192.0.2.1:8188",
            "http://localhost:8188",
            "http://127.0.0.1:8188/path",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                ComfyUIExecutionApiClient(
                    endpoint,
                    owned_process_check=lambda: True,
                    execution_lease=asyncio.Lock()
                )

    def test_process_ownership_is_required_before_execution(self):
        client = ComfyUIExecutionApiClient(
            "http://127.0.0.1:8188",
            owned_process_check=lambda: False,
            execution_lease=asyncio.Lock(),
        )
        with self.assertRaisesRegex(
            ComfyUIExecutionError, "COMFYUI_OWNED_PROCESS_NOT_VERIFIED"
        ):
            client._assert_owned_process()

    def test_output_paths_reject_traversal_and_absolute_paths(self):
        invalid = (
            ("../escape.png", "", "image"),
            ("safe.png", "../escape", "image"),
            ("safe.png", "/absolute", "image"),
            ("safe.png", "a\\b", "image"),
        )
        for filename, subfolder, kind in invalid:
            with (
                self.subTest(filename=filename, subfolder=subfolder),
                self.assertRaises(ComfyUIExecutionError),
            ):
                    ComfyUIExecutionApiClient._collect_output_references(
                        {
                            "status": {"completed": True, "status_str": "success"},
                            "outputs": {
                                "9": {
                                    "images": [{
                                        "filename": filename,
                                        "subfolder": subfolder,
                                        "type": "output",
                                    }]
                                }
                            },
                        },
                        ("9",),
                    )

    def test_history_must_be_successful_and_output_node_bound(self):
        record = {
            "status": {"completed": True, "status_str": "success"},
            "outputs": {
                "8": {"images": [{
                    "filename": "result.png", "subfolder": "", "type": "output"
                }]}
            },
        }
        with self.assertRaises(ComfyUIExecutionError):
            ComfyUIExecutionApiClient._collect_output_references(record, ("9",))
        record["status"]["status_str"] = "error"
        with self.assertRaisesRegex(
            ComfyUIExecutionError, "COMFYUI_EXECUTION_WORKFLOW_FAILED"
        ):
            ComfyUIExecutionApiClient._collect_output_references(record, ("9",))

    def test_media_signature_and_task_kind_are_checked(self):
        ComfyUIExecutionApiClient._validate_media(
            b"\x89PNG\r\n\x1a\n" + b"x" * 16,
            "image/png",
            "image",
        )
        with self.assertRaises(ComfyUIExecutionError):
            ComfyUIExecutionApiClient._validate_media(
                b"not-a-video" + b"x" * 16, "video/mp4", "video"
            )
        with self.assertRaises(ComfyUIExecutionError):
            ComfyUIExecutionApiClient._validate_media(
                b"\x89PNG\r\n\x1a\n" + b"x" * 16,
                "image/png",
                "video",
            )

    async def test_execute_submits_only_compiled_prompt_and_fetches_output(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    owned_process_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )
                self.calls = []

            async def _request_json(self, method, path, *, payload=None):
                self.calls.append((method, path, payload))
                if path == "/prompt":
                    return {"prompt_id": "prompt-123", "node_errors": {}}
                return {
                    "prompt-123": {
                        "status": {"completed": True, "status_str": "success"},
                        "outputs": {
                            "9": {"images": [{
                                "filename": "result.png",
                                "subfolder": "",
                                "type": "output",
                            }]}
                        },
                    }
                }

            async def _download_output(self, *, filename, subfolder, expected_kind):
                self.assertion = (filename, subfolder, expected_kind)
                return (
                    "image/png",
                    b"\x89PNG\r\n\x1a\n" + b"x" * 16,
                )

        client = FakeClient()
        artifacts = await client.execute(
            self._workflow(), timeout_seconds=5, poll_interval_seconds=0.1
        )
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].kind, "image")
        self.assertEqual(client.assertion, ("result.png", "", "image"))
        self.assertEqual(client.calls[0][0:2], ("POST", "/prompt"))
        self.assertIn("prompt", client.calls[0][2])
        await client.close()


if __name__ == "__main__":
    unittest.main()
