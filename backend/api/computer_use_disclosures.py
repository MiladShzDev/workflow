"""Authenticated review API for request-bound Computer Use data disclosures."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from agent.computer_use.data_envelope import ComputerUseDataDirection, ComputerUseDataSensitivity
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



def _active_capture_request(request_id: str):
    if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
        return None
    state = container.request_manager.get(request_id)
    if (
        not isinstance(state, dict)
        or state.get("computer_use_enabled") is not True
        or state.get("status") in container.request_manager.TERMINAL_STATUSES
        or not isinstance(state.get("provider"), str)
        or not isinstance(state.get("computer_use_model_id"), str)
    ):
        return None
    return state


@router.get("/capture/applications")
async def list_capture_applications(request_id: str = Query(min_length=1, max_length=256)):
    if _active_capture_request(request_id) is None:
        return {"success": False, "status": "request_identity_invalid"}
    try:
        applications = await run_in_threadpool(container.computer_use_capture_service.list_applications)
    except (RuntimeError, ValueError):
        return {"success": False, "status": "capture_discovery_unavailable"}
    return {"success": True, "applications": applications}


@router.get("/capture/windows")
async def list_capture_windows(
    request_id: str = Query(min_length=1, max_length=256),
    application_id: str = Query(min_length=1, max_length=256),
):
    if _active_capture_request(request_id) is None:
        return {"success": False, "status": "request_identity_invalid"}
    try:
        windows = await run_in_threadpool(container.computer_use_capture_service.list_windows, application_id)
    except (RuntimeError, ValueError):
        return {"success": False, "status": "capture_discovery_unavailable"}
    return {"success": True, "windows": windows}


class CaptureWindowRequest(BaseModel):
    schema_version: int = Field(default=1, strict=True)
    computer_use_enabled: bool = Field(default=False, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32)
    request_id: str = Field(min_length=1, max_length=256)
    provider_id: str = Field(min_length=1, max_length=256)
    model_id: str = Field(min_length=1, max_length=256)
    application_id: str = Field(min_length=1, max_length=256)
    window_id: str = Field(min_length=1, max_length=32)
    idempotency_key: str = Field(min_length=1, max_length=128)


@router.post("/capture/file", status_code=201)
async def stage_user_selected_text_file(
    request: Request,
    request_id: str = Query(min_length=1, max_length=256),
    conversation_id: str = Query(min_length=32, max_length=32),
    provider_id: str = Query(min_length=1, max_length=256),
    model_id: str = Query(min_length=1, max_length=256),
    filename: str = Query(min_length=1, max_length=240),
):
    """Stage one explicitly selected UTF-8 text file; media uploads are forbidden."""
    from pathlib import PurePath

    state = _active_capture_request(request_id)
    if state is None:
        return {"success": False, "status": "request_identity_invalid"}
    if state.get("provider") != provider_id or state.get("computer_use_model_id") != model_id:
        return {"success": False, "status": "request_destination_mismatch"}
    try:
        conversation = conversation_api.store.get(conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if conversation is None or conversation_api.store.find_request_conversation(request_id) != conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    if (
        PurePath(filename).name != filename
        or "/" in filename or "\\" in filename
        or any(ord(char) < 32 for char in filename)
    ):
        return {"success": False, "status": "invalid_filename"}

    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    allowed_extensions = {
        "text/plain": (".txt",),
        "text/markdown": (".md", ".markdown"),
        "application/json": (".json",),
        "text/csv": (".csv",),
    }
    extensions = allowed_extensions.get(media_type)
    if extensions is None or not filename.lower().endswith(extensions):
        return {"success": False, "status": "unsupported_file_type"}

    max_bytes = 8 * 1024 * 1024
    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        try:
            if int(declared_length) < 1 or int(declared_length) > max_bytes:
                return {"success": False, "status": "file_size_limit"}
        except ValueError:
            return {"success": False, "status": "invalid_content_length"}

    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > max_bytes:
            return {"success": False, "status": "file_size_limit"}
        content.extend(chunk)
    data = bytes(content)
    if not data:
        return {"success": False, "status": "empty_file"}
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return {"success": False, "status": "file_encoding_invalid"}
    try:
        envelope = await run_in_threadpool(
            container.computer_use_payload_store.stage,
            data=data,
            direction=ComputerUseDataDirection.COMPUTER_TO_AGENT,
            media_type=media_type,
            source=f"file:upload:{filename}",
            destination=container.computer_use_payload_store.provider_destination(provider_id, model_id),
            request_id=request_id,
            sensitivity=ComputerUseDataSensitivity.CONFIDENTIAL,
        )
    except (TypeError, ValueError, OSError):
        return {"success": False, "status": "file_staging_failed"}

    current = _active_capture_request(request_id)
    if current is None or current.get("provider") != provider_id or current.get("computer_use_model_id") != model_id:
        container.computer_use_payload_store.delete(envelope.payload_ref, request_id=request_id)
        return {"success": False, "status": "request_terminal"}
    return {
        "success": True,
        "capture": {
            "payload_ref": envelope.payload_ref,
            "source": envelope.source,
            "media_type": envelope.media_type,
            "byte_length": envelope.byte_length,
            "sha256": envelope.sha256,
            "sensitivity": envelope.sensitivity.value,
            "direction": envelope.direction.value,
            "destination": envelope.destination,
            "request_id": envelope.request_id,
        },
        "disclosure_approval_required": True,
    }


@router.post("/capture/window", status_code=201)
async def capture_selected_window(payload: CaptureWindowRequest):
    if payload.schema_version != 1:
        return {"success": False, "status": "unsupported_schema"}
    if payload.computer_use_enabled is not True:
        return {"success": False, "status": "computer_use_disabled"}
    try:
        conversation = conversation_api.store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if conversation is None or conversation_api.store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    state = _active_capture_request(payload.request_id)
    if state is None:
        return {"success": False, "status": "request_identity_invalid"}
    if state.get("provider") != payload.provider_id or state.get("computer_use_model_id") != payload.model_id:
        return {"success": False, "status": "request_destination_mismatch"}
    try:
        envelope = await run_in_threadpool(
            container.computer_use_capture_service.capture_window,
            application_id=payload.application_id,
            window_id=payload.window_id,
            request_id=payload.request_id,
            provider_id=payload.provider_id,
            model_id=payload.model_id,
            idempotency_key=payload.idempotency_key,
        )
    except LookupError:
        return {"success": False, "status": "selected_window_unavailable"}
    except (RuntimeError, ValueError, OSError) as exc:
        return {"success": False, "status": "capture_failed", "message": str(exc)[:256]}
    current = _active_capture_request(payload.request_id)
    if current is None or current.get("provider") != payload.provider_id or current.get("computer_use_model_id") != payload.model_id:
        container.computer_use_payload_store.delete(envelope.payload_ref, request_id=payload.request_id)
        return {"success": False, "status": "request_terminal"}
    return {
        "success": True,
        "capture": {
            "payload_ref": envelope.payload_ref,
            "source": envelope.source,
            "media_type": envelope.media_type,
            "byte_length": envelope.byte_length,
            "sha256": envelope.sha256,
            "sensitivity": envelope.sensitivity.value,
            "direction": envelope.direction.value,
            "destination": envelope.destination,
            "request_id": envelope.request_id,
            "idempotency_key": payload.idempotency_key,
        },
        "disclosure_approval_required": True,
    }


class CreateComputerUseSessionRequest(BaseModel):
    schema_version: int = Field(default=1, strict=True)
    computer_use_enabled: bool = Field(default=False, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32)
    request_id: str = Field(min_length=1, max_length=256)
    provider_id: str = Field(min_length=1, max_length=256)
    model_id: str = Field(min_length=1, max_length=256)
    prompt: str = Field(min_length=1, max_length=100000)


@router.post("/sessions", status_code=201)
async def create_computer_use_session(payload: CreateComputerUseSessionRequest):
    if payload.schema_version != 1:
        return {"success": False, "status": "unsupported_schema"}
    if payload.computer_use_enabled is not True:
        return {"success": False, "status": "computer_use_disabled"}
    if not payload.prompt.strip() or "\x00" in payload.prompt:
        return {"success": False, "status": "invalid_prompt"}
    try:
        conversation = conversation_api.store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if conversation is None or conversation_api.store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    if not container.request_manager.register_local_computer_use_request(
        request_id=payload.request_id,
        provider=payload.provider_id,
        prompt=payload.prompt,
        model_id=payload.model_id,
    ):
        return {"success": False, "status": "request_identity_conflict"}
    state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(state, dict)
        or state.get("status") != "created"
        or state.get("provider") != payload.provider_id
        or state.get("computer_use_model_id") != payload.model_id
        or state.get("prompt") != payload.prompt
        or state.get("computer_use_enabled") is not True
    ):
        return {"success": False, "status": "request_identity_conflict"}
    return {
        "success": True,
        "session": {
            "request_id": payload.request_id,
            "conversation_id": payload.conversation_id,
            "provider_id": payload.provider_id,
            "model_id": payload.model_id,
            "status": "created",
            "capture_enabled": True,
            "disclosure_approval_required": True,
        },
    }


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
