from __future__ import annotations

import asyncio
import json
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

    def test_native_user_graph_validation_is_catalog_neutral_and_bounded(self):
        graph = {
            "1": {
                "class_type": "ThirdParty.CustomImageNode",
                "inputs": {"prompt": "a test", "seed": 7},
            },
            "9": {"class_type": "SaveImage", "inputs": {"images": ["1", 0]}},
        }
        normalized = ComfyUIExecutionApiClient._validate_prompt_graph(
            graph, ("9",), "image"
        )
        self.assertEqual(normalized, graph)
        with self.assertRaisesRegex(
            ComfyUIExecutionError, "COMFYUI_EXECUTION_OUTPUT_NODE_MISSING"
        ):
            ComfyUIExecutionApiClient._validate_prompt_graph(
                graph, ("missing",), "image"
            )
        with self.assertRaises(ComfyUIExecutionError):
            ComfyUIExecutionApiClient._validate_prompt_graph(
                {"1": {"class_type": "", "inputs": {}}}, ("1",), "image"
            )
        with self.assertRaises(ComfyUIExecutionError):
            ComfyUIExecutionApiClient._validate_prompt_graph(
                {"1": {"class_type": "SaveImage", "inputs": {}}},
                (["1"],), "image"
            )

    async def test_execute_accepts_native_user_graph(self):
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
                    return {"prompt_id": "native-123", "node_errors": {}}
                return {
                    "native-123": {
                        "status": {"completed": True, "status_str": "success"},
                        "outputs": {
                            "9": {"images": [{
                                "filename": "native.png",
                                "subfolder": "",
                                "type": "output",
                            }]}
                        },
                    }
                }

            async def _download_output(self, *, filename, subfolder, expected_kind):
                self.assertion = (filename, subfolder, expected_kind)
                return ("image/png", b"\\x89PNG\\r\\n\\x1a\\n" + b"x" * 16)

        client = FakeClient()
        graph = {
            "1": {
                "class_type": "Community.CustomImageNode",
                "inputs": {"prompt": "native workflow"},
            },
            "9": {"class_type": "SaveImage", "inputs": {"images": ["1", 0]}},
        }
        artifacts = await client.execute_prompt_graph(
            graph, task="image", output_node_ids=("9",),
            timeout_seconds=5, poll_interval_seconds=0.1,
        )
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].kind, "image")
        self.assertEqual(client.assertion, ("native.png", "", "image"))
        self.assertEqual(client.calls[0][2]["prompt"], graph)
        await client.close()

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

    def test_managed_process_callback_keeps_legacy_composition_alias(self):
        def callback():
            return True

        client = ComfyUIExecutionApiClient(
            "http://127.0.0.1:8188",
            owned_process_check=callback,
            execution_lease=asyncio.Lock(),
        )
        self.assertIs(client._owned_process_check, callback)
        self.assertIs(client._process_binding_check, callback)
        self.assertTrue(client._legacy_owned_process_check)

    def test_user_owned_process_binding_callback_is_supported(self):
        client = ComfyUIExecutionApiClient(
            "http://127.0.0.1:8188",
            process_binding_check=lambda: False,
            execution_lease=asyncio.Lock(),
        )
        with self.assertRaisesRegex(
            ComfyUIExecutionError, "COMFYUI_PROCESS_BINDING_NOT_VERIFIED"
        ):
            client._assert_process_binding()

    def test_user_owned_process_binding_callback_accepts_verified_binding(self):
        client = ComfyUIExecutionApiClient(
            "http://127.0.0.1:8188",
            process_binding_check=lambda: True,
            execution_lease=asyncio.Lock(),
        )
        client._assert_process_binding()
        self.assertFalse(client._closed)

    def test_exactly_one_process_binding_callback_is_required(self):
        with self.assertRaisesRegex(
            TypeError, "exactly_one_comfyui_process_binding_check_required"
        ):
            ComfyUIExecutionApiClient(
                "http://127.0.0.1:8188",
                execution_lease=asyncio.Lock(),
            )
        with self.assertRaisesRegex(
            TypeError, "exactly_one_comfyui_process_binding_check_required"
        ):
            ComfyUIExecutionApiClient(
                "http://127.0.0.1:8188",
                owned_process_check=lambda: True,
                process_binding_check=lambda: True,
                execution_lease=asyncio.Lock(),
            )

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

    async def test_cancel_prompt_deletes_pending_and_interrupts_exact_job(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    process_binding_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )
                self.commands = []
                self.queue_reads = 0

            async def _post_command(self, path, *, payload):
                self.commands.append((path, payload))

            async def _request_json(self, method, path, *, payload=None):
                self.queue_reads += 1
                if self.queue_reads == 1:
                    return {
                        "queue_running": [],
                        "queue_pending": [[1, "job-123", {}, {}, []]],
                    }
                return {"queue_running": [], "queue_pending": []}

        client = FakeClient()
        self.assertTrue(await client.cancel_prompt("job-123"))
        self.assertEqual(
            client.commands,
            [
                ("/queue", {"delete": ["job-123"]}),
                ("/interrupt", {"prompt_id": "job-123"}),
            ],
        )
        self.assertEqual(client.queue_reads, 2)
        await client.close()

    async def test_cancel_prompt_fails_closed_for_malformed_queue_state(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    process_binding_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )

            async def _post_command(self, path, *, payload):
                return None

            async def _request_json(self, method, path, *, payload=None):
                return {"queue_running": [["malformed"]], "queue_pending": []}

        client = FakeClient()
        with self.assertRaisesRegex(
            ComfyUIExecutionError,
            "COMFYUI_EXECUTION_CANCELLATION_STATE_INVALID",
        ):
            await client.cancel_prompt("job-123")
        await client.close()

    async def test_cancel_prompt_times_out_while_job_remains_queued(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    process_binding_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )
                self.commands = []

            async def _post_command(self, path, *, payload):
                self.commands.append((path, payload))

            async def _request_json(self, method, path, *, payload=None):
                return {
                    "queue_running": [],
                    "queue_pending": [[1, "job-still-running", {}, {}, []]],
                }

        client = FakeClient()
        with self.assertRaisesRegex(
            ComfyUIExecutionError,
            "COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED",
        ):
            await client.cancel_prompt(
                "job-still-running",
                timeout_seconds=0.1,
                poll_interval_seconds=0.05,
            )
        self.assertEqual(
            client.commands,
            [
                ("/queue", {"delete": ["job-still-running"]}),
                ("/interrupt", {"prompt_id": "job-still-running"}),
            ],
        )
        await client.close()

    async def test_cancelled_execution_targets_only_its_submitted_prompt(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    process_binding_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )
                self.submitted = asyncio.Event()
                self.commands = []

            async def _request_json(self, method, path, *, payload=None):
                if path == "/prompt":
                    self.submitted.set()
                    return {"prompt_id": "job-456", "node_errors": {}}
                if path.startswith("/history/"):
                    await asyncio.Event().wait()
                if path == "/queue":
                    return {"queue_running": [], "queue_pending": []}
                raise AssertionError((method, path))

            async def _post_command(self, path, *, payload):
                self.commands.append((path, payload))

        client = FakeClient()
        task = asyncio.create_task(client.execute_prompt_graph(
            {
                "1": {"class_type": "LoadImage", "inputs": {}},
                "9": {"class_type": "SaveImage", "inputs": {"images": ["1", 0]}},
            },
            task="image",
            output_node_ids=("9",),
            timeout_seconds=5,
            poll_interval_seconds=0.1,
        ))
        await asyncio.wait_for(client.submitted.wait(), timeout=1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(
            client.commands,
            [
                ("/queue", {"delete": ["job-456"]}),
                ("/interrupt", {"prompt_id": "job-456"}),
            ],
        )
        await client.close()

    async def test_unconfirmed_cancel_quarantines_client_from_future_submissions(self):
        class FakeClient(ComfyUIExecutionApiClient):
            def __init__(self):
                super().__init__(
                    "http://127.0.0.1:8188",
                    process_binding_check=lambda: True,
                    execution_lease=asyncio.Lock(),
                )
                self.submitted = asyncio.Event()

            async def _request_json(self, method, path, *, payload=None):
                if path == "/prompt":
                    self.submitted.set()
                    return {"prompt_id": "job-quarantine", "node_errors": {}}
                if path.startswith("/history/"):
                    await asyncio.Event().wait()
                raise AssertionError((method, path))

            async def _post_command(self, path, *, payload):
                raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_UNAVAILABLE")

        client = FakeClient()
        task = asyncio.create_task(client.execute_prompt_graph(
            {
                "1": {"class_type": "LoadImage", "inputs": {}},
                "9": {"class_type": "SaveImage", "inputs": {"images": ["1", 0]}},
            },
            task="image",
            output_node_ids=("9",),
            timeout_seconds=5,
            poll_interval_seconds=0.1,
        ))
        await asyncio.wait_for(client.submitted.wait(), timeout=1)
        task.cancel()
        with self.assertRaisesRegex(
            ComfyUIExecutionError,
            "COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED",
        ):
            await task
        with self.assertRaisesRegex(
            ComfyUIExecutionError,
            "COMFYUI_EXECUTION_CLIENT_QUARANTINED",
        ):
            client._assert_process_binding()
        await client.close()

    async def test_post_command_accepts_empty_comfyui_success_response(self):
        import httpx

        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, content=b"")

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as http_client:
            client = ComfyUIExecutionApiClient(
                "http://127.0.0.1:8188",
                process_binding_check=lambda: True,
                execution_lease=asyncio.Lock(),
                client=http_client,
            )
            await client._post_command(
                "/interrupt", payload={"prompt_id": "job-789"},
            )
            self.assertEqual(len(requests), 1)
            self.assertEqual(requests[0].method, "POST")
            self.assertEqual(requests[0].url.path, "/interrupt")
            self.assertEqual(
                json.loads(requests[0].content),
                {"prompt_id": "job-789"},
            )
            await client.close()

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
