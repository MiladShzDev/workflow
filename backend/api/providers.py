import uuid

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from agent.providers.core.webview_controller import WebViewController
from core.agent_container import container


router = APIRouter(
    prefix="/api/v1/providers",
    tags=["providers"],
)


manager = container.provider_manager
request_manager = container.request_manager
request_worker = container.request_worker


class ControllerRequest(BaseModel):
    controller: str


class PromptRequest(BaseModel):
    prompt: str

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("prompt must be a non-empty string")
        return value


async def flutter_bridge_sender(
    provider: str,
    prompt: str,
    request_id: str,
):
    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                "http://127.0.0.1:9876/send",
                json={
                    "provider": provider,
                    "prompt": prompt,
                    "request_id": request_id,
                },
            )
            data = response.json()

            if not data:
                return {
                    "success": False,
                    "reason": "Empty bridge response",
                    "response": "",
                }

            return data

    except Exception as exc:
        return {
            "success": False,
            "provider": provider,
            "reason": str(exc),
            "response": "",
        }


def create_controller(provider: str):
    controller = WebViewController(provider)
    controller.attach(
        lambda prompt, request_id=None: flutter_bridge_sender(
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
async def register_provider(provider: str):
    target = manager.get(provider)

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.attach(
        provider,
        create_controller(provider),
    )

    definition = container.provider_registry.get(provider)
    if definition is not None and definition.enabled:
        container.ensure_provider_capability_profile(definition)
        if definition.configuration.get("authenticated") is True:
            container.schedule_provider_capability_discovery(definition)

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
    target = manager.get(provider)

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    return {
        "success": True,
        "provider": provider,
        "controller": request.controller,
        "status": "controller_ready",
    }


@router.post("/{provider}/bridge")
async def connect_bridge(provider: str):
    target = manager.get(provider)

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    return {
        "success": True,
        "provider": provider,
        "status": target.status(),
    }


@router.post("/{provider}/send")
async def send_prompt(
    provider: str,
    request: PromptRequest,
):
    request_id = str(uuid.uuid4())

    request_manager.create(
        request_id,
        provider,
        request.prompt,
    )

    submitted = await request_worker.submit(
        request_id=request_id,
        project_id="default",
        capability="coding",
        task=request.prompt,
        request_manager=request_manager,
        provider_name=provider,
    )

    if not submitted:
        request_manager.set_response(
            request_id,
            {
                "success": False,
                "status": "failed",
                "reason": "Request could not be queued",
            },
        )
        state = request_manager.get(request_id) or {}
        response = state.get("response")
        reason = (
            response.get("reason")
            if isinstance(response, dict)
            else "Request could not be queued"
        )
        return {
            "success": False,
            "request_id": request_id,
            "provider": provider,
            "status": state.get("status", "failed"),
            "reason": reason,
        }

    return {
        "success": True,
        "request_id": request_id,
        "provider": provider,
        "status": "queued",
    }


@router.get("/request/{request_id}")
async def get_request_status(request_id: str):
    state = request_manager.get(request_id)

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
async def disconnect_provider(provider: str):
    target = manager.get(provider)

    if target is None:
        return {
            "success": False,
            "provider": provider,
            "reason": "Provider not found",
        }

    manager.detach(provider)

    return {
        "success": True,
        "provider": provider,
        "status": target.status(),
    }
