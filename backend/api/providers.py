import hashlib
import json
import logging
import uuid

import httpx
from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from agent.core.memory_owner_scope import MemoryOwnerScope
from agent.providers.core.webview_controller import WebViewController
from core.agent_container import container

_logger = logging.getLogger(__name__)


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
    interaction_kind: str = "execution",
):
    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                "http://127.0.0.1:9876/send",
                json={
                    "provider": provider,
                    "prompt": prompt,
                    "request_id": request_id,
                    "interaction_kind": interaction_kind,
                },
            )
            data = response.json()
            _logger.info(
                "BRIDGE RESPONSE BOUNDARY provider=%s request=%s kind=%s diagnostics=%s",
                provider,
                request_id,
                interaction_kind,
                _response_boundary_diagnostics(data, request_id),
            )

            if not data:
                return {
                    "success": False,
                    "reason": "Empty bridge response",
                    "response": "",
                }

            return data

    except (httpx.HTTPError, ValueError) as exc:
        return {
            "success": False,
            "provider": provider,
            "reason": str(exc),
            "response": "",
        }


def _response_boundary_diagnostics(data, request_id: str) -> dict[str, object]:
    """Log JSON and framed-semantic shape without logging response content."""
    response = data.get("response") if isinstance(data, dict) else None
    diagnostics: dict[str, object] = {
        "payload_type": type(data).__name__,
        "response_type": type(response).__name__,
        "response_length": len(response) if isinstance(response, str) else None,
        "json_parseable": False,
        "json_type": None,
        "has_intent_class": False,
        "has_operations": False,
        "semantic_frame_valid": False,
        "semantic_json_parseable": False,
        "semantic_has_intent_class": False,
        "semantic_has_operations": False,
        "response_hash": None,
    }
    if isinstance(response, str):
        diagnostics["response_hash"] = hashlib.sha256(
            response.encode("utf-8")
        ).hexdigest()[:12]
        try:
            parsed = json.loads(response)
        except (TypeError, ValueError, json.JSONDecodeError):
            parsed = None
        else:
            diagnostics["json_parseable"] = True
            diagnostics["json_type"] = type(parsed).__name__
            if isinstance(parsed, dict):
                diagnostics["has_intent_class"] = "intent_class" in parsed
                diagnostics["has_operations"] = "operations" in parsed

        # Semantic admission deliberately transports a framed payload, not a
        # bare JSON document. Inspect the inner JSON separately so a valid
        # frame is not mislabeled as a malformed JSON response.
        token = hashlib.sha256(request_id.encode("utf-8")).hexdigest()[:20]
        begin_marker = f"MYAGENT_SEMANTIC_BEGIN_{token}"
        end_marker = f"MYAGENT_SEMANTIC_END_{token}"
        lines = response.strip().splitlines()
        if (
            len(lines) >= 3
            and lines[0].strip() == begin_marker
            and lines[-1].strip() == end_marker
        ):
            diagnostics["semantic_frame_valid"] = True
            payload = "\n".join(lines[1:-1]).strip()
            try:
                semantic = json.loads(payload)
            except (TypeError, ValueError, json.JSONDecodeError):
                semantic = None
            else:
                diagnostics["semantic_json_parseable"] = True
                if isinstance(semantic, dict):
                    diagnostics["semantic_has_intent_class"] = "intent_class" in semantic
                    diagnostics["semantic_has_operations"] = "operations" in semantic
    elif isinstance(response, dict):
        diagnostics["json_parseable"] = True
        diagnostics["json_type"] = type(response).__name__
        diagnostics["has_intent_class"] = "intent_class" in response
        diagnostics["has_operations"] = "operations" in response
    return diagnostics


