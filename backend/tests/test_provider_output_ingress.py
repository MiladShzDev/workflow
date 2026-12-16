import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.execution.provider_bridge import ProviderBridge
from agent.inference.chat_asset_manager import ChatAssetManager
from agent.inference.provider_output_ingress import (
    cancel_provider_generated_capture,
    ingest_provider_generated_media,
    is_explicit_image_generation_request,
    is_image_generation_provider,
    is_image_only_artifact_request,
    verify_provider_generated_assets,
)

_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6XcAAAAASUVORK5CYII="
)


class _RequestManager:
    def __init__(self, state):
        self.state = state

    def get(self, request_id):
        return dict(self.state) if self.state.get("request_id") == request_id else None


class ProviderOutputIngressTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "app-state"
        self.root.mkdir(mode=0o700)
        self.assets = ChatAssetManager(self.root)
        self.state = {
            "request_id": "request-1",
            "provider": "chatgpt",
            "prompt": "Create an image of a red fox.",
            "status": "running",
            "conversation_id": "a" * 32,
            "computer_use_enabled": False,
        }
        self.requests = _RequestManager(self.state)
        self.raw = {
            "success": True,
            "provider": "chatgpt",
            "request_id": "request-1",
            "capture_generation": 1,
            "response": "Image generated.",
            "generated_media": [{
                "media_type": "image/png",
                "image_base64": base64.b64encode(_PNG).decode("ascii"),
            }],
        }

    def tearDown(self):
        self.assets.close()
        self.temporary.cleanup()

    def test_ingests_fresh_request_bound_provider_image_as_generated_asset(self):
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )

        self.assertTrue(result["attempted"])
        self.assertEqual(len(result["asset_ids"]), 1)
        metadata = self.assets.get_metadata(
            result["asset_ids"][0],
            request_id="request-1",
            conversation_id="a" * 32,
        )
        self.assertEqual(metadata["purpose"], "generated")
        self.assertEqual(metadata["media_type"], "image/png")
        self.assertEqual(metadata["capture_generation"], 1)
        image, media_type = self.assets.get_bytes(
            result["asset_ids"][0],
            request_id="request-1",
            conversation_id="a" * 32,
        )
        self.assertEqual(image, _PNG)
        self.assertEqual(media_type, "image/png")

    def test_verifies_backend_created_asset_id_against_request_and_capture_generation(self):
        ingested = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        verified = verify_provider_generated_assets(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result={
                "success": True,
                "provider": "chatgpt",
                "request_id": "request-1",
                "capture_generation": 1,
                "generated_asset_ids": ingested["asset_ids"],
            },
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(verified["asset_ids"], ingested["asset_ids"])

    def test_cancelled_capture_generation_cannot_ingest_late_media(self):
        request_id = "cancelled-capture-request"
        conversation_id = "b" * 32
        state = {
            **self.state,
            "request_id": request_id,
            "conversation_id": conversation_id,
        }
        requests = _RequestManager(state)
        raw = {
            **self.raw,
            "request_id": request_id,
            "capture_generation": 17,
        }

        cancel_provider_generated_capture(
            request_id=request_id,
            conversation_id=conversation_id,
            capture_generation=17,
            asset_manager=self.assets,
        )
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id=request_id,
            raw_result=raw,
            request_manager=requests,
            asset_manager=self.assets,
        )

        self.assertEqual(result["asset_ids"], [])
        self.assertEqual(result["reason"], "provider_capture_cancelled")
        self.assertEqual(self.assets._entries, {})

    def test_rejects_stale_capture_generation_and_cleans_partial_assets(self):
        ingested = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        verified = verify_provider_generated_assets(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result={
                "success": True,
                "provider": "chatgpt",
                "request_id": "request-1",
                "capture_generation": 2,
                "generated_asset_ids": ingested["asset_ids"],
            },
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(verified["asset_ids"], [])
        self.assertEqual(self.assets._entries, {})

    def test_rejects_non_allowlisted_provider(self):
        result = ingest_provider_generated_media(
            provider_id="google-ai-studio",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])
        self.assertEqual(result["reason"], "request_binding_rejected")

    def test_rejects_provider_whose_fixed_profile_has_no_image_generation(self):
        result = ingest_provider_generated_media(
            provider_id="claude",
            request_id="request-1",
            raw_result={
                **self.raw,
                "provider": "claude",
            },
            request_manager=_RequestManager({
                **self.state,
                "provider": "claude",
            }),
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])
        self.assertEqual(result["reason"], "request_binding_rejected")

    def test_rejects_mismatched_request_and_provider_identity(self):
        raw = {**self.raw, "request_id": "another-request"}
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])
        self.assertEqual(result["reason"], "request_binding_rejected")

    def test_rejects_terminal_request_and_missing_conversation_binding(self):
        self.state["status"] = "completed"
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])

        self.state["status"] = "running"
        self.state.pop("conversation_id")
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])

    def test_rejects_non_image_request_and_computer_use(self):
        self.state["prompt"] = "Explain how image compression works."
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])

        self.state["prompt"] = "Create an image of a red fox."
        self.state["computer_use_enabled"] = True
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=self.raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["asset_ids"], [])

    def test_rejects_missing_or_invalid_capture_generation(self):
        raw = {**self.raw, "capture_generation": 0}
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["reason"], "capture_envelope_invalid")

    def test_explicit_image_intent_is_bounded_and_supports_persian(self):
        self.assertTrue(is_explicit_image_generation_request("Create an image of a fox"))
        self.assertTrue(is_explicit_image_generation_request("برای من یک تصویر از کوه بساز"))
        self.assertFalse(is_explicit_image_generation_request("Explain image compression"))
        self.assertFalse(is_explicit_image_generation_request("Find a photo of a fox"))

    def test_provider_bridge_adds_only_opaque_asset_markers_to_response_text(self):
        asset_id = "ast_" + "A" * 32
        raw = {
            "success": True,
            "provider": "chatgpt",
            "request_id": "request-1",
            "response": "Image generated.",
            "capture_generation": 1,
            "generated_asset_ids": ["ast_" + "A" * 32],
            "generated_media": [{"image_base64": "sensitive-bytes"}],
        }
        result = ProviderBridge._apply_provider_media_to_raw_result(
            "chatgpt",
            "Create an image of a red fox.",
            raw,
            {"attempted": True, "asset_ids": [asset_id]},
        )
        self.assertNotIn("generated_media", result)
        self.assertNotIn("generated_asset_ids", result)
        self.assertNotIn("capture_generation", result)
        self.assertEqual(result["response"], "[MYAGENT_IMAGE_ASSET:" + asset_id + "]")
        self.assertNotIn("Image generated.", result["response"])
        self.assertNotIn("sensitive-bytes", str(result))

    def test_image_only_contract_is_capability_scoped_and_allows_explicit_text_companion(self):
        for provider_id in (
            "chatgpt", "chatgpt_web", "gemini", "gemini_web",
            "copilot", "copilot_web", "perplexity", "perplexity_web",
        ):
            self.assertTrue(is_image_generation_provider(provider_id))
        self.assertFalse(is_image_generation_provider("claude"))
        self.assertFalse(is_image_generation_provider("claude_web"))
        self.assertFalse(is_image_generation_provider("local-model"))
        self.assertTrue(
            is_image_only_artifact_request("Create an image of a red fox.", "chatgpt")
        )
        self.assertFalse(
            is_image_only_artifact_request(
                "Create an image of a red fox and also describe it.", "chatgpt"
            )
        )
        self.assertFalse(
            is_image_only_artifact_request(
                "Create an image of a red fox and a caption.", "chatgpt"
            )
        )
        self.assertFalse(
            is_image_only_artifact_request("Create an image of a red fox.", "claude")
        )
        self.assertFalse(
            is_image_only_artifact_request(
                "برای من یک تصویر بساز و همراهش توضیح بده.", "chatgpt"
            )
        )
        prompt = ProviderBridge._build_request_prompt(
            "Create an image of a red fox.", "chatgpt_web"
        )
        self.assertIn("IMAGE_ONLY_ARTIFACT", prompt)
        self.assertNotIn(
            "IMAGE_ONLY_ARTIFACT",
            ProviderBridge._build_request_prompt(
                "Create an image and also describe it.", "chatgpt_web"
            ),
        )

    def test_explicit_image_request_without_valid_media_fails_closed_without_text(self):
        result = ProviderBridge._apply_provider_media_to_raw_result(
            "chatgpt",
            "Create an image of a red fox.",
            {"success": True, "response": "Done."},
            {"attempted": False, "asset_ids": []},
        )
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_image_artifact_unavailable")
        self.assertEqual(result["response"], "")
        self.assertEqual(result["result"], "")

    def test_explicit_text_companion_keeps_text_alongside_verified_image_marker(self):
        asset_id = "ast_" + "B" * 32
        result = ProviderBridge._apply_provider_media_to_raw_result(
            "chatgpt",
            "Create an image of a red fox and also describe it.",
            {"success": True, "response": "A red fox in a forest."},
            {"attempted": True, "asset_ids": [asset_id]},
        )
        self.assertTrue(result["success"])
        self.assertEqual(
            result["response"],
            "A red fox in a forest.\n\n[MYAGENT_IMAGE_ASSET:" + asset_id + "]",
        )

    def test_non_image_generation_cloud_provider_does_not_enter_image_only_contract(self):
        raw = {"success": True, "provider": "claude", "request_id": "request-1",
               "response": "I can describe an image."}
        result = ProviderBridge._apply_provider_media_to_raw_result(
            "claude",
            "Create an image of a red fox.",
            raw,
            {"attempted": False, "asset_ids": []},
        )
        self.assertEqual(result["response"], "I can describe an image.")

    def test_response_bridge_returns_typed_image_only_artifact_without_provider_prose(self):
        import asyncio

        asset_id = "ast_" + "C" * 32

        class _ImageProvider:
            def status(self):
                return {"connected": True}

            async def send(self, prompt, request_id):
                self.prompt = prompt
                return {
                    "success": True,
                    "provider": "chatgpt",
                    "request_id": request_id,
                    "response": "",
                    "generated_asset_ids": [asset_id],
                    "capture_generation": 1,
                }

        provider = _ImageProvider()
        with (
            patch("agent.execution.provider_bridge._runtime_provider_manager", None),
            patch("agent.execution.provider_bridge._runtime_definition_registry", None),
            patch("agent.execution.provider_bridge.get_provider", return_value=provider),
            patch.object(
                ProviderBridge,
                "_ingest_provider_media",
                return_value={"attempted": True, "asset_ids": [asset_id]},
            ),
        ):
            result = asyncio.run(
                ProviderBridge().respond(
                    "chatgpt",
                    "Create an image of a red fox.",
                    "request-image-only-response",
                )
            )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["result"],
            "[MYAGENT_IMAGE_ASSET:" + asset_id + "]",
        )
        self.assertEqual(
            result["artifact"],
            {"type": "image", "asset_ids": [asset_id]},
        )
        self.assertNotIn("Image generated successfully", result["result"])
        self.assertIn("IMAGE_ONLY_ARTIFACT", provider.prompt)

    def test_response_bridge_fails_closed_when_image_only_media_is_missing(self):
        import asyncio

        class _ImageProvider:
            def status(self):
                return {"connected": True}

            async def send(self, prompt, request_id):
                return {
                    "success": True,
                    "provider": "chatgpt",
                    "request_id": request_id,
                    "response": "",
                }

        provider = _ImageProvider()
        with (
            patch("agent.execution.provider_bridge._runtime_provider_manager", None),
            patch("agent.execution.provider_bridge._runtime_definition_registry", None),
            patch("agent.execution.provider_bridge.get_provider", return_value=provider),
            patch.object(
                ProviderBridge,
                "_ingest_provider_media",
                return_value={"attempted": False, "asset_ids": []},
            ),
        ):
            result = asyncio.run(
                ProviderBridge().respond(
                    "chatgpt",
                    "Create an image of a red fox.",
                    "request-image-only-missing",
                )
            )

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "provider_image_artifact_unavailable")
        self.assertEqual(result["result"], "")

    def test_rejects_remote_url_entries_and_invalid_base64(self):
        raw = {
            **self.raw,
            "generated_media": [{
                "media_type": "image/png",
                "image_base64": "not-base64",
                "url": "https://provider.example/image.png",
            }],
        }
        result = ingest_provider_generated_media(
            provider_id="chatgpt",
            request_id="request-1",
            raw_result=raw,
            request_manager=self.requests,
            asset_manager=self.assets,
        )
        self.assertEqual(result["reason"], "media_validation_rejected")
        self.assertEqual(result["asset_ids"], [])


if __name__ == "__main__":
    unittest.main()
