from __future__ import annotations

import json
import unittest

import httpx

from agent.inference.comfyui_api_client import (
    ComfyUIApiError,
    ComfyUIReadOnlyApiClient,
)


class ComfyUIReadOnlyApiClientTests(unittest.IsolatedAsyncioTestCase):
    def _client(self, handler):
        transport_client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            follow_redirects=False,
        )
        self.addAsyncCleanup(transport_client.aclose)
        return ComfyUIReadOnlyApiClient(
            "http://127.0.0.1:8188", client=transport_client
        )

    def test_endpoint_must_be_explicit_numeric_loopback_http(self):
        for value in (
            "http://localhost:8188",
            "http://example.com:8188",
            "https://127.0.0.1:8188",
            "http://127.0.0.1",
            "http://127.0.0.1:8188/path",
            "http://127.0.0.1:8188/?x=1",
            "http://user:pass@127.0.0.1:8188",
            "http://192.168.1.5:8188",
            "http://127.0.0.1:8188#fragment",
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ComfyUIReadOnlyApiClient(value)

    def test_accepts_ipv4_and_ipv6_loopback_only(self):
        self.assertEqual(
            ComfyUIReadOnlyApiClient._validate_base_url("http://127.0.0.1:8188"),
            "http://127.0.0.1:8188",
        )
        self.assertEqual(
            ComfyUIReadOnlyApiClient._validate_base_url("http://[::1]:8188"),
            "http://[::1]:8188",
        )

    def test_timeout_is_bounded(self):
        for value in (0, 0.01, 30.1, True, "5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ComfyUIReadOnlyApiClient("http://127.0.0.1:8188", timeout_seconds=value)

    async def test_reads_and_projects_node_inventory_without_authorizing_execution(self):
        payload = {
            "ZNode": {
                "display_name": "Zed",
                "category": "image",
                "input": {
                    "required": {"image": ["IMAGE"], "prompt": ["STRING"]},
                    "optional": {"mask": ["MASK"]},
                },
                "output": ["IMAGE"],
                "output_node": True,
            },
            "ANode": {
                "input": {"required": {"model": ["MODEL"]}},
                "output": ["MODEL", "CLIP"],
            },
        }

        def handler(request):
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/object_info")
            self.assertEqual(request.headers["accept"], "application/json")
            return httpx.Response(200, json=payload)

        client = self._client(handler)
        inventory = await client.get_node_inventory()
        self.assertEqual(inventory.class_types, ("ANode", "ZNode"))
        node = inventory.nodes[1]
        self.assertEqual(node.required_inputs, ("image", "prompt"))
        self.assertEqual(
            node.required_input_types,
            (("image", "IMAGE"), ("prompt", "STRING")),
        )
        self.assertEqual(node.optional_inputs, ("mask",))
        self.assertEqual(node.optional_input_types, (("mask", "MASK"),))
        self.assertEqual(node.output_types, ("IMAGE",))
        self.assertTrue(node.output_node)
        self.assertNotIn("authorized", repr(inventory).lower())

    def test_input_configuration_and_combo_options_are_retained(self):
        inventory = ComfyUIReadOnlyApiClient.parse_node_inventory({
            "VideoSampler": {
                "input": {
                    "required": {
                        "steps": ["INT", {"default": 5, "min": 1, "max": 10, "step": 2}],
                        "sampler": [["euler", "dpmpp"], {"default": "euler"}],
                    }
                },
                "output": ["LATENT"],
            }
        })
        node = inventory.nodes[0]
        self.assertEqual(
            node.required_input_types,
            (("sampler", "COMBO"), ("steps", "INT")),
        )
        schemas = dict(node.required_input_schema_json)
        sampler_schema = json.loads(schemas["sampler"])
        self.assertEqual(sampler_schema["combo_options"], ["euler", "dpmpp"])
        self.assertEqual(sampler_schema["config"]["default"], "euler")
        steps_schema = json.loads(schemas["steps"])
        self.assertEqual(
            {key: steps_schema["config"][key] for key in ("min", "max", "step")},
            {"min": 1, "max": 10, "step": 2},
        )

    def test_rejects_invalid_node_schema_shapes_and_limits(self):
        invalid_payloads = (
            [],
            {},
            {"../escape": {"input": {}, "output": []}},
            {"Node": {"input": []}},
            {"Node": {"input": {"required": [], "optional": {}}}},
            {"Node": {"input": {"required": {"bad/name": ["STRING"]}}}},
            {"Node": {"input": {"required": {"prompt": []}}}},
            {"Node": {"input": {"required": {"prompt": [1]}}}},
            {"Node": {"input": {"required": {"steps": ["INT", {"min": 5, "max": 1}]}}}},
            {"Node": {"input": {"required": {"steps": ["INT", {"step": 0}]}}}},
            {"Node": {"input": {"required": {"steps": ["INT", {"default": 4, "min": 1, "max": 10, "step": 2}]}}}},
            {"Node": {"input": {"required": {"steps": ["INT", {"default": 1.5}]}}}},
            {"Node": {"input": {"required": {"sampler": [["euler", "euler"]]}}}},
            {"Node": {"input": {"required": {"sampler": ["COMBO"]}}}},
            {"Node": {"output": "IMAGE"}},
            {"Node": {"output": [1]}},
            {"Node": {"output_node": 1}},
            {"Node": {"display_name": "x" * 257}},
        )
        for payload in invalid_payloads:
            with self.subTest(payload=payload), self.assertRaises(ComfyUIApiError):
                ComfyUIReadOnlyApiClient.parse_node_inventory(payload)

    async def test_get_system_stats_and_queue_validate_envelopes(self):
        def handler(request):
            if request.url.path == "/system_stats":
                return httpx.Response(200, json={"system": {"os": "linux"}, "devices": []})
            if request.url.path == "/queue":
                return httpx.Response(200, json={"queue_running": [], "queue_pending": []})
            raise AssertionError(request.url.path)

        client = self._client(handler)
        self.assertEqual(await client.get_system_stats(), {"system": {"os": "linux"}, "devices": []})
        self.assertEqual(await client.get_queue(), {"queue_running": [], "queue_pending": []})

    async def test_history_uses_exact_prompt_id_path_and_rejects_path_injection(self):
        def handler(request):
            self.assertEqual(request.url.path, "/history/prompt-123")
            return httpx.Response(200, json={"prompt-123": {"outputs": {}}})

        client = self._client(handler)
        self.assertEqual(await client.get_history("prompt-123"), {"prompt-123": {"outputs": {}}})
        for prompt_id in ("../system_stats", "/etc/passwd", "x" * 129, "", "a?b"):
            with self.subTest(prompt_id=prompt_id), self.assertRaises(ComfyUIApiError):
                await client.get_history(prompt_id)

    async def test_non_success_and_redirect_responses_fail_closed(self):
        for response, expected in (
            (httpx.Response(503), "COMFYUI_API_UNAVAILABLE"),
            (httpx.Response(302, headers={"Location": "http://127.0.0.1:9000"}), "COMFYUI_API_REDIRECT_REJECTED"),
        ):
            client = self._client(lambda _request, response=response: response)
            with self.subTest(expected=expected), self.assertRaises(ComfyUIApiError) as raised:
                await client.get_node_inventory()
            self.assertEqual(raised.exception.code, expected)

    async def test_invalid_json_and_oversized_content_length_are_rejected(self):
        responses = (
            httpx.Response(200, content=b"{not-json"),
            httpx.Response(
                200, content=b"{}", headers={
                    "Content-Length": str(ComfyUIReadOnlyApiClient.MAX_RESPONSE_BYTES + 1)
                }
            ),
        )
        expected = (
            "COMFYUI_API_RESPONSE_INVALID",
            "COMFYUI_API_RESPONSE_TOO_LARGE",
        )
        for response, code in zip(responses, expected):
            client = self._client(lambda _request, response=response: response)
            with self.subTest(code=code), self.assertRaises(ComfyUIApiError) as raised:
                await client.get_node_inventory()
            self.assertEqual(raised.exception.code, code)

    async def test_wrong_endpoint_shape_is_rejected(self):
        client = self._client(lambda _request: httpx.Response(200, json=[]))
        with self.assertRaises(ComfyUIApiError) as raised:
            await client.get_system_stats()
        self.assertEqual(raised.exception.code, "COMFYUI_API_RESPONSE_INVALID")

        client = self._client(lambda _request: httpx.Response(200, json={"queue_running": []}))
        with self.assertRaises(ComfyUIApiError):
            await client.get_queue()

    async def test_streaming_response_limit_applies_without_content_length(self):
        class ChunkStream(httpx.AsyncByteStream):
            async def __aiter__(self):
                yield b"123"
                yield b"45"

            async def aclose(self):
                return None

        client = self._client(
            lambda _request: httpx.Response(200, stream=ChunkStream())
        )
        client.MAX_RESPONSE_BYTES = 4
        with self.assertRaises(ComfyUIApiError) as raised:
            await client.get_node_inventory()
        self.assertEqual(
            raised.exception.code, "COMFYUI_API_RESPONSE_TOO_LARGE"
        )

    async def test_closed_client_rejects_further_requests(self):
        client = self._client(lambda _request: httpx.Response(200, json={"Node": {"input": {}, "output": []}}))
        await client.close()
        with self.assertRaises(ComfyUIApiError) as raised:
            await client.get_node_inventory()
        self.assertEqual(raised.exception.code, "COMFYUI_API_CLIENT_CLOSED")


if __name__ == "__main__":
    unittest.main()
