from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from agent.inference.chat_asset_manager import ChatAssetError
from agent.inference.chat_video_asset_manager import ChatVideoAssetError
from agent.inference.comfyui_execution_api import ComfyUIExecutionArtifact
from agent.inference.comfyui_native_workflow_product import (
    ComfyUINativeWorkflowProductService,
)
from api.comfyui_native_workflow_product import (
    MAX_NATIVE_WORKFLOW_REQUEST_BYTES,
    _read_native_workflow_payload,
    execute_native_workflow,
    router,
)
from api.local_client_auth import require_local_desktop_client


class FakeExecutionClient:
    def __init__(self, artifact):
        self.artifact = artifact
        self.calls = []
        self.close_calls = 0

    async def execute_prompt_graph(
        self,
        graph,
        *,
        task,
        output_node_ids,
        timeout_seconds,
        poll_interval_seconds=0.5,
    ):
        self.calls.append((graph, task, output_node_ids, timeout_seconds))
        return (self.artifact,)

    async def close(self):
        self.close_calls += 1


class FakeImageAssetManager:
    def __init__(self):
        self.assets = []
        self.deleted = []
        self.calls = 0
        self.fail_on_call = None

    def create_transient(self, data, media_type, **kwargs):
        self.calls += 1
        if self.calls == self.fail_on_call:
            raise ChatAssetError("transient_asset_entry_quota_exceeded")
        item = {
            "asset_id": "ast_test" if self.calls == 1 else f"ast_test_{self.calls}",
            "media_type": media_type,
            "size_bytes": len(data),
            "request_id": kwargs["request_id"],
            "conversation_id": kwargs["conversation_id"],
        }
        self.assets.append(item)
        return item

    def delete_transient(self, asset_id, *, request_id, conversation_id):
        self.deleted.append(asset_id)
        self.assets = [item for item in self.assets if item["asset_id"] != asset_id]
        return True


class FakeVideoAssetManager:
    MAX_ENTRIES = 8
    MAX_ASSET_BYTES = 256 * 1024 * 1024

    def __init__(self):
        self.assets = []
        self.deleted = []
        self.calls = 0
        self.fail_on_call = None

    def create_transient(self, data, media_type, **kwargs):
        self.calls += 1
        if self.calls == self.fail_on_call:
            raise ChatVideoAssetError("video_asset_entry_quota_exceeded")
        item = {
            "asset_id": "vid_test" if self.calls == 1 else f"vid_test_{self.calls}",
            "media_type": media_type,
            "size_bytes": len(data),
            **kwargs,
        }
        self.assets.append(item)
        return item

    def delete_transient(self, asset_id, *, request_id, conversation_id):
        self.deleted.append(asset_id)
        self.assets = [item for item in self.assets if item["asset_id"] != asset_id]
        return True


