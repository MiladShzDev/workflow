from fastapi import APIRouter
from pydantic import BaseModel

from agent.provider_manager import ProviderManager

from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider

from agent.providers.core.webview_controller import WebViewController

import httpx
import asyncio
import time


router = APIRouter(
    prefix="/api/v1/providers",
    tags=["providers"],
)


manager = ProviderManager()


manager.register(
    ChatGPTWebProvider()
)

manager.register(
    ClaudeWebProvider()
)

manager.register(
    GeminiWebProvider()
)

manager.register(
    CopilotWebProvider()
)

manager.register(
    PerplexityWebProvider()
)



class ControllerRequest(BaseModel):

    controller: str



class PromptRequest(BaseModel):

    prompt: str



async def flutter_bridge_sender(
    provider: str,
    prompt: str,
):

    async with httpx.AsyncClient(
        timeout=30.0
    ) as client:

        response = await client.post(
            "http://127.0.0.1:9876/send",
            json={
                "provider": provider,
                "prompt": prompt,
            },
        )

        return response.json()



async def flutter_bridge_response(
    provider: str,
):

    async with httpx.AsyncClient(
        timeout=10.0
    ) as client:

        response = await client.get(
            "http://127.0.0.1:9876/response",
            params={
                "provider": provider,
            },
        )

        return response.json()



async def wait_for_response(
    provider: str,
    timeout: int = 60,
):

    start = time.time()

    last_response = ""

    while time.time() - start < timeout:

        try:

            data = await flutter_bridge_response(
                provider
            )


            response = data.get(
                "response",
                ""
            )


            if isinstance(response, dict):

                response = response.get(
                    "response",
                    ""
                )


            if response:

                if response != last_response:

                    return {
                        "success": True,
                        "response": response,
                    }


            last_response = response


        except Exception:

            pass


        await asyncio.sleep(2)


    return {
        "success": False,
        "response": "",
        "reason": "timeout_waiting_for_response",
    }



def create_controller(
    provider: str,
):

    controller = WebViewController(
        provider
    )


    controller.attach(
        lambda prompt:
        flutter_bridge_sender(
            provider,
            prompt,
        )
    )

    return controller


@router.get("")
async def list_providers():
    return {
        "providers": manager.list_providers()
    }


@router.post("/{provider}/register")
async def register_provider(
        provider: str,
):
    target = manager.get(
        provider
    )

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.attach(
        provider,
        create_controller(
            provider
        ),
    )

    return {
        "success": True,
        "provider": provider,
        "status": target.status(),
    }


@router.post("/{provider}/controller")
async def update_controller(
        provider: str,
        request: ControllerRequest,
):
    target = manager.get(
        provider
    )

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.attach(
        provider,
        create_controller(
            provider
        ),
    )

    return {
        "success": True,
        "provider": provider,
        "controller": request.controller,
    }


@router.post("/{provider}/bridge")
async def connect_bridge(
        provider: str,
):
    target = manager.get(
        provider
    )

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.attach(
        provider,
        create_controller(
            provider
        ),
    )

    return {
        "success": True,
        "provider": provider,
        "status": "bridge_connected",
    }


@router.post("/{provider}/send")
async def send_prompt(
        provider: str,
        request: PromptRequest,
):
    target = manager.get(
        provider
    )

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    send_result = await target.send(
        request.prompt
    )

    if isinstance(send_result, dict):

        if send_result.get(
                "success"
        ) is False:
            return {
                "success": False,
                "provider": provider,
                "result": send_result,
            }

    response = await wait_for_response(
        provider,
        timeout=60,
    )

    return {
        "success": True,
        "provider": provider,
        "result": {
            "send": send_result,
            "response": response,
        },
    }


@router.post("/{provider}/disconnect")
async def disconnect_provider(
        provider: str,
):
    target = manager.get(
        provider
    )

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.detach(
        provider
    )

    return {
        "success": True,
        "provider": provider,
        "status": target.status(),
    }