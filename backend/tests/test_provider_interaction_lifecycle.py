import unittest
from unittest.mock import AsyncMock, patch

from agent.providers.core.provider_session import ProviderSession
from agent.providers.core.webview_controller import WebViewController
from agent.providers.dynamic import DynamicWebProvider
from agent.providers.models import ProviderDefinition, ProviderType
from agent.semantic.nlu import ExistingProviderLanguageInterpreter


class _Controller:
    async def send(self, prompt, request_id, *, interaction_kind="execution"):
        self.prompt = prompt
        self.request_id = request_id
        self.interaction_kind = interaction_kind
        return {
            "success": True,
            "request_id": request_id,
            "response": '{"language":"en","confidence":0.99,"intent_class":"CHAT","evidence":["greeting"],"goal":"greet","entities":{},"requirements":[],"constraints":{},"operations":[]}',
        }


class _Provider:
    name = "chatgpt_web"

    def __init__(self):
        self.controller = _Controller()

    def status(self):
        return {"connected": True}

    def capabilities(self):
        return ["reasoning"]

    async def send(self, prompt, request_id, *, interaction_kind="execution"):
        return await self.controller.send(
            prompt,
            request_id,
            interaction_kind=interaction_kind,
        )


class ProviderInteractionLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_provider_session_forwards_interaction_kind(self):
        controller = _Controller()
        session = ProviderSession("chatgpt_web")
        session.attach(controller)

        result = await session.send(
            "hello",
            "request-1",
            interaction_kind="semantic_admission",
        )

        self.assertTrue(result["success"])
        self.assertEqual(controller.request_id, "request-1")
        self.assertEqual(controller.interaction_kind, "semantic_admission")

    async def test_webview_controller_forwards_interaction_kind(self):
        calls = []

        async def sender(prompt, request_id, interaction_kind):
            calls.append((prompt, request_id, interaction_kind))
            return {"success": True}

        controller = WebViewController("chatgpt_web")
        controller.attach(sender)

        result = await controller.send(
            "hello",
            "request-controller",
            interaction_kind="semantic_admission",
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            calls,
            [("hello", "request-controller", "semantic_admission")],
        )

    async def test_dynamic_web_provider_forwards_interaction_kind(self):
        provider = DynamicWebProvider(
            ProviderDefinition(
                id="chatgpt_web",
                display_name="ChatGPT Web",
                provider_type=ProviderType.WEB,
            )
        )
        provider.session.send = AsyncMock(return_value={"success": True})

        result = await provider.send(
            "say hello",
            "request-web-provider",
            interaction_kind="semantic_admission",
        )

        self.assertTrue(result["success"])
        provider.session.send.assert_awaited_once_with(
            "say hello",
            "request-web-provider",
            interaction_kind="semantic_admission",
        )

    async def test_nlu_interpreter_marks_provider_call_as_semantic_admission(self):
        provider = _Provider()

        with patch(
            "agent.semantic.nlu.get_all_providers",
            return_value=[provider],
        ):
            result = await ExistingProviderLanguageInterpreter().interpret(
                text="say hello",
                request_id="request-nlu",
            )

        self.assertEqual(result["request_id"], "request-nlu")
        self.assertEqual(
            provider.controller.interaction_kind,
            "semantic_admission",
        )


if __name__ == "__main__":
    unittest.main()