class ComfyUINativeWorkflowProductApiTests(unittest.TestCase):
    PNG = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/"
        "x8AAwMCAO+j1s8AAAAASUVORK5CYII="
    )

    @staticmethod
    def _graph():
        return {
            "1": {
                "class_type": "User.CustomLoader",
                "inputs": {"model": "selected-by-user.safetensors"},
            },
            "9": {
                "class_type": "User.SaveImage",
                "inputs": {"images": ["1", 0]},
            },
        }

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[require_local_desktop_client] = lambda: None
        self.client = TestClient(self.app)
        self.asset_manager = FakeImageAssetManager()
        artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="image",
            filename="result.png",
            media_type="image/png",
            data=self.PNG,
            sha256=hashlib.sha256(self.PNG).hexdigest(),
        )
        self.execution_client = FakeExecutionClient(artifact)
        self.app.state.comfyui_native_workflow_product_service = (
            ComfyUINativeWorkflowProductService(execution_client=self.execution_client)
        )

    def test_execute_rejects_declared_oversized_request_body(self):
        response = self.client.post(
            "/api/v1/comfyui-workflows/execute",
            content=b"x" * (MAX_NATIVE_WORKFLOW_REQUEST_BYTES + 1),
            headers={"content-type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_REQUEST_TOO_LARGE",
        )
        self.assertEqual(self.execution_client.calls, [])

    def test_execute_bounds_streamed_body_without_content_length(self):
        async def scenario():
            sent = False
            scope = {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/comfyui-workflows/execute",
                "headers": [(b"content-type", b"application/json")],
                "query_string": b"",
                "scheme": "http",
                "server": ("testserver", 80),
                "client": ("testclient", 12345),
                "app": self.app,
            }

            async def receive():
                nonlocal sent
                if not sent:
                    sent = True
                    return {
                        "type": "http.request",
                        "body": b"x" * (MAX_NATIVE_WORKFLOW_REQUEST_BYTES + 1),
                        "more_body": False,
                    }
                return {"type": "http.disconnect"}

            request = Request(scope, receive)
            with self.assertRaises(HTTPException) as raised:
                await _read_native_workflow_payload(request)
            self.assertEqual(raised.exception.status_code, 413)
            self.assertEqual(
                raised.exception.detail,
                {"code": "COMFYUI_NATIVE_WORKFLOW_REQUEST_TOO_LARGE"},
            )

        asyncio.run(scenario())

    def test_execute_rejects_duplicate_json_keys(self):
        body = (
            b'{"task":"image","task":"video","graph":{},'
            b'"output_node_ids":["9"],"request_id":"duplicate",'
            b'"conversation_id":"duplicate"}'
        )
        response = self.client.post(
            "/api/v1/comfyui-workflows/execute",
            content=body,
            headers={"content-type": "application/json"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_REQUEST_INVALID",
        )
        self.assertEqual(self.execution_client.calls, [])

    def test_execute_rejects_non_json_content_type(self):
        response = self.client.post(
            "/api/v1/comfyui-workflows/execute",
            content=b"{}",
            headers={"content-type": "text/plain"},
        )
        self.assertEqual(response.status_code, 415)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_JSON_REQUIRED",
        )

    def test_execute_registers_transient_image_asset_and_preserves_graph_identity(self):
        with patch(
            "api.comfyui_native_workflow_product._image_assets",
            return_value=self.asset_manager,
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/execute",
                json={
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-1",
                    "conversation_id": "conversation-1",
                    "timeout_seconds": 30,
                },
            )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "completed")
        self.assertEqual(len(body["workflow_fingerprint"]), 64)
        self.assertEqual(body["assets"][0]["output_node_id"], "9")
        self.assertEqual(body["assets"][0]["asset"]["asset_id"], "ast_test")
        self.assertEqual(self.execution_client.calls[0][0], self._graph())
        self.assertEqual(self.execution_client.calls[0][1], "image")
        progress = self.client.get(
            "/api/v1/comfyui-workflows/progress/request-1",
            params={"conversation_id": "conversation-1"},
        )
        self.assertEqual(progress.status_code, 200, progress.text)
        self.assertEqual(progress.json()["status"], "completed")
        self.assertEqual(progress.json()["stage"], "assets_registered")

    def test_partial_image_asset_registration_rolls_back_prior_assets(self):
        manager = FakeImageAssetManager()
        manager.fail_on_call = 2
        artifact = self.execution_client.artifact
        service = self.app.state.comfyui_native_workflow_product_service
        result = SimpleNamespace(
            task="image",
            artifacts=(artifact, artifact),
            graph_fingerprint="a" * 64,
        )
        with (
            patch.object(service, "execute", new=AsyncMock(return_value=result)),
            patch(
                "api.comfyui_native_workflow_product._image_assets",
                return_value=manager,
            ),
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/execute",
                json={
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-image-rollback",
                    "conversation_id": "conversation-image-rollback",
                },
            )

        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(manager.deleted, ["ast_test"])
        self.assertEqual(manager.assets, [])
        record = self.app.state.comfyui_native_workflow_progress[
            "request-image-rollback"
        ]
        self.assertEqual(record["status"], "failed")

    def test_partial_video_asset_registration_rolls_back_prior_assets(self):
        manager = FakeVideoAssetManager()
        manager.fail_on_call = 2
        video_bytes = bytes.fromhex("000000106674797069736f6d00000000")
        artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="video",
            filename="result.mp4",
            media_type="video/mp4",
            data=video_bytes,
            sha256=hashlib.sha256(video_bytes).hexdigest(),
        )
        inspection = SimpleNamespace(
            width=1280,
            height=720,
            fps=24,
            frame_count=24,
            duration_seconds=1,
        )
        result = SimpleNamespace(
            task="video",
            artifacts=(artifact, artifact),
            video_output_inspections=(inspection, inspection),
            graph_fingerprint="b" * 64,
        )
        service = self.app.state.comfyui_native_workflow_product_service
        with (
            patch.object(service, "execute", new=AsyncMock(return_value=result)),
            patch(
                "api.comfyui_native_workflow_product._video_assets",
                return_value=manager,
            ),
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/execute",
                json={
                    "task": "video",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-video-rollback",
                    "conversation_id": "conversation-video-rollback",
                },
            )

        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(manager.deleted, ["vid_test"])
        self.assertEqual(manager.assets, [])
        record = self.app.state.comfyui_native_workflow_progress[
            "request-video-rollback"
        ]
        self.assertEqual(record["status"], "failed")

    def test_completed_request_replays_cached_assets_without_reexecution(self):
        payload = {
            "task": "image",
            "graph": self._graph(),
            "output_node_ids": ["9"],
            "request_id": "request-idempotent",
            "conversation_id": "conversation-idempotent",
            "timeout_seconds": 30,
        }
        with patch(
            "api.comfyui_native_workflow_product._image_assets",
            return_value=self.asset_manager,
        ):
            first = self.client.post("/api/v1/comfyui-workflows/execute", json=payload)
            replay = self.client.post("/api/v1/comfyui-workflows/execute", json=payload)

        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(replay.status_code, 200, replay.text)
        self.assertEqual(replay.json(), first.json())
        self.assertEqual(len(self.execution_client.calls), 1)
        self.assertEqual(len(self.asset_manager.assets), 1)

    def test_expired_replay_window_never_returns_stale_asset_references(self):
        payload = {
            "task": "image",
            "graph": self._graph(),
            "output_node_ids": ["9"],
            "request_id": "request-expired-replay",
            "conversation_id": "conversation-expired-replay",
            "timeout_seconds": 30,
        }
        with patch(
            "api.comfyui_native_workflow_product._image_assets",
            return_value=self.asset_manager,
        ):
            first = self.client.post("/api/v1/comfyui-workflows/execute", json=payload)
            self.app.state.comfyui_native_workflow_progress["request-expired-replay"][
                "response_expires_at"
            ] = 0
            retry = self.client.post("/api/v1/comfyui-workflows/execute", json=payload)

        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(retry.status_code, 409)
        self.assertEqual(
            retry.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_REQUEST_RESULT_EXPIRED",
        )
        self.assertEqual(len(self.execution_client.calls), 1)
        self.assertEqual(len(self.asset_manager.assets), 1)

    def test_request_id_cannot_be_reused_with_a_different_payload(self):
        payload = {
            "task": "image",
            "graph": self._graph(),
            "output_node_ids": ["9"],
            "request_id": "request-conflict",
            "conversation_id": "conversation-conflict",
            "timeout_seconds": 30,
        }
        with patch(
            "api.comfyui_native_workflow_product._image_assets",
            return_value=self.asset_manager,
        ):
            first = self.client.post("/api/v1/comfyui-workflows/execute", json=payload)
            changed_payload = {
                **payload,
                "graph": {
                    **self._graph(),
                    "9": {
                        "class_type": "User.SaveImage",
                        "inputs": {"images": ["1", 1]},
                    },
                },
            }
            conflict = self.client.post(
                "/api/v1/comfyui-workflows/execute",
                json=changed_payload,
            )

        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(
            conflict.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_REQUEST_ID_CONFLICT",
        )
        self.assertEqual(len(self.execution_client.calls), 1)
        self.assertEqual(len(self.asset_manager.assets), 1)

    def test_native_video_accepts_high_resolution_fractional_rate_output(self):
        video = bytes.fromhex("000000106674797069736f6d00000000")
        artifact = ComfyUIExecutionArtifact(
            node_id="9",
            kind="video",
            filename="result.mp4",
            media_type="video/mp4",
            data=video,
            sha256=hashlib.sha256(video).hexdigest(),
        )
        self.app.state.comfyui_native_workflow_product_service = (
            ComfyUINativeWorkflowProductService(
                execution_client=FakeExecutionClient(artifact)
            )
        )
        manager = FakeVideoAssetManager()
        inspection = {
            "container": "mp4",
            "media_type": "video/mp4",
            "extension": ".mp4",
            "codec": "avc1",
            "width": 3840,
            "height": 2160,
            "frame_count": 240,
            "fps": 23.976,
            "duration_seconds": 240 / 23.976,
            "inspection_level": "container_and_timing",
            "frame_decode_status": "unavailable_no_approved_video_decoder",
        }
        graph = {
            "1": {
                "class_type": "User.CustomLoader",
                "inputs": {"model": "selected-by-user.safetensors"},
            },
            "9": {
                "class_type": "User.SaveVideo",
                "inputs": {"images": ["1", 0]},
            },
        }
        with (
            patch(
                "agent.inference.comfyui_native_workflow_product.inspect_video_output",
                return_value=inspection,
            ),
            patch(
                "api.comfyui_native_workflow_product._video_assets",
                return_value=manager,
            ),
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/execute",
                json={
                    "task": "video",
                    "graph": graph,
                    "output_node_ids": ["9"],
                    "request_id": "request-video-1",
                    "conversation_id": "conversation-video-1",
                },
            )

        self.assertEqual(response.status_code, 201, response.text)
        asset = response.json()["assets"][0]["asset"]
        self.assertEqual(asset["width"], 3840)
        self.assertEqual(asset["height"], 2160)
        self.assertEqual(asset["fps"], 23.976)
        self.assertEqual(asset["frame_count"], 240)
        self.assertAlmostEqual(asset["duration_seconds"], 240 / 23.976)
        self.assertEqual(
            manager.assets[0]["model_id"],
            "comfyui-native-workflow:" + response.json()["workflow_fingerprint"],
        )

    def test_api_task_cancellation_cancels_comfyui_execution_and_marks_terminal(self):
        async def scenario():
            class BlockingExecutionClient:
                def __init__(self):
                    self.started = asyncio.Event()
                    self.cancelled = asyncio.Event()

                async def execute_prompt_graph(
                    self,
                    graph,
                    *,
                    task,
                    output_node_ids,
                    timeout_seconds,
                    poll_interval_seconds=0.5,
                ):
                    self.started.set()
                    try:
                        await asyncio.Event().wait()
                    except asyncio.CancelledError:
                        self.cancelled.set()
                        raise

                async def close(self):
                    return None

            execution_client = BlockingExecutionClient()
            self.app.state.comfyui_native_workflow_product_service = (
                ComfyUINativeWorkflowProductService(execution_client=execution_client)
            )
            scope = {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/comfyui-workflows/execute",
                "headers": [],
                "query_string": b"",
                "scheme": "http",
                "server": ("testserver", 80),
                "client": ("testclient", 12345),
                "app": self.app,
            }

            request_body = json.dumps(
                {
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-api-cancel",
                    "conversation_id": "conversation-api-cancel",
                    "timeout_seconds": 30,
                }
            ).encode("utf-8")
            body_sent = False

            async def receive():
                nonlocal body_sent
                if not body_sent:
                    body_sent = True
                    return {
                        "type": "http.request",
                        "body": request_body,
                        "more_body": False,
                    }
                await asyncio.Event().wait()

            request = Request(
                {**scope, "headers": [(b"content-type", b"application/json")]},
                receive,
            )

            async def connected():
                return False

            request.is_disconnected = connected
            route_task = asyncio.create_task(execute_native_workflow(request))
            await asyncio.wait_for(execution_client.started.wait(), timeout=2)
            route_task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await route_task

            self.assertTrue(execution_client.cancelled.is_set())
            record = self.app.state.comfyui_native_workflow_progress[
                "request-api-cancel"
            ]
            self.assertEqual(record["status"], "cancelled")
            self.assertEqual(record["stage"], "api_task_cancelled")

        asyncio.run(scenario())

    def test_client_disconnect_cancels_comfyui_execution_and_marks_terminal(self):
        async def scenario():
            class BlockingExecutionClient:
                def __init__(self):
                    self.started = asyncio.Event()
                    self.cancelled = asyncio.Event()

                async def execute_prompt_graph(
                    self,
                    graph,
                    *,
                    task,
                    output_node_ids,
                    timeout_seconds,
                    poll_interval_seconds=0.5,
                ):
                    self.started.set()
                    try:
                        await asyncio.Event().wait()
                    except asyncio.CancelledError:
                        self.cancelled.set()
                        raise

                async def close(self):
                    return None

            execution_client = BlockingExecutionClient()
            self.app.state.comfyui_native_workflow_product_service = (
                ComfyUINativeWorkflowProductService(execution_client=execution_client)
            )
            disconnected = asyncio.Event()
            scope = {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/comfyui-workflows/execute",
                "headers": [],
                "query_string": b"",
                "scheme": "http",
                "server": ("testserver", 80),
                "client": ("testclient", 12345),
                "app": self.app,
            }

            request_body = json.dumps(
                {
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-client-disconnect",
                    "conversation_id": "conversation-client-disconnect",
                    "timeout_seconds": 30,
                }
            ).encode("utf-8")
            body_sent = False

            async def receive():
                nonlocal body_sent
                if not body_sent:
                    body_sent = True
                    return {
                        "type": "http.request",
                        "body": request_body,
                        "more_body": False,
                    }
                await disconnected.wait()
                return {"type": "http.disconnect"}

            request = Request(
                {**scope, "headers": [(b"content-type", b"application/json")]},
                receive,
            )

            async def is_disconnected():
                return disconnected.is_set()

            request.is_disconnected = is_disconnected
            route_task = asyncio.create_task(execute_native_workflow(request))
            await asyncio.wait_for(execution_client.started.wait(), timeout=2)
            disconnected.set()

            with self.assertRaises(HTTPException) as raised:
                await asyncio.wait_for(route_task, timeout=2)

            self.assertEqual(raised.exception.status_code, 499)
            self.assertEqual(
                raised.exception.detail,
                {"code": "COMFYUI_NATIVE_WORKFLOW_CANCELLED"},
            )
            self.assertTrue(execution_client.cancelled.is_set())
            record = self.app.state.comfyui_native_workflow_progress[
                "request-client-disconnect"
            ]
            self.assertEqual(record["status"], "cancelled")
            self.assertEqual(record["stage"], "client_disconnected")

        asyncio.run(scenario())

    def test_asgi_disconnect_event_cancels_execution_and_marks_terminal(self):
        async def scenario():
            class BlockingExecutionClient:
                def __init__(self):
                    self.started = asyncio.Event()
                    self.cancelled = asyncio.Event()

                async def execute_prompt_graph(
                    self,
                    graph,
                    *,
                    task,
                    output_node_ids,
                    timeout_seconds,
                    poll_interval_seconds=0.5,
                ):
                    self.started.set()
                    try:
                        await asyncio.Event().wait()
                    except asyncio.CancelledError:
                        self.cancelled.set()
                        raise

                async def close(self):
                    return None

            execution_client = BlockingExecutionClient()
            self.app.state.comfyui_native_workflow_product_service = (
                ComfyUINativeWorkflowProductService(execution_client=execution_client)
            )
            disconnected = asyncio.Event()
            request_body = json.dumps(
                {
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-asgi-disconnect",
                    "conversation_id": "conversation-asgi-disconnect",
                    "timeout_seconds": 30,
                }
            ).encode("utf-8")
            body_sent = False
            messages = []

            async def receive():
                nonlocal body_sent
                if not body_sent:
                    body_sent = True
                    return {
                        "type": "http.request",
                        "body": request_body,
                        "more_body": False,
                    }
                await disconnected.wait()
                return {"type": "http.disconnect"}

            async def send(message):
                messages.append(message)

            scope = {
                "type": "http",
                "asgi": {"version": "3.0", "spec_version": "2.3"},
                "http_version": "1.1",
                "method": "POST",
                "scheme": "http",
                "path": "/api/v1/comfyui-workflows/execute",
                "raw_path": b"/api/v1/comfyui-workflows/execute",
                "query_string": b"",
                "headers": [(b"content-type", b"application/json")],
                "server": ("testserver", 80),
                "client": ("testclient", 12345),
            }
            app_task = asyncio.create_task(self.app(scope, receive, send))
            await asyncio.wait_for(execution_client.started.wait(), timeout=2)
            disconnected.set()
            await asyncio.wait_for(app_task, timeout=2)

            response_start = next(
                message
                for message in messages
                if message["type"] == "http.response.start"
            )
            response_body = b"".join(
                message.get("body", b"")
                for message in messages
                if message["type"] == "http.response.body"
            )
            self.assertEqual(response_start["status"], 499)
            self.assertEqual(
                json.loads(response_body)["detail"]["code"],
                "COMFYUI_NATIVE_WORKFLOW_CANCELLED",
            )
            self.assertTrue(execution_client.cancelled.is_set())
            record = self.app.state.comfyui_native_workflow_progress[
                "request-asgi-disconnect"
            ]
            self.assertEqual(record["status"], "cancelled")
            self.assertEqual(record["stage"], "client_disconnected")

        asyncio.run(scenario())

    def test_tcp_client_disconnect_cancels_execution_and_marks_terminal(self):
        async def scenario():
            class BlockingExecutionClient:
                def __init__(self):
                    self.started = asyncio.Event()
                    self.cancelled = asyncio.Event()

                async def execute_prompt_graph(
                    self,
                    graph,
                    *,
                    task,
                    output_node_ids,
                    timeout_seconds,
                    poll_interval_seconds=0.5,
                ):
                    self.started.set()
                    try:
                        await asyncio.Event().wait()
                    except asyncio.CancelledError:
                        self.cancelled.set()
                        raise

                async def close(self):
                    return None

            execution_client = BlockingExecutionClient()
            self.app.state.comfyui_native_workflow_product_service = (
                ComfyUINativeWorkflowProductService(execution_client=execution_client)
            )
            request_body = json.dumps(
                {
                    "task": "image",
                    "graph": self._graph(),
                    "output_node_ids": ["9"],
                    "request_id": "request-tcp-disconnect",
                    "conversation_id": "conversation-tcp-disconnect",
                    "timeout_seconds": 30,
                }
            ).encode("utf-8")

            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            listener.listen(128)
            listener.setblocking(False)
            host, port = listener.getsockname()

            server = uvicorn.Server(
                uvicorn.Config(
                    self.app,
                    host=host,
                    port=port,
                    log_config=None,
                    access_log=False,
                    lifespan="off",
                )
            )
            server_task = asyncio.create_task(server.serve(sockets=[listener]))
            writer = None
            try:
                loop = asyncio.get_running_loop()
                startup_deadline = loop.time() + 5
                while not server.started:
                    if server_task.done():
                        await server_task
                        self.fail("Uvicorn exited before becoming ready.")
                    if loop.time() >= startup_deadline:
                        self.fail("Uvicorn did not become ready within five seconds.")
                    await asyncio.sleep(0.01)

                reader, writer = await asyncio.open_connection(host, port)
                del reader
                request = (
                    "POST /api/v1/comfyui-workflows/execute HTTP/1.1\r\n"
                    f"Host: {host}:{port}\r\n"
                    "Content-Type: application/json\r\n"
                    f"Content-Length: {len(request_body)}\r\n"
                    "Connection: keep-alive\r\n"
                    "\r\n"
                ).encode("ascii") + request_body
                writer.write(request)
                await writer.drain()

                await asyncio.wait_for(execution_client.started.wait(), timeout=5)
                writer.close()
                await writer.wait_closed()

                await asyncio.wait_for(execution_client.cancelled.wait(), timeout=5)
                record = self.app.state.comfyui_native_workflow_progress[
                    "request-tcp-disconnect"
                ]
                loop = asyncio.get_running_loop()
                terminal_deadline = loop.time() + 5
                while record.get("status") == "running":
                    if loop.time() >= terminal_deadline:
                        self.fail(
                            "TCP disconnect reached the execution client, but "
                            "the API did not publish terminal cancellation state."
                        )
                    await asyncio.sleep(0.01)
                self.assertEqual(record["status"], "cancelled")
                self.assertEqual(record["stage"], "client_disconnected")
            finally:
                if writer is not None and not writer.is_closing():
                    writer.close()
                    await writer.wait_closed()
                server.should_exit = True
                await asyncio.wait_for(server_task, timeout=5)
                listener.close()

        asyncio.run(scenario())

    def test_rejects_duplicate_active_request_id(self):
        import time

        self.app.state.comfyui_native_workflow_progress = {
            "request-2": {
                "status": "running",
                "updated_at": time.monotonic(),
            }
        }
        response = self.client.post(
            "/api/v1/comfyui-workflows/execute",
            json={
                "task": "image",
                "graph": self._graph(),
                "output_node_ids": ["9"],
                "request_id": "request-2",
                "conversation_id": "conversation-2",
            },
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST",
        )

    def test_progress_is_read_only_and_bound_to_the_exact_conversation(self):
        self.app.state.comfyui_native_workflow_progress = {
            "request-progress": {
                "request_id": "request-progress",
                "conversation_id": "conversation-progress",
                "task": "video",
                "status": "running",
                "stage": "executing_user_workflow",
                "request_fingerprint": "private-fingerprint",
                "response": {"private": "payload"},
            }
        }

        response = self.client.get(
            "/api/v1/comfyui-workflows/progress/request-progress",
            params={"conversation_id": "conversation-progress"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "request_id": "request-progress",
                "conversation_id": "conversation-progress",
                "task": "video",
                "status": "running",
                "stage": "executing_user_workflow",
            },
        )
        self.assertNotIn("response", response.json())
        self.assertNotIn("request_fingerprint", response.json())

    def test_progress_does_not_disclose_another_conversation_or_unknown_request(self):
        self.app.state.comfyui_native_workflow_progress = {
            "request-progress": {
                "request_id": "request-progress",
                "conversation_id": "conversation-owner",
                "task": "image",
                "status": "completed",
                "stage": "assets_registered",
            }
        }

        wrong_owner = self.client.get(
            "/api/v1/comfyui-workflows/progress/request-progress",
            params={"conversation_id": "different-conversation"},
        )
        missing = self.client.get(
            "/api/v1/comfyui-workflows/progress/missing-request",
            params={"conversation_id": "conversation-owner"},
        )

        self.assertEqual(wrong_owner.status_code, 404)
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(
            wrong_owner.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_PROGRESS_NOT_FOUND",
        )
        self.assertEqual(
            missing.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_PROGRESS_NOT_FOUND",
        )

    def test_status_discloses_user_owned_trusted_local_execution(self):
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        self.app.state.comfyui_native_workflow_process_binding = SimpleNamespace(
            is_bound=lambda: True
        )
        response = self.client.get("/api/v1/comfyui-workflows/status")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["available"])
        self.assertEqual(body["binding_state"], "verified")
        self.assertEqual(body["supported_tasks"], ["image", "video"])
        self.assertEqual(body["process_lifecycle"], "user_owned_not_managed")
        self.assertIn("arbitrary third-party code", body["custom_nodes_disclosure"])
        self.assertIn("no OS", body["custom_nodes_disclosure"])

    def test_status_reports_lost_user_process_binding_as_unavailable(self):
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        self.app.state.comfyui_native_workflow_process_binding = SimpleNamespace(
            is_bound=lambda: False
        )

        response = self.client.get("/api/v1/comfyui-workflows/status")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertFalse(body["available"])
        self.assertEqual(body["binding_state"], "lost")
        self.assertEqual(body["execution_mode"], "user_owned_trusted_local")
        self.assertEqual(body["process_lifecycle"], "user_owned_not_managed")
        self.assertEqual(self.execution_client.close_calls, 0)
        self.assertIsNotNone(self.app.state.comfyui_native_workflow_product_service)

    def test_attach_replaces_stale_user_process_binding_without_stopping_process(self):
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        self.app.state.comfyui_native_workflow_process_binding = SimpleNamespace(
            is_bound=lambda: False
        )

        class ReplacementBinding:
            endpoint = "http://127.0.0.1:8189"
            process_id = 4322
            port = 8189

            async def verify_comfyui_api(self):
                self.verified = True

            def is_bound(self):
                return True

        replacement_binding = ReplacementBinding()
        replacement_client = FakeExecutionClient(None)
        with (
            patch(
                "api.comfyui_native_workflow_product.ComfyUIUserProcessBinding.attach",
                return_value=replacement_binding,
            ) as attach,
            patch(
                "api.comfyui_native_workflow_product.ComfyUIExecutionApiClient",
                return_value=replacement_client,
            ),
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/attach",
                json={
                    "process_id": 4322,
                    "port": 8189,
                    "trusted_local_acknowledged": True,
                },
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.execution_client.close_calls, 1)
        self.assertTrue(replacement_binding.verified)
        attach.assert_called_once_with(process_id=4322, port=8189)
        self.assertIs(
            self.app.state.comfyui_native_workflow_process_binding,
            replacement_binding,
        )
        self.assertIs(
            self.app.state.comfyui_native_workflow_product_service._execution_client,
            replacement_client,
        )
        self.assertEqual(
            self.app.state.comfyui_native_workflow_execution_mode,
            "user_owned_trusted_local",
        )

    def test_attach_does_not_replace_stale_binding_while_execution_is_running(self):
        import time

        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        self.app.state.comfyui_native_workflow_process_binding = SimpleNamespace(
            is_bound=lambda: False
        )
        self.app.state.comfyui_native_workflow_progress = {
            "request-running": {
                "status": "running",
                "updated_at": time.monotonic(),
            }
        }
        with patch(
            "api.comfyui_native_workflow_product.ComfyUIUserProcessBinding.attach"
        ) as attach:
            response = self.client.post(
                "/api/v1/comfyui-workflows/attach",
                json={
                    "process_id": 4322,
                    "port": 8189,
                    "trusted_local_acknowledged": True,
                },
            )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_EXECUTION_IN_PROGRESS",
        )
        attach.assert_not_called()
        self.assertEqual(self.execution_client.close_calls, 0)

    def test_status_labels_preinjected_service_without_stale_unavailable_mode(self):
        self.app.state.comfyui_native_workflow_execution_mode = "unavailable"
        response = self.client.get("/api/v1/comfyui-workflows/status")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["available"])
        self.assertEqual(response.json()["execution_mode"], "injected_process")

    def test_status_reports_unavailable_without_service(self):
        self.app.state.comfyui_native_workflow_product_service = None
        response = self.client.get("/api/v1/comfyui-workflows/status")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["available"])
        self.assertEqual(response.json()["execution_mode"], "unavailable")
        self.assertIsNone(response.json()["custom_nodes_disclosure"])

    def test_service_unavailable_fails_closed(self):
        self.app.state.comfyui_native_workflow_product_service = None
        response = self.client.post(
            "/api/v1/comfyui-workflows/execute",
            json={
                "task": "image",
                "graph": self._graph(),
                "output_node_ids": ["9"],
                "request_id": "request-3",
                "conversation_id": "conversation-3",
            },
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_PRODUCT_UNAVAILABLE",
        )

    def test_attach_requires_explicit_trusted_local_acknowledgement(self):
        response = self.client.post(
            "/api/v1/comfyui-workflows/attach",
            json={
                "process_id": 4321,
                "port": 8188,
                "trusted_local_acknowledged": False,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_TRUSTED_LOCAL_ACKNOWLEDGEMENT_REQUIRED",
        )

    def test_attach_composes_only_verified_user_owned_process(self):
        self.app.state.comfyui_native_workflow_product_service = None

        class FakeBinding:
            process_id = 4321
            port = 8188
            endpoint = "http://127.0.0.1:8188"

            async def verify_comfyui_api(self):
                self.verified = True

            def is_bound(self):
                return True

        binding = FakeBinding()
        execution_client = FakeExecutionClient(None)
        with (
            patch(
                "api.comfyui_native_workflow_product.ComfyUIUserProcessBinding.attach",
                return_value=binding,
            ) as attach,
            patch(
                "api.comfyui_native_workflow_product.ComfyUIExecutionApiClient",
                return_value=execution_client,
            ) as client_factory,
        ):
            response = self.client.post(
                "/api/v1/comfyui-workflows/attach",
                json={
                    "process_id": 4321,
                    "port": 8188,
                    "trusted_local_acknowledged": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(binding.verified)
        attach.assert_called_once_with(process_id=4321, port=8188)
        client_factory.assert_called_once()
        self.assertIs(self.app.state.comfyui_native_workflow_process_binding, binding)
        self.assertEqual(
            self.app.state.comfyui_native_workflow_execution_mode,
            "user_owned_trusted_local",
        )
        status = self.client.get("/api/v1/comfyui-workflows/status").json()
        self.assertTrue(status["available"])
        self.assertIn("no OS", status["custom_nodes_disclosure"])

    def test_attach_rejects_replacement_of_an_existing_process(self):
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        with patch(
            "api.comfyui_native_workflow_product.ComfyUIUserProcessBinding.attach"
        ) as attach:
            response = self.client.post(
                "/api/v1/comfyui-workflows/attach",
                json={
                    "process_id": 4321,
                    "port": 8188,
                    "trusted_local_acknowledged": True,
                },
            )
        self.assertEqual(response.status_code, 409)
        attach.assert_not_called()

    def test_attach_rejects_while_execution_is_running(self):
        import time

        self.app.state.comfyui_native_workflow_product_service = None
        self.app.state.comfyui_native_workflow_progress = {
            "request-running": {
                "status": "running",
                "updated_at": time.monotonic(),
            }
        }
        with patch(
            "api.comfyui_native_workflow_product.ComfyUIUserProcessBinding.attach"
        ) as attach:
            response = self.client.post(
                "/api/v1/comfyui-workflows/attach",
                json={
                    "process_id": 4321,
                    "port": 8188,
                    "trusted_local_acknowledged": True,
                },
            )
        self.assertEqual(response.status_code, 409)
        attach.assert_not_called()

    def test_detach_closes_only_binding_and_never_stops_user_process(self):
        class FakeBinding:
            process_id = 4321
            port = 8188

        binding = FakeBinding()
        self.app.state.comfyui_native_workflow_process_binding = binding
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )

        response = self.client.post("/api/v1/comfyui-workflows/detach")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "detached": True,
                "available": False,
                "execution_mode": "unavailable",
                "process_lifecycle": "user_owned_not_managed",
            },
        )
        self.assertEqual(self.execution_client.close_calls, 1)
        self.assertIsNone(self.app.state.comfyui_native_workflow_product_service)
        self.assertIsNone(self.app.state.comfyui_native_workflow_process_binding)
        self.assertEqual(
            self.app.state.comfyui_native_workflow_execution_mode,
            "unavailable",
        )
        status = self.client.get("/api/v1/comfyui-workflows/status")
        self.assertFalse(status.json()["available"])

    def test_detach_is_idempotent_when_no_user_process_is_attached(self):
        self.app.state.comfyui_native_workflow_product_service = None
        self.app.state.comfyui_native_workflow_process_binding = None
        response = self.client.post("/api/v1/comfyui-workflows/detach")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["detached"])
        self.assertFalse(response.json()["available"])
        self.assertEqual(self.execution_client.close_calls, 0)

    def test_detach_rejects_while_workflow_execution_is_running(self):
        import time

        self.app.state.comfyui_native_workflow_process_binding = object()
        self.app.state.comfyui_native_workflow_execution_mode = (
            "user_owned_trusted_local"
        )
        self.app.state.comfyui_native_workflow_progress = {
            "request-running": {
                "status": "running",
                "updated_at": time.monotonic(),
            }
        }

        response = self.client.post("/api/v1/comfyui-workflows/detach")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_EXECUTION_IN_PROGRESS",
        )
        self.assertIsNotNone(self.app.state.comfyui_native_workflow_product_service)
        self.assertEqual(self.execution_client.close_calls, 0)

    def test_detach_does_not_close_non_user_owned_injected_service(self):
        self.app.state.comfyui_native_workflow_execution_mode = "injected_process"

        response = self.client.post("/api/v1/comfyui-workflows/detach")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"]["code"],
            "COMFYUI_NATIVE_WORKFLOW_USER_PROCESS_NOT_ATTACHED",
        )
        self.assertEqual(self.execution_client.close_calls, 0)


if __name__ == "__main__":
    unittest.main()
