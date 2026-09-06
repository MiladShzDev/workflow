import asyncio
import time
import uuid

import httpx
from fastapi import APIRouter
from pydantic import BaseModel

from agent.core.request_state import RequestStateManager
from agent.provider_manager import ProviderManager
from agent.providers.chatgpt_web import ChatGPTWebProvider
from agent.providers.claude_web import ClaudeWebProvider
from agent.providers.core.webview_controller import WebViewController
from agent.providers.copilot_web import CopilotWebProvider
from agent.providers.gemini_web import GeminiWebProvider
from agent.providers.perplexity_web import PerplexityWebProvider
from agent.router.provider_registry import init_registry
from core.agent_container import container


router = APIRouter(
    prefix="/api/v1/providers",
    tags=["providers"],
)


manager = ProviderManager()
request_manager = RequestStateManager()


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


init_registry(manager)


request_worker = container.request_worker


class ControllerRequest(BaseModel):

    controller: str


class PromptRequest(BaseModel):

    prompt: str


async def flutter_bridge_sender(
    provider: str,
    prompt: str,
    request_id: str,
):
    try:
        async with httpx.AsyncClient(
            timeout=90.0
        ) as client:

            response = await client.post(
                "http://127.0.0.1:9876/send",
                json={
                    "provider": provider,
                    "prompt": prompt,
                    "request_id": request_id,
                },
            )

            response.raise_for_status()

            return response.json()

    except Exception as exc:
        return {
            "success": False,
            "provider": provider,
            "reason": str(exc),
            "response": "",
        }


async def flutter_bridge_response(
    provider: str,
):
    try:
        async with httpx.AsyncClient(
            timeout=10.0
        ) as client:

            response = await client.get(
                "http://127.0.0.1:9876/response",
                params={
                    "provider": provider,
                },
            )

            response.raise_for_status()

            return response.json()

    except Exception as exc:
        return {
            "success": False,
            "response": "",
            "reason": str(exc),
        }


async def wait_for_response(
    provider: str,
    timeout: int = 60,
):
    start = time.monotonic()

    last_response = ""

    while time.monotonic() - start < timeout:

        data = await flutter_bridge_response(
            provider
        )

        if data.get("success") is False:
            await asyncio.sleep(2)
            continue

        response = data.get(
            "response",
            "",
        )

        if isinstance(response, dict):
            response = response.get(
                "response",
                "",
            )

        if isinstance(response, str):
            response = response.strip()
        else:
            response = ""

        if response and response != last_response:
            return {
                "success": True,
                "response": response,
            }

        last_response = response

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
        lambda prompt, request_id=None:
        flutter_bridge_sender(
            provider,
            prompt,
            request_id,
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

    request_id = str(
        uuid.uuid4()
    )

    request_manager.create(
        request_id,
        provider,
        request.prompt,
    )

    request_manager.update_status(
        request_id,
        "queued",
    )

    result = await request_worker.process(
        request_id=request_id,
        project_id="default",
        capability="coding",
        task=request.prompt,
        request_manager=request_manager,
        provider_name=provider,
    )

    return {
        "success": True,
        "request_id": request_id,
        "provider": provider,
        "result": result,
    }


@router.get("/request/{request_id}")
async def get_request_status(
    request_id: str,
):

    state = request_manager.get(
        request_id
    )

    if state is None:

        return {
            "success": False,
            "reason": "Request not found",
        }

    return {
        "success": True,
        "request": state,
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