import unittest
from unittest.mock import AsyncMock

from agent.providers.core.provider_session import ProviderSession
from agent.providers.core.webview_controller import WebViewController
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.models import ProviderDefinition, ProviderType


class _Controller:
    async def send(self, prompt, request_id, *, interaction_kind="execution"):
        self.prompt = prompt
        self.request_id = request_id
        self.interaction_kind = interaction_kind
        return {"success": True, "request_id": request_id, "response": "answer"}


class ProviderInteractionLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_provider_session_forwards_execution_transport_metadata(self):
        controller = _Controller()
        session = ProviderSession("chatgpt_web")
        session.attach(controller)

        result = await session.send("answer the user", "request-1")

        self.assertTrue(result["success"])
        self.assertEqual(controller.request_id, "request-1")
        self.assertEqual(controller.interaction_kind, "execution")

    async def test_webview_controller_defaults_to_execution_transport(self):
        calls = []

        async def sender(prompt, request_id, interaction_kind):
            calls.append((prompt, request_id, interaction_kind))
            return {"success": True}

        controller = WebViewController("chatgpt_web")
        controller.attach(sender)

        result = await controller.send("answer the user", "request-controller")

        self.assertTrue(result["success"])
        self.assertEqual(calls, [("answer the user", "request-controller", "execution")])

    async def test_dynamic_web_provider_uses_default_execution_transport(self):
        provider = DynamicWebProvider(
            ProviderDefinition(
                id="chatgpt_web",
                display_name="ChatGPT Web",
                provider_type=ProviderType.WEB,
            )
        )
        provider.session.send = AsyncMock(return_value={"success": True})

        result = await provider.send("answer the user", "request-web-provider")

        self.assertTrue(result["success"])
        provider.session.send.assert_awaited_once_with(
            "answer the user",
            "request-web-provider",
            interaction_kind="execution",
        )


if __name__ == "__main__":
    unittest.main()