def create_controller(provider: str):
    controller = WebViewController(provider)
    controller.attach(
        lambda prompt, request_id=None, interaction_kind="execution": flutter_bridge_sender(
            provider,
            prompt,
            request_id,
            interaction_kind,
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
        memory_owner_scope=MemoryOwnerScope.ephemeral(),
    )
    # Privacy-safe correlation: never log the raw user prompt. The fingerprint
    # helps confirm that the original request crosses routing unchanged.
    prompt_fingerprint = hashlib.sha256(
        request.prompt.encode("utf-8")
    ).hexdigest()[:12]
    _logger.info(
        "REQUEST INTAKE request_id=%s provider=%s prompt_chars=%s prompt_sha256=%s",
        request_id,
        provider,
        len(request.prompt),
        prompt_fingerprint,
    )

    # Local admission handles explicit project contracts only. Generic
    # requests continue unchanged; no Provider request classification occurs.
    try:
        admission = await container.application_intent_integration.evaluate_async(
            request_id=request_id,
            task=request.prompt,
        )
    except Exception:
        _logger.exception(
            "LOCAL_REQUEST_GATE failed request_id=%s provider=%s",
            request_id,
            provider,
        )
        failure = {
            "success": False,
            "request_id": request_id,
            "provider": provider,
            "status": "rejected",
            "reason": "Semantic admission failed; request was not queued",
        }
        request_manager.set_response(request_id, failure)
        return failure

    if admission.provider_plan is not None:
        # A validated PROJECT plan enters the dedicated durable admission boundary.
        # This creates the project Workspace and persists the complete control
        # plane, but deliberately does not enqueue or execute any Task.
        try:
            project_result = container.project_creation_admission.admit(
                admission.provider_plan,
            )
        except Exception as exc:
            _logger.exception(
                "PROJECT_CREATION_ADMISSION_FAILED request_id=%s provider=%s error_type=%s",
                request_id,
                provider,
                type(exc).__name__,
            )
            failure = {
                "success": False,
                "request_id": request_id,
                "provider": provider,
                "status": "project_creation_failed",
                "reason": "Validated project plan could not be durably admitted",
                "admission_kind": admission.kind,
            }
            request_manager.set_response(request_id, failure)
            return failure

        accepted = {
            "success": True,
            "request_id": request_id,
            "provider": provider,
            "status": "planning_review_required",
            "project_id": project_result.project_id,
            "workspace_id": project_result.workspace_id,
            "workspace_path": project_result.workspace_path,
            "plan_id": project_result.plan_id,
            "created": project_result.created,
            "lifecycle_status": project_result.lifecycle_status,
            "execution_queued": False,
        }
        request_manager.set_response(request_id, accepted)
        return accepted

    if admission.handled:
        decision = admission.decision
        reason = getattr(decision, "reason", None) or "Request was not admitted"
        # Project plans require the durable plan-review/approval lifecycle.
        # Never submit them to the ordinary execution worker as a fallback.
        if admission.provider_plan is not None or admission.plan is not None:
            reason = "Project plan requires durable plan-review lifecycle; execution was not queued"
            status = "awaiting_plan_persistence"
        else:
            status = "rejected"
        failure = {
            "success": False,
            "request_id": request_id,
            "provider": provider,
            "status": status,
            "reason": reason,
            "admission_kind": admission.kind,
        }
        request_manager.set_response(request_id, failure)
        return failure

    semantic_intent = admission.execution_intent or admission.resolved_intent
    semantic_kind = getattr(semantic_intent, "phase25_kind", None)
    semantic_kind = getattr(semantic_kind, "value", semantic_kind)
    _logger.info(
        "REQUEST ROUTE request_id=%s provider=%s intent=%s route=%s prompt_chars=%s prompt_sha256=%s",
        request_id,
        provider,
        semantic_kind or "UNSPECIFIED",
        "response_only" if semantic_kind in {"CHAT", "QUESTION"} else "execution",
        len(request.prompt),
        prompt_fingerprint,
    )
    submitted = await request_worker.submit(
        request_id=request_id,
        project_id=None,
        capability="coding",
        task=request.prompt,
        request_manager=request_manager,
        provider_name=provider,
        semantic_intent=semantic_intent,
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
