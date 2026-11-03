"""Authenticated review API for request-bound Computer Use data disclosures."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.disclosure_store import DisclosureConflict, DisclosureNotFound
from core.agent_container import container
from api import conversations as conversation_api
from api.local_client_auth import require_local_desktop_client

router = APIRouter(
    prefix="/api/v1/computer-use",
    tags=["computer-use-disclosures"],
    dependencies=[Depends(require_local_desktop_client)],
)


class CreateDisclosureRequest(BaseModel):
    schema_version: int = Field(default=1, strict=True)
    computer_use_enabled: bool = Field(default=False, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32)
    request_id: str = Field(min_length=1, max_length=256)
    provider_id: str = Field(min_length=1, max_length=256)
    model_id: str = Field(min_length=1, max_length=256)
    payload_ref: str = Field(min_length=1, max_length=128)
    idempotency_key: str = Field(min_length=1, max_length=128)


class DisclosureDecisionRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32)
    digest: str = Field(min_length=64, max_length=64)
    decision: str = Field(pattern="^(approved|rejected)$")


def _request_state(payload: CreateDisclosureRequest) -> tuple[dict | None, str | None]:
    if payload.schema_version != 1:
        return None, "unsupported_schema"
    if payload.computer_use_enabled is not True:
        return None, "computer_use_disabled"
    try:
        conversation = conversation_api.store.get(payload.conversation_id)
    except ValueError:
        return None, "invalid_conversation_id"
    if conversation is None:
        return None, "not_found"
    if conversation_api.store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return None, "request_conversation_mismatch"
    state = container.request_manager.get(payload.request_id)
    if not isinstance(state, dict) or state.get("computer_use_enabled") is not True:
        return None, "request_identity_invalid"
    if state.get("status") in container.request_manager.TERMINAL_STATUSES:
        return None, "request_terminal"
    if state.get("provider") != payload.provider_id or state.get("computer_use_model_id") != payload.model_id:
        return None, "request_destination_mismatch"
    return state, None


@router.post("/disclosures", status_code=201)
async def create_disclosure(payload: CreateDisclosureRequest):
    _state, error = _request_state(payload)
    if error:
        return {"success": False, "status": error}
    try:
        envelope = container.computer_use_payload_store.describe(
            payload.payload_ref, request_id=payload.request_id,
        )
        expected_destination = container.computer_use_payload_store.provider_destination(
            payload.provider_id, payload.model_id,
        )
        if (
            envelope.direction is not ComputerUseDataDirection.COMPUTER_TO_AGENT
            or envelope.destination != expected_destination
        ):
            return {"success": False, "status": "payload_destination_mismatch"}
        record = container.computer_use_disclosure_store.create(
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            provider_id=payload.provider_id,
            model_id=payload.model_id,
            payload_ref=envelope.payload_ref,
            source=envelope.source,
            media_type=envelope.media_type,
            byte_length=envelope.byte_length,
            sha256=envelope.sha256,
            sensitivity=envelope.sensitivity.value,
            idempotency_key=payload.idempotency_key,
        )
    except (PermissionError, LookupError):
        return {"success": False, "status": "payload_not_available"}
    except (TypeError, ValueError) as exc:
        return {"success": False, "status": "invalid_disclosure", "message": str(exc)}

    # Recheck after durable creation to close a race with request cancellation.
    current = container.request_manager.get(payload.request_id)
    if (
        not isinstance(current, dict)
        or current.get("computer_use_enabled") is not True
        or current.get("status") in container.request_manager.TERMINAL_STATUSES
    ):
        container.computer_use_disclosure_store.cancel_unconsumed_for_request(payload.request_id)
        return {"success": False, "status": "request_terminal"}
    if current.get("provider") != payload.provider_id or current.get("computer_use_model_id") != payload.model_id:
        container.computer_use_disclosure_store.cancel_unconsumed_for_request(payload.request_id)
        return {"success": False, "status": "request_destination_mismatch"}
    return {"success": True, "disclosure": record}


@router.post("/disclosures/{disclosure_id}/decision")
async def decide_disclosure(disclosure_id: str, payload: DisclosureDecisionRequest):
    record = container.computer_use_disclosure_store.get(disclosure_id)
    if record is None:
        return {"success": False, "status": "not_found"}
    if record.get("conversation_id") != payload.conversation_id:
        return {"success": False, "status": "conversation_mismatch"}
    request_state = container.request_manager.get(record["request_id"])
    if (
        not isinstance(request_state, dict)
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("status") in container.request_manager.TERMINAL_STATUSES
    ):
        container.computer_use_disclosure_store.cancel_unconsumed_for_request(record["request_id"])
        return {"success": False, "status": "request_terminal"}
    if (
        request_state.get("provider") != record["provider_id"]
        or request_state.get("computer_use_model_id") != record["model_id"]
    ):
        return {"success": False, "status": "request_destination_mismatch"}
    try:
        updated = container.computer_use_disclosure_store.decide(
            disclosure_id, decision=payload.decision, expected_digest=payload.digest,
        )
    except DisclosureNotFound:
        return {"success": False, "status": "not_found"}
    except DisclosureConflict as exc:
        return {"success": False, "status": "conflict", "message": str(exc)}
    return {"success": True, "disclosure": updated}
