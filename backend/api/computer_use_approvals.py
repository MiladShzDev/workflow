"""Chat Computer Use proposal review and fail-closed execution API."""
import base64
import binascii
import hashlib
import json
import logging
import re
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.computer_use.application_intent import (
    press_key_requires_stronger_confirmation,
    proposal_matches_focus_intent,
    proposal_matches_import_intent,
    proposal_matches_launch_intent,
    proposal_matches_observation_intent,
    proposal_matches_press_key_intent,
    proposal_matches_running_application_discovery_intent,
    requested_press_key_intent,
)
from agent.computer_use.approval_store import (
    ApprovalConflict,
    ApprovalNotFound,
    ComputerUseApprovalStore,
)
from agent.computer_use.data_envelope import ComputerUseDataDirection
from agent.computer_use.dual_observation_runtime import DualObservationLifecycle
from agent.computer_use.execution_models import ComputerUseExecutionRequest
from agent.computer_use.local_ocr import LocalOCRError, LocalOCRService
from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
from agent.computer_use.operation_action_admission import admit_operation_action
from agent.computer_use.operation_action_execution import (
    OperationActionExecutionRequest,
)
from agent.computer_use.operation_content_preview import (
    OperationContentPreviewError,
    OperationContentPreviewResolver,
)
from agent.computer_use.operation_feedback import build_approval_rejection_feedback
from agent.computer_use.operation_models import (
    ComputerUseOperation,
    OperationValidationError,
)
from agent.computer_use.operation_terminal_verification import (
    OperationTerminalVerificationRequest,
)
from agent.computer_use.operation_text_staging import (
    OperationTextStager,
    OperationTextStagingError,
)
from agent.computer_use.payload_store import PayloadAccessDenied, PayloadNotFound
from agent.computer_use.session_lifecycle import assert_request_session_binding
from agent.computer_use.visual_evidence_store import (
    VisualEvidenceStore,
    VisualEvidenceValidationError,
)
from agent.computer_use.workspace_operation_store import (
    WorkspaceOperationError,
    WorkspaceOperationStore,
)
from agent.inference.api_vision import (
    ApiVisionInferenceError,
    ApiVisionInferenceService,
    supports_api_vision,
)
from agent.process_manager import ProcessManager
from agent.providers.credential_resolver import ProviderCredentialResolutionError
from agent.providers.models import ProviderType
from api.conversations import store as conversation_store
from api.local_client_auth import require_local_desktop_client
from core.agent_container import container

_logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/computer-use",
    tags=["computer-use-approvals"],
    dependencies=[Depends(require_local_desktop_client)],
)
approval_store = ComputerUseApprovalStore()
workspace_operation_store = WorkspaceOperationStore(approval_store.base_path / "workspace_operations")
visual_evidence_store = VisualEvidenceStore()
# Install the exact reviewed Tool consumer before any Request can advertise
# or dispatch the immutable propose_operation schema.
provider_tool_consumer = container.build_computer_use_provider_tool_consumer(
    approval_store=approval_store,
    policy_version_resolver=lambda _session: container.computer_use_engine.policy_version,
    workspace_operation_store=workspace_operation_store,
)
# Computer Use execution is available by default. Each Action still follows
# the normal proposal, explicit approval, validation and request-admission flow.
execution_use_case = container.build_computer_use_execution_use_case(
    approval_store=approval_store,
    conversation_id_for_request=conversation_store.find_request_conversation,
)
operation_action_execution_use_case = container.build_operation_action_execution_use_case(
    approval_store=approval_store,
    conversation_id_for_request=conversation_store.find_request_conversation,
)
operation_terminal_verification_use_case = container.build_operation_terminal_verification_use_case(
    approval_store=approval_store,
    conversation_id_for_request=conversation_store.find_request_conversation,
)


def _execution_enabled() -> bool:
    """Compatibility projection only; no process-wide execution gate exists."""
    return True


def _operation_execution_enabled() -> bool:
    """Compatibility projection only; request/Operation controls authorize execution."""
    return True



def _operation_deadline_status(operation: dict) -> str | None:
    """Fail closed when an Operation deadline is missing, invalid or too close."""
    envelope = operation.get("envelope")
    scope = envelope.get("scope") if isinstance(envelope, dict) else None
    created_at_value = operation.get("created_at")
    deadline_seconds = scope.get("deadline_seconds") if isinstance(scope, dict) else None
    if (
        not isinstance(created_at_value, str)
        or type(deadline_seconds) is not int
        or not 1 <= deadline_seconds <= 900
    ):
        return "operation_deadline_invalid"
    try:
        created_at = datetime.fromisoformat(created_at_value)
        if created_at.tzinfo is None or created_at.utcoffset() is None:
            return "operation_deadline_invalid"
        deadline = created_at.astimezone(UTC) + timedelta(seconds=deadline_seconds)
    except (OverflowError, TypeError, ValueError):
        return "operation_deadline_invalid"
    if (deadline - datetime.now(UTC)).total_seconds() < 1:
        return "operation_deadline_expired"
    return None


def _api_vision_request_is_active(
    request_id: str, operation_id: str, provider_id: str, model_id: str
) -> bool:
    state = container.request_manager.get(request_id)
    return (
        isinstance(state, dict)
        and state.get("status") == "awaiting_computer_use"
        and state.get("computer_use_enabled") is True
        and state.get("computer_use_operation_id") == operation_id
        and state.get("provider") == provider_id
        and state.get("computer_use_model_id") == model_id
    )


def _api_destination_digest(
    provider_id: object,
    model_id: object,
    protocol: object,
    endpoint: object,
) -> str | None:
    if (
        not isinstance(provider_id, str)
        or not provider_id.strip()
        or not isinstance(model_id, str)
        or not model_id.strip()
        or not isinstance(protocol, str)
        or not isinstance(endpoint, str)
        or not supports_api_vision(protocol, model_id)
    ):
        return None
    try:
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            return None
        canonical = json.dumps(
            {
                "provider_id": provider_id,
                "model_id": model_id,
                "protocol": protocol,
                "endpoint": endpoint,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError):
        return None
    return hashlib.sha256(canonical).hexdigest()



def _has_durable_approval_rejection_event(
    session_store,
    request_state: dict,
    request_id: str,
    operation_id: str,
) -> bool:
    """Return whether the exact rejection event exists in a complete Session ledger."""
    if type(request_id) is not str or type(operation_id) is not str:
        return False
    if type(request_state) is not dict:
        return False

    session = session_store.find_by_request(request_id)
    if type(session) is not dict:
        return False

    # Fence every immutable binding value before the shared comparator can
    # perform equality. This keeps corrupted/custom values out of the proof.
    request_binding_fields = (
        "request_id",
        "conversation_id",
        "provider",
        "computer_use_provider_id",
        "computer_use_model_id",
        "computer_use_provider_fingerprint",
    )
    session_binding_fields = (
        "request_id",
        "conversation_id",
        "provider_id",
        "model_id",
        "provider_fingerprint",
    )
    if (
        request_state.get("computer_use_enabled") is not True
        or any(type(request_state.get(field)) is not str for field in request_binding_fields)
        or any(type(session.get(field)) is not str for field in session_binding_fields)
        or type(session.get("session_id")) is not str
        or not session["session_id"].strip()
    ):
        return False
    if (
        request_state["request_id"] != request_id
        or session["request_id"] != request_id
    ):
        return False

    assert_request_session_binding(request_state, session)
    events = session_store.list_events(session["session_id"])
    if type(events) is not list:
        return False

    matching_rejection = False
    # Validate the entire ledger before accepting any matching event. A valid
    # early event must not hide a malformed later entry.
    for event in events:
        if type(event) is not dict:
            return False
        event_type = event.get("event_type")
        payload = event.get("payload")
        if type(event_type) is not str or type(payload) is not dict:
            return False
        if event_type != "ApprovalDecided":
            continue

        candidate_operation_id = payload.get("operation_id")
        decision = payload.get("decision")
        if type(candidate_operation_id) is not str or type(decision) is not str:
            return False
        if candidate_operation_id == operation_id and decision == "rejected":
            if type(payload.get("feedback")) is not dict:
                return False
            matching_rejection = True

    return matching_rejection


def _validate_payload_import_binding(
    request_id: str, request_prompt: str, parameters: dict
) -> tuple[str | None, str | None]:
    """Validate request-owned egress bytes and return their trusted source identity."""
    if set(parameters) != {"payload_ref", "sha256", "media_type", "target_application"}:
        return None, "payload_import_parameters_invalid"
    if not proposal_matches_import_intent(
        request_prompt, parameters.get("target_application")
    ):
        return None, "payload_import_target_does_not_match_explicit_user_intent"
    digest = parameters.get("sha256")
    media_type = parameters.get("media_type")
    target = parameters.get("target_application")
    if (
        not isinstance(digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", digest) is None
        or not isinstance(media_type, str)
        or not isinstance(target, str)
    ):
        return None, "payload_import_metadata_invalid"
    try:
        envelope = container.computer_use_payload_store.describe(
            parameters.get("payload_ref"), request_id=request_id
        )
        if envelope.direction is not ComputerUseDataDirection.AGENT_TO_COMPUTER:
            return None, "payload_import_direction_mismatch"
        if envelope.destination != target:
            return None, "payload_import_destination_mismatch"
        if envelope.media_type != media_type:
            return None, "payload_import_media_type_mismatch"
        if not secrets.compare_digest(envelope.sha256, digest):
            return None, "payload_import_digest_mismatch"
        # read() rechecks request ownership, byte length and actual SHA-256
        # against the immutable envelope; proposal metadata alone is not proof.
        data = container.computer_use_payload_store.read(
            parameters.get("payload_ref"), request_id=request_id
        )
        if (
            len(data) != envelope.byte_length
            or not secrets.compare_digest(hashlib.sha256(data).hexdigest(), digest)
        ):
            return None, "payload_import_integrity_check_failed"
        if (
            not isinstance(envelope.source, str)
            or not envelope.source.strip()
            or len(envelope.source) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in envelope.source)
        ):
            return None, "payload_import_source_identity_missing"
        return envelope.source, None
    except (PayloadNotFound, PayloadAccessDenied, OSError, TypeError, ValueError):
        return None, "payload_import_reference_unavailable_or_untrusted"


def _validate_ui_target_binding(request_id: str, action: ComputerUseAction, parameters: dict) -> str | None:
    """Bind CLICK/TYPE_TEXT proposals to one request-owned observed AX element."""
    if action not in {ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT}:
        return None
    binding = container.computer_use_observation_registry.bind_target(
        parameters.get("observation_ref"),
        request_id=request_id,
        application_id=parameters.get("application_id"),
        window_id=parameters.get("window_id"),
        element_id=parameters.get("element_id"),
        allow_index_path_fallback=action is ComputerUseAction.TYPE_TEXT,
    )
    if binding is None:
        return "ui_observation_binding_missing_expired_or_ambiguous"
    if (
        type(parameters.get("process_id")) is not int
        or parameters.get("process_id") != binding.process_id
        or not isinstance(parameters.get("process_instance_id"), str)
        or parameters.get("process_instance_id") != binding.process_instance_id
    ):
        return "ui_observation_process_identity_mismatch"
    if action is ComputerUseAction.CLICK:
        bounds = binding.bounds
        x, y = parameters.get("x"), parameters.get("y")
        if (
            binding.enabled is not True or bounds is None
            or isinstance(x, bool) or not isinstance(x, (int, float))
            or isinstance(y, bool) or not isinstance(y, (int, float))
            or type(x) is not int
            or type(y) is not int
            or x != round(bounds["x"] + bounds["width"] / 2)
            or y != round(bounds["y"] + bounds["height"] / 2)
        ):
            return "ui_click_target_not_enabled_or_coordinate_not_derived_from_element_center"
    elif (
        binding.focused is not True
        or binding.editable is not True
        or binding.role not in {"AXTextField", "AXTextArea"}
    ):
        return "ui_text_target_not_focused_and_editable"
    return None


@router.get("/auth-check")
async def local_client_auth_check():
    """Confirm that the caller possesses the current Desktop launch credential."""
    return {"authenticated": True}


class SessionCompletionRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32)


@router.post("/sessions/{request_id}/complete")
async def complete_computer_use_session(request_id: str, payload: SessionCompletionRequest):
    """Run Backend-owned Task verification; never trust the Desktop assertion.

    The authenticated Desktop call is only a trigger. The Backend captures fresh
    postcondition Evidence, verifies it and persists an attestation before the
    RequestStateManager may commit SessionCompleted and Request completed.
    """
    if not isinstance(request_id, str) or not request_id.strip() or len(request_id) > 256:
        return {"success": False, "status": "invalid_request"}
    if conversation_store.find_request_conversation(request_id) != payload.conversation_id:
        return {"success": False, "status": "conversation_mismatch"}

    request_state = container.request_manager.get(request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("request_id") != request_id
        or (
            request_state.get("conversation_id") is not None
            and request_state.get("conversation_id") != payload.conversation_id
        )
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("status") != "awaiting_computer_use"
    ):
        return {"success": False, "status": "request_not_awaiting_computer_use"}

    session = container.computer_use_session_store.find_by_request(request_id)
    if (
        not isinstance(session, dict)
        or session.get("request_id") != request_id
        or session.get("conversation_id") != payload.conversation_id
        or not isinstance(session.get("session_id"), str)
        or not session["session_id"]
    ):
        return {"success": False, "status": "task_session_identity_mismatch"}

    prepared = await run_in_threadpool(
        container.computer_use_task_completion_finalizer.prepare,
        session_id=session["session_id"],
        request_id=request_id,
    )
    if prepared.status != "prepared":
        return {
            "success": False,
            "status": "task_completion_unverified",
            "reason": prepared.reason,
        }

    # RequestStateManager serializes cancellation against the final Session
    # commit. This flag is internal and is set only after Backend preparation.
    container.request_manager.set_response(
        request_id,
        {
            "success": True,
            "status": "completed",
            "reason": "computer_use_task_completion_verified",
        },
        completion_prepared=True,
    )
    latest = container.request_manager.get(request_id)
    if isinstance(latest, dict) and latest.get("status") == "completed":
        return {"success": True, "status": "completed"}
    if isinstance(latest, dict) and latest.get("status") == "cancelled":
        return {"success": False, "status": "request_cancelled"}
    return {"success": False, "status": "task_completion_commit_rejected"}


class ProposalRequest(BaseModel):
    schema_version: int = Field(default=1, strict=True)
    computer_use_enabled: bool = Field(default=False, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32)
    request_id: str = Field(min_length=1, max_length=256)
    provider_id: str = Field(min_length=1, max_length=256)
    model_id: str = Field(min_length=1, max_length=256)
    action: str = Field(min_length=1, max_length=64)
    parameters: dict = Field(default_factory=dict)
    timeout_seconds: int = Field(default=30, ge=1, le=120, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128)


class DecisionRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32)
    digest: str = Field(min_length=64, max_length=64)
    decision: str = Field(pattern="^(approved|rejected)$")


class OperationProposalRequest(BaseModel):
    schema_version: int = Field(default=1, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32)
    request_id: str = Field(min_length=1, max_length=256)
    proposal: dict
    idempotency_key: str = Field(min_length=1, max_length=128)


class OperationDecisionRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32)
    approval_id: str = Field(min_length=32, max_length=32)
    digest: str = Field(min_length=64, max_length=64)
    decision: str = Field(pattern="^(approved|rejected)$")
    visual_capture_consent: bool = Field(default=False, strict=True)
    visual_model_processing_consent: bool = Field(default=False, strict=True)
    visual_api_processing_consent: bool = Field(default=False, strict=True)
    visual_local_ocr_consent: bool = Field(default=False, strict=True)


class OperationObservationRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)
    ax_requested: bool = Field(default=True, strict=True)
    visual_capture_status: str = Field(default="not_requested", pattern="^(not_requested|complete|unavailable|failed|timed_out|cancelled)$")
    visual_image_base64: str | None = Field(default=None, max_length=6 * 1024 * 1024)
    visual_window_id: int | None = Field(default=None, ge=0, le=4294967295, strict=True)
    visual_window_frame: dict | None = None


class OperationActionAdmissionRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)
    action: str = Field(min_length=1, max_length=64, strict=True)
    parameters: dict = Field(default_factory=dict)
    idempotency_key: str = Field(min_length=1, max_length=128, strict=True)


class OperationActionExecutionApiRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)


class OperationTerminalVerificationApiRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)


class OperationLocalOCRRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)
    evidence_ref: str = Field(min_length=1, max_length=128, strict=True)


class OperationApiVisionRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)
    evidence_ref: str = Field(min_length=1, max_length=128, strict=True)
    prompt: str = Field(min_length=1, max_length=100_000, strict=True)


class OperationApiTextRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    digest: str = Field(min_length=64, max_length=64, strict=True)
    prompt: str = Field(min_length=1, max_length=100_000, strict=True)


class ApiComputerUseInferenceRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    provider_id: str = Field(min_length=1, max_length=256, strict=True)
    model_id: str = Field(min_length=1, max_length=256, strict=True)
    prompt: str = Field(min_length=1, max_length=100_000, strict=True)


@router.post("/operations")
async def create_operation(payload: OperationProposalRequest):
    """Create a canonical Operation using only trusted Backend identity and policy."""
    if payload.schema_version != 1:
        return {"success": False, "status": "unsupported_schema"}
    try:
        conversation = conversation_store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if conversation is None:
        return {"success": False, "status": "not_found"}
    if conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("status") != "awaiting_computer_use"
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    provider_id = request_state.get("provider")
    model_id = request_state.get("computer_use_model_id")
    if not isinstance(provider_id, str) or not provider_id.strip() or not isinstance(model_id, str) or not model_id.strip():
        return {"success": False, "status": "request_destination_invalid"}
    try:
        staged_proposal = OperationTextStager(
            container.computer_use_payload_store
        ).prepare(payload.proposal, request_id=payload.request_id)
        operation = ComputerUseOperation.from_proposal(
            staged_proposal,
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            provider_id=provider_id,
            model_id=model_id,
            workspace_root_id=container.workspace_manager.get_workspace_identity(),
            policy_version=container.computer_use_engine.policy_version,
        )
        requested_actions = set(operation.to_dict()["scope"]["allowed_action_types"])
        if not requested_actions.issubset(container.computer_use_engine.allowed_operation_action_types):
            return {"success": False, "status": "operation_action_scope_exceeds_effective_policy"}
        record = await run_in_threadpool(
            approval_store.create_operation, operation, idempotency_key=payload.idempotency_key
        )
    except (OperationValidationError, OperationTextStagingError, ValueError, OSError) as exc:
        return {"success": False, "status": "invalid_operation", "message": str(exc)}
    return {"success": True, "operation": record, "execution_enabled": _execution_enabled()}


@router.post("/sessions/{request_id}/api-inference")
async def generate_api_computer_use_inference(
    request_id: str,
    payload: ApiComputerUseInferenceRequest,
):
    """Generate an untrusted Computer Use proposal with the exact configured API model."""
    if request_id != payload.request_id:
        return {"success": False, "status": "request_identity_mismatch"}
    try:
        conversation = conversation_store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if (
        conversation is None
        or conversation_store.find_request_conversation(request_id) != payload.conversation_id
    ):
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("status") != "created"
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("provider") != payload.provider_id
        or request_state.get("computer_use_model_id") != payload.model_id
        or request_state.get("prompt") != payload.prompt
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    provider = container.provider_registry.get(payload.provider_id)
    protocol = (
        provider.configuration.get("vision_protocol") or provider.configuration.get("protocol")
        if provider is not None else None
    )
    body = provider.configuration.get("body") if provider is not None else None
    configured_models = {
        model for model in (
            provider.configuration.get("model_id") if provider is not None else None,
            body.get("model") if isinstance(body, dict) else None,
        )
        if isinstance(model, str) and model.strip()
    }
    if (
        provider is None
        or provider.provider_type is not ProviderType.API
        or not provider.enabled
        or configured_models != {payload.model_id}
        or not supports_api_vision(protocol, payload.model_id)
    ):
        return {"success": False, "status": "api_provider_or_model_not_supported"}

    manager = container.request_manager
    if not manager.update_status(request_id, "queued") or not manager.update_status(request_id, "running"):
        return {"success": False, "status": "computer_use_session_not_queueable"}
    try:
        credentials = container.provider_credential_resolver.resolve(provider).values
        result = await ApiVisionInferenceService().generate_text(
            protocol=protocol,
            model_id=payload.model_id,
            endpoint=provider.endpoint or "",
            credentials=credentials,
            prompt=payload.prompt,
        )
    except ProviderCredentialResolutionError:
        current = manager.get(request_id)
        if not isinstance(current, dict) or current.get("status") != "cancelled":
            manager.update_status(request_id, "failed")
        return {"success": False, "status": "api_vision_credentials_unavailable"}
    except ApiVisionInferenceError as exc:
        current = manager.get(request_id)
        if not isinstance(current, dict) or current.get("status") != "cancelled":
            manager.update_status(request_id, "failed")
        return {"success": False, "status": str(exc)}
    current = manager.get(request_id)
    if not isinstance(current, dict) or current.get("status") == "cancelled":
        return {"success": False, "status": "cancelled"}
    if current.get("status") != "running" or not manager.update_status(
        request_id, "awaiting_computer_use"
    ):
        return {"success": False, "status": "computer_use_session_state_conflict"}
    return {"success": True, **result}


@router.get("/operations")
async def list_operations(conversation_id: str):
    try:
        conversation = conversation_store.get(conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if conversation is None:
        return {"success": False, "status": "not_found"}
    return {
        "success": True,
        "operations": await run_in_threadpool(approval_store.list_operations_for_conversation, conversation_id),
        "execution_enabled": _execution_enabled(),
    }


@router.get("/operations/{operation_id}")
async def get_operation(operation_id: str, conversation_id: str):
    try:
        record = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if record is None:
        return {"success": False, "status": "not_found"}
    if record.get("conversation_id") != conversation_id:
        return {"success": False, "status": "conversation_mismatch"}
    if conversation_store.find_request_conversation(record["request_id"]) != conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    return {"success": True, "operation": record, "execution_enabled": _execution_enabled()}


@router.get("/operations/{operation_id}/content-preview")
async def preview_operation_content(operation_id: str, conversation_id: str):
    """Return exact bound text only to the owning Desktop while approval is pending."""
    try:
        record = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if record is None:
        return {"success": False, "status": "not_found"}
    if record.get("conversation_id") != conversation_id:
        return {"success": False, "status": "conversation_mismatch"}
    request_id = record.get("request_id")
    if (
        not isinstance(request_id, str)
        or conversation_store.find_request_conversation(request_id) != conversation_id
    ):
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(request_id)
    try:
        preview = await run_in_threadpool(
            OperationContentPreviewResolver(container.computer_use_payload_store).resolve,
            operation_record=record,
            request_state=request_state,
            conversation_id=conversation_id,
        )
    except OperationContentPreviewError:
        return {"success": False, "status": "content_preview_unavailable"}
    return {
        "success": True,
        "preview": {
            "operation_id": preview.operation_id,
            "operation_digest": preview.operation_digest,
            "content_id": preview.content_id,
            "sha256": preview.sha256,
            "byte_length": preview.byte_length,
            "text": preview.text,
        },
    }


@router.post("/operations/{operation_id}/decision")
async def decide_operation(operation_id: str, payload: OperationDecisionRequest):
    try:
        existing = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if existing is None:
        return {"success": False, "status": "not_found"}
    if existing.get("conversation_id") != payload.conversation_id:
        return {"success": False, "status": "conversation_mismatch"}
    if conversation_store.find_request_conversation(existing["request_id"]) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(existing["request_id"])
    if not isinstance(request_state, dict) or request_state.get("status") != "awaiting_computer_use":
        if isinstance(request_state, dict) and request_state.get("status") == "cancelled":
            await run_in_threadpool(approval_store.cancel_unconsumed_operations_for_request, existing["request_id"])
        return {"success": False, "status": "computer_use_session_not_active"}
    # Only Operations already bound by the trusted Task-level coordinator use
    # the Session feedback/replanning lifecycle. Legacy per-Operation records
    # retain their existing approval behavior.
    task_session_operation = (
        request_state.get("computer_use_enabled") is True
        and request_state.get("computer_use_operation_id") == operation_id
    )
    if (
        request_state.get("computer_use_enabled") is True
        and request_state.get("computer_use_operation_id") not in (None, operation_id)
    ):
        return {"success": False, "status": "computer_use_operation_scope_mismatch"}
    retry_rejection_event_found = False
    if (
        not task_session_operation
        and request_state.get("computer_use_enabled") is True
        and request_state.get("computer_use_operation_id") is None
        and payload.decision == "rejected"
        and existing.get("status") == "rejected"
    ):
        # Retry only from the complete, well-formed durable Session ledger.
        # TaskRunner independently revalidates the feedback digest before claim.
        session_store_for_retry = container.computer_use_session_store
        try:
            retry_rejection_event_found = await run_in_threadpool(
                _has_durable_approval_rejection_event,
                session_store_for_retry,
                request_state,
                existing["request_id"],
                operation_id,
            )
            task_session_operation = retry_rejection_event_found
        # Unexpected durable-ledger failures must remain a fail-closed API result.
        except Exception as exc:  # noqa: BLE001
            _logger.error(
                "COMPUTER_USE_APPROVAL_REJECTION_RETRY_LOOKUP_FAILED request_id=%s operation_id=%s error_type=%s",
                existing["request_id"],
                operation_id,
                type(exc).__name__,
            )
            return {"success": False, "status": "session_rejection_retry_unavailable"}
    if payload.visual_model_processing_consent and (
        request_state.get("provider") != existing.get("provider_id")
        or request_state.get("computer_use_model_id") != existing.get("model_id")
    ):
        return {
            "success": False,
            "status": "local_model_visual_processing_unavailable_for_provider",
        }
    if payload.visual_local_ocr_consent and (
        payload.decision != "approved" or not payload.visual_capture_consent
    ):
        return {
            "success": False,
            "status": "local_ocr_requires_visual_capture_consent",
        }
    if payload.visual_local_ocr_consent:
        definition = container.provider_registry.get(existing.get("provider_id", ""))
        if (
            definition is None
            or definition.provider_type is not ProviderType.LOCAL
            or definition.configuration.get("model_kind") != "ollama"
            or definition.configuration.get("model_id") != existing.get("model_id")
            or not definition.enabled
            or request_state.get("provider") != existing.get("provider_id")
            or request_state.get("computer_use_model_id") != existing.get("model_id")
        ):
            return {
                "success": False,
                "status": "local_ocr_unavailable_for_provider",
            }
    api_destination_digest = None
    if payload.visual_api_processing_consent:
        definition = container.provider_registry.get(existing.get("provider_id", ""))
        protocol = (
            definition.configuration.get("vision_protocol") or definition.configuration.get("protocol")
            if definition is not None else None
        )
        endpoint = definition.endpoint if definition is not None else None
        configured_body = (
            definition.configuration.get("body")
            if definition is not None else None
        )
        configured_models = {
            model for model in (
                definition.configuration.get("model_id") if definition is not None else None,
                configured_body.get("model") if isinstance(configured_body, dict) else None,
            )
            if isinstance(model, str) and model.strip()
        }
        api_destination_digest = _api_destination_digest(
            existing.get("provider_id"),
            existing.get("model_id"),
            protocol,
            endpoint,
        )
        if (
            not payload.visual_capture_consent
            or definition is None
            or definition.provider_type is not ProviderType.API
            or not definition.enabled
            or configured_models != {existing.get("model_id")}
            or api_destination_digest is None
            or not {"vision", "image-input"}.intersection(definition.capabilities)
            or not supports_api_vision(protocol, existing.get("model_id"))
            or request_state.get("provider") != existing.get("provider_id")
            or request_state.get("computer_use_model_id") != existing.get("model_id")
        ):
            return {
                "success": False,
                "status": "api_visual_processing_unavailable_for_provider_or_model",
            }
    if payload.decision == "approved" and not container.request_manager.bind_computer_use_operation(
        existing["request_id"],
        operation_id,
        provider_id=existing["provider_id"],
        model_id=existing["model_id"],
    ):
        return {"success": False, "status": "computer_use_operation_bind_rejected"}
    if payload.decision == "approved":
        request_state = container.request_manager.get(existing["request_id"])
        if not isinstance(request_state, dict):
            return {"success": False, "status": "request_state_unavailable"}
    try:
        record = await run_in_threadpool(
            approval_store.decide_operation,
            operation_id,
            approval_id=payload.approval_id,
            decision=payload.decision,
            expected_digest=payload.digest,
            request_id=existing["request_id"],
            conversation_id=payload.conversation_id,
            visual_capture_consent=payload.visual_capture_consent,
            visual_model_processing_consent=payload.visual_model_processing_consent,
            visual_api_processing_consent=payload.visual_api_processing_consent,
            visual_local_ocr_consent=payload.visual_local_ocr_consent,
            visual_api_destination_sha256=api_destination_digest,
        )
    except ApprovalNotFound:
        return {"success": False, "status": "not_found"}
    except ApprovalConflict as exc:
        return {"success": False, "status": "conflict", "message": str(exc)}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}

    if not task_session_operation:
        # Legacy per-Operation approval records are outside the Task-level
        # Session contract and retain their existing decision behavior.
        return {"success": True, "operation": record, "execution_enabled": _execution_enabled()}

    session_store = container.computer_use_session_store

    def persist_decision_event():
        session = session_store.find_by_request(existing["request_id"])
        if not isinstance(session, dict):
            raise TypeError("durable Computer Use Session is unavailable")
        assert_request_session_binding(request_state, session)
        event_payload = {
            "operation_id": operation_id,
            "decision": payload.decision,
            "operation_digest": record.get("operation_digest"),
        }
        if payload.decision == "rejected":
            event_payload["feedback"] = build_approval_rejection_feedback(session, record)
        return session_store.record_event(
            session["session_id"],
            expected_revision=session["revision"],
            event_type="ApprovalDecided",
            payload=event_payload,
            idempotency_key=f"approval-decided:{operation_id}:{payload.decision}",
        )

    try:
        current_operation = request_state.get("computer_use_operation_id")
        if current_operation == operation_id:
            allowed, _ = await run_in_threadpool(
                container.request_manager.run_if_operation_scope_active,
                existing["request_id"],
                operation_id,
                persist_decision_event,
            )
            if not allowed:
                return {"success": False, "status": "computer_use_operation_scope_rejected"}
        elif (
            current_operation is None
            and payload.decision == "rejected"
            and retry_rejection_event_found
        ):
            # The exact rejection event was already checked against the full
            # Session ledger above. TaskRunner performs the digest-bound check.
            pass
        else:
            return {"success": False, "status": "computer_use_operation_scope_rejected"}
    except Exception as exc:
        _logger.exception(
            "COMPUTER_USE_APPROVAL_SESSION_EVENT_FAILED request_id=%s operation_id=%s error_type=%s",
            existing["request_id"],
            operation_id,
            type(exc).__name__,
        )
        return {"success": False, "status": "session_decision_persistence_failed"}

    provider_feedback = None
    if payload.decision == "rejected":
        # Keep the Request Operation scope bound until TaskRunner atomically
        # releases it together with the digest-bound feedback dispatch claim.
        # Releasing here would create a crash window with no durable claim.
        try:
            from api.task import runner as task_runner

            provider_feedback = await task_runner.resume_computer_use_feedback(
                existing["request_id"],
                operation_id,
            )
        # Provider feedback dispatch is isolated from the already-persisted decision.
        except Exception as exc:  # noqa: BLE001
            _logger.error(
                "COMPUTER_USE_APPROVAL_REJECTION_FEEDBACK_FAILED request_id=%s operation_id=%s error_type=%s",
                existing["request_id"],
                operation_id,
                type(exc).__name__,
            )
            provider_feedback = {
                "success": False,
                "status": "feedback_dispatch_failed",
                "error_type": type(exc).__name__,
            }
    return {
        "success": True,
        "operation": record,
        "provider_feedback": provider_feedback,
        "execution_enabled": _execution_enabled(),
    }


@router.post("/operations/{operation_id}/text-inference")
async def infer_with_api_text(
    operation_id: str,
    payload: OperationApiTextRequest,
):
    """Resolve an approved target from AX text without sending image evidence."""
    try:
        operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if not isinstance(operation, dict):
        return {"success": False, "status": "not_found"}
    if (
        operation.get("status") not in {"approved", "executing"}
        or operation.get("operation_id") != operation_id
        or operation.get("request_id") != payload.request_id
        or operation.get("conversation_id") != payload.conversation_id
        or operation.get("approval_id") != payload.approval_id
        or operation.get("operation_digest") != payload.digest
        or conversation_store.find_request_conversation(payload.request_id)
        != payload.conversation_id
    ):
        return {"success": False, "status": "api_text_operation_mismatch"}
    request_state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("status") != "awaiting_computer_use"
        or request_state.get("computer_use_operation_id") != operation_id
        or request_state.get("provider") != operation.get("provider_id")
        or request_state.get("computer_use_model_id") != operation.get("model_id")
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    provider = container.provider_registry.get(operation.get("provider_id", ""))
    protocol = provider.configuration.get("vision_protocol") if provider is not None else None
    model_id = operation.get("model_id")
    body = provider.configuration.get("body") if provider is not None else None
    configured_models = {
        model for model in (
            provider.configuration.get("model_id") if provider is not None else None,
            body.get("model") if isinstance(body, dict) else None,
        )
        if isinstance(model, str) and model.strip()
    }
    if (
        provider is None
        or provider.provider_type is not ProviderType.API
        or not provider.enabled
        or configured_models != {model_id}
        or not supports_api_vision(protocol, model_id)
    ):
        return {"success": False, "status": "api_text_provider_or_model_not_supported"}
    try:
        credentials = container.provider_credential_resolver.resolve(provider).values
        result = await ApiVisionInferenceService().generate_text(
            protocol=protocol,
            model_id=model_id,
            endpoint=provider.endpoint or "",
            credentials=credentials,
            prompt=payload.prompt,
        )
    except ProviderCredentialResolutionError:
        return {"success": False, "status": "api_vision_credentials_unavailable"}
    except ApiVisionInferenceError as exc:
        return {"success": False, "status": str(exc)}
    return {"success": True, **result}


@router.post("/operations/{operation_id}/local-ocr")
async def infer_with_local_ocr(operation_id: str, payload: OperationLocalOCRRequest):
    """Run read-only local OCR over exact Operation-owned evidence and consent."""
    try:
        operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if not isinstance(operation, dict):
        return {"success": False, "status": "not_found"}
    envelope = operation.get("envelope")
    visual = envelope.get("visual_observation") if isinstance(envelope, dict) else None
    capture_consent = visual.get("desktop_consent") if isinstance(visual, dict) else None
    ocr_consent = visual.get("local_ocr_consent") if isinstance(visual, dict) else None
    scope = envelope.get("scope") if isinstance(envelope, dict) else None
    targets = scope.get("application_targets") if isinstance(scope, dict) else None
    if (
        operation.get("status") not in {"approved", "executing"}
        or operation.get("operation_id") != operation_id
        or operation.get("request_id") != payload.request_id
        or operation.get("conversation_id") != payload.conversation_id
        or operation.get("approval_id") != payload.approval_id
        or operation.get("operation_digest") != payload.digest
        or conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id
        or not isinstance(capture_consent, dict)
        or type(capture_consent.get("schema_version")) is not int
        or capture_consent.get("schema_version") != 1
        or capture_consent.get("granted") is not True
        or capture_consent.get("operation_id") != operation_id
        or capture_consent.get("request_id") != payload.request_id
        or capture_consent.get("conversation_id") != payload.conversation_id
        or capture_consent.get("source") != "authenticated_desktop_decision"
        or capture_consent.get("approved_proposal_digest") != operation.get("decision_request_digest")
        or capture_consent.get("capture_mode") != "one_shot"
        or type(capture_consent.get("max_frames")) is not int
        or capture_consent.get("max_frames") != 1
        or not isinstance(targets, list)
        or len(targets) != 1
        or not isinstance(targets[0], str)
        or not targets[0].strip()
        or capture_consent.get("target_application_id") != targets[0]
        or capture_consent.get("target_scope") != "unique_visible_application_window"
        or not isinstance(ocr_consent, dict)
        or type(ocr_consent.get("schema_version")) is not int
        or ocr_consent.get("schema_version") != 1
        or ocr_consent.get("granted") is not True
        or ocr_consent.get("source") != "authenticated_desktop_decision"
        or ocr_consent.get("operation_id") != operation_id
        or ocr_consent.get("request_id") != payload.request_id
        or ocr_consent.get("conversation_id") != payload.conversation_id
        or ocr_consent.get("approved_proposal_digest") != operation.get("decision_request_digest")
        or ocr_consent.get("provider_id") != operation.get("provider_id")
        or ocr_consent.get("model_id") != operation.get("model_id")
        or ocr_consent.get("destination") != "local_ocr"
    ):
        return {"success": False, "status": "local_ocr_consent_or_operation_mismatch"}

    provider = container.provider_registry.get(operation.get("provider_id", ""))
    if (
        provider is None
        or provider.provider_type is not ProviderType.LOCAL
        or provider.configuration.get("model_kind") != "ollama"
        or provider.configuration.get("model_id") != operation.get("model_id")
        or not provider.enabled
    ):
        return {"success": False, "status": "local_ocr_provider_unavailable"}

    request_state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("request_id") != payload.request_id
        or request_state.get("conversation_id") != payload.conversation_id
        or request_state.get("status") != "awaiting_computer_use"
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("computer_use_operation_id") != operation_id
        or request_state.get("provider") != operation.get("provider_id")
        or request_state.get("computer_use_model_id") != operation.get("model_id")
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    deadline_status = _operation_deadline_status(operation)
    if deadline_status is not None:
        return {"success": False, "status": deadline_status}

    metadata = visual_evidence_store.get_metadata(
        payload.evidence_ref,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        operation_digest=payload.digest,
    )
    if metadata is None or metadata.get("application_id") != targets[0]:
        return {"success": False, "status": "visual_evidence_not_available"}
    latest_operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    latest_request = container.request_manager.get(payload.request_id)
    if (
        not isinstance(latest_operation, dict)
        or latest_operation.get("status") not in {"approved", "executing"}
        or latest_operation.get("operation_id") != operation_id
        or latest_operation.get("request_id") != payload.request_id
        or latest_operation.get("conversation_id") != payload.conversation_id
        or latest_operation.get("approval_id") != payload.approval_id
        or latest_operation.get("operation_digest") != payload.digest
        or latest_operation.get("decision_request_digest") != operation.get("decision_request_digest")
        or not isinstance(latest_request, dict)
        or latest_request.get("request_id") != payload.request_id
        or latest_request.get("conversation_id") != payload.conversation_id
        or latest_request.get("status") != "awaiting_computer_use"
        or latest_request.get("computer_use_operation_id") != operation_id
        or latest_request.get("provider") != latest_operation.get("provider_id")
        or latest_request.get("computer_use_model_id") != latest_operation.get("model_id")
    ):
        return {"success": False, "status": "operation_or_request_changed"}
    deadline_status = _operation_deadline_status(latest_operation)
    if deadline_status is not None:
        return {"success": False, "status": deadline_status}

    if not visual_evidence_store.claim_local_ocr_attempt(
        payload.evidence_ref,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        operation_digest=payload.digest,
        application_id=targets[0],
    ):
        return {"success": False, "status": "local_ocr_attempt_already_consumed"}

    image = visual_evidence_store.get(
        payload.evidence_ref,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        operation_digest=payload.digest,
    )
    if image is None:
        return {"success": False, "status": "visual_evidence_not_available"}

    consent = {
        "granted": True,
        "source": "authenticated_desktop_decision",
        "operation_id": operation_id,
        "request_id": payload.request_id,
        "conversation_id": payload.conversation_id,
        "approved_proposal_digest": operation.get("decision_request_digest"),
        "provider_id": operation.get("provider_id"),
        "model_id": operation.get("model_id"),
        "destination": "local_ocr",
    }
    request_context_token = ProcessManager.set_request_id(payload.request_id)
    try:
        try:
            result = await run_in_threadpool(
                LocalOCRService(container.process_manager).recognize,
                image,
                consent=consent,
                operation_id=operation_id,
                request_id=payload.request_id,
                conversation_id=payload.conversation_id,
                approved_proposal_digest=operation.get("decision_request_digest"),
                provider_id=operation.get("provider_id"),
                model_id=operation.get("model_id"),
                deadline_epoch=(
                    datetime.fromisoformat(latest_operation["created_at"]).astimezone(UTC).timestamp()
                    + latest_operation["envelope"]["scope"]["deadline_seconds"]
                ),
            )
        except LocalOCRError as exc:
            return {"success": False, "status": str(exc)}
    finally:
        ProcessManager.reset_request_id(request_context_token)

    latest_operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    latest_request = container.request_manager.get(payload.request_id)
    if (
        not isinstance(latest_operation, dict)
        or latest_operation.get("status") not in {"approved", "executing"}
        or latest_operation.get("operation_id") != operation_id
        or latest_operation.get("request_id") != payload.request_id
        or latest_operation.get("conversation_id") != payload.conversation_id
        or latest_operation.get("approval_id") != payload.approval_id
        or latest_operation.get("operation_digest") != payload.digest
        or not isinstance(latest_request, dict)
        or latest_request.get("status") != "awaiting_computer_use"
        or latest_request.get("computer_use_enabled") is not True
        or latest_request.get("computer_use_operation_id") != operation_id
        or latest_request.get("provider") != latest_operation.get("provider_id")
        or latest_request.get("computer_use_model_id") != latest_operation.get("model_id")
    ):
        return {"success": False, "status": "operation_or_request_changed"}
    deadline_status = _operation_deadline_status(latest_operation)
    if deadline_status is not None:
        return {"success": False, "status": deadline_status}
    return {"success": True, "result": result.to_dict()}


@router.post("/operations/{operation_id}/vision-inference")
async def infer_with_api_vision(operation_id: str, payload: OperationApiVisionRequest):
    """Send only exact Operation-owned evidence to its explicitly consented API model."""
    try:
        operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if not isinstance(operation, dict):
        return {"success": False, "status": "not_found"}
    envelope = operation.get("envelope")
    visual = envelope.get("visual_observation") if isinstance(envelope, dict) else None
    capture_consent = visual.get("desktop_consent") if isinstance(visual, dict) else None
    api_consent = visual.get("api_model_consent") if isinstance(visual, dict) else None
    if (
        operation.get("status") not in {"approved", "executing"}
        or operation.get("operation_id") != operation_id
        or operation.get("request_id") != payload.request_id
        or operation.get("conversation_id") != payload.conversation_id
        or operation.get("approval_id") != payload.approval_id
        or operation.get("operation_digest") != payload.digest
        or conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id
        or not isinstance(capture_consent, dict)
        or capture_consent.get("granted") is not True
        or capture_consent.get("operation_id") != operation_id
        or capture_consent.get("request_id") != payload.request_id
        or capture_consent.get("conversation_id") != payload.conversation_id
        or not isinstance(api_consent, dict)
        or api_consent.get("granted") is not True
        or api_consent.get("source") != "authenticated_desktop_decision"
        or api_consent.get("operation_id") != operation_id
        or api_consent.get("request_id") != payload.request_id
        or api_consent.get("conversation_id") != payload.conversation_id
        or api_consent.get("approved_proposal_digest") != operation.get("decision_request_digest")
        or api_consent.get("provider_id") != operation.get("provider_id")
        or api_consent.get("model_id") != operation.get("model_id")
        or api_consent.get("destination") != "exact_api_provider_model"
    ):
        return {"success": False, "status": "api_visual_consent_or_operation_mismatch"}

    request_state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("status") != "awaiting_computer_use"
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("computer_use_operation_id") != operation_id
        or request_state.get("provider") != operation.get("provider_id")
        or request_state.get("computer_use_model_id") != operation.get("model_id")
    ):
        return {"success": False, "status": "computer_use_session_not_active"}

    deadline_status = _operation_deadline_status(operation)
    if deadline_status is not None:
        return {"success": False, "status": deadline_status}

    provider = container.provider_registry.get(operation.get("provider_id", ""))
    if provider is None or provider.provider_type is not ProviderType.API or not provider.enabled:
        return {"success": False, "status": "api_vision_provider_unavailable"}
    protocol = provider.configuration.get("vision_protocol")
    model_id = operation.get("model_id")
    endpoint = provider.endpoint or ""
    body = provider.configuration.get("body")
    configured_models = {
        model for model in (
            provider.configuration.get("model_id"),
            body.get("model") if isinstance(body, dict) else None,
        )
        if isinstance(model, str) and model.strip()
    }
    current_destination_digest = _api_destination_digest(
        operation.get("provider_id"), model_id, protocol, endpoint
    )
    if (
        not supports_api_vision(protocol, model_id)
        or configured_models != {model_id}
        or current_destination_digest is None
        or api_consent.get("destination_sha256") != current_destination_digest
    ):
        return {
            "success": False,
            "status": "api_vision_destination_changed_or_model_not_supported",
        }
    if not _api_vision_request_is_active(
        payload.request_id, operation_id, operation.get("provider_id"), model_id
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    deadline_status = _operation_deadline_status(operation)
    if deadline_status is not None:
        return {"success": False, "status": deadline_status}

    metadata = visual_evidence_store.get_metadata(
        payload.evidence_ref,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        operation_digest=payload.digest,
    )
    targets = envelope.get("scope", {}).get("application_targets") if isinstance(envelope.get("scope"), dict) else None
    if (
        metadata is None or not isinstance(targets, list) or len(targets) != 1
        or metadata.get("application_id") != targets[0]
    ):
        return {"success": False, "status": "visual_evidence_not_available"}
    image = visual_evidence_store.get(
        payload.evidence_ref,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        operation_digest=payload.digest,
    )
    if image is None:
        return {"success": False, "status": "visual_evidence_not_available"}
    try:
        credentials = container.provider_credential_resolver.resolve(provider).values

        # Re-read durable Operation and RequestState immediately before remote
        # image disclosure. Provider lookup, evidence access and credential
        # resolution may each take time while cancellation/deadline advances.
        latest_operation = await run_in_threadpool(
            approval_store.get_operation, operation_id
        )
        if (
            not isinstance(latest_operation, dict)
            or latest_operation.get("status") not in {"approved", "executing"}
            or latest_operation.get("operation_id") != operation_id
            or latest_operation.get("request_id") != payload.request_id
            or latest_operation.get("conversation_id") != payload.conversation_id
            or latest_operation.get("approval_id") != payload.approval_id
            or latest_operation.get("operation_digest") != payload.digest
        ):
            return {"success": False, "status": "operation_identity_or_state_mismatch"}
        deadline_status = _operation_deadline_status(latest_operation)
        if deadline_status is not None:
            return {"success": False, "status": deadline_status}
        if not _api_vision_request_is_active(
            payload.request_id,
            operation_id,
            latest_operation.get("provider_id"),
            latest_operation.get("model_id"),
        ):
            return {"success": False, "status": "computer_use_session_not_active"}

        result = await ApiVisionInferenceService().generate(
            protocol=protocol,
            model_id=model_id,
            endpoint=provider.endpoint or "",
            credentials=credentials,
            prompt=payload.prompt,
            image=image,
            media_type="image/png",
        )
    except ProviderCredentialResolutionError:
        return {"success": False, "status": "api_vision_credentials_unavailable"}
    except ApiVisionInferenceError as exc:
        return {"success": False, "status": str(exc)}
    return {"success": True, "model_id": model_id, "response": result["response"]}


@router.post("/operations/{operation_id}/observations")
async def observe_operation_api(operation_id: str, payload: OperationObservationRequest):
    """Run independent AX and optional one-shot visual observation under one approved Operation."""
    try:
        operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if operation is None:
        return {"success": False, "status": "not_found"}
    lifecycle = DualObservationLifecycle()
    request_state = container.request_manager.get(payload.request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("computer_use_operation_id") != operation_id
    ):
        return {"success": False, "status": "computer_use_session_not_active"}
    if request_state.get("status") == "cancelled":
        lifecycle.cancel()
        visual_evidence_store.clear_request(payload.request_id)
        container.computer_use_observation_registry.clear_request(payload.request_id)
        return {"success": False, "status": "cancelled", "lifecycle": lifecycle.to_dict()}
    if request_state.get("status") != "awaiting_computer_use":
        return {"success": False, "status": "computer_use_session_not_active"}
    if (
        operation.get("status") not in {"approved", "executing"}
        or operation.get("approval_id") != payload.approval_id
        or operation.get("operation_digest") != payload.digest
        or operation.get("request_id") != payload.request_id
        or operation.get("conversation_id") != payload.conversation_id
        or conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id
    ):
        return {"success": False, "status": "operation_identity_or_state_mismatch"}

    envelope = operation.get("envelope")
    scope = envelope.get("scope") if isinstance(envelope, dict) else None
    targets = scope.get("application_targets") if isinstance(scope, dict) else None
    if not isinstance(targets, list) or len(targets) != 1 or not isinstance(targets[0], str):
        return {"success": False, "status": "observation_requires_single_application_target"}
    application_id = targets[0]
    try:
        operation_deadline = datetime.fromisoformat(operation["created_at"]) + timedelta(
            seconds=scope["deadline_seconds"]
        )
    except (KeyError, TypeError, ValueError):
        return {"success": False, "status": "operation_deadline_invalid"}
    operation_remaining_seconds = (operation_deadline - datetime.now(UTC)).total_seconds()
    if operation_remaining_seconds < 1:
        lifecycle.expire()
        visual_evidence_store.clear_request(payload.request_id)
        container.computer_use_observation_registry.clear_request(payload.request_id)
        return {
            "success": False, "status": "operation_deadline_expired",
            "lifecycle": lifecycle.to_dict(),
        }
    visual_contract = envelope.get("visual_observation", {})
    consent = visual_contract.get("desktop_consent") if isinstance(visual_contract, dict) else None
    visual_result = {"status": "not_requested", "reference": None, "sha256": None, "expires_at": None}
    if (
        (payload.visual_image_base64 is not None) != (payload.visual_capture_status == "complete")
        or (payload.visual_window_id is not None) != (payload.visual_capture_status == "complete")
        or (payload.visual_window_frame is not None) != (payload.visual_capture_status == "complete")
    ):
        return {"success": False, "status": "visual_capture_payload_status_mismatch"}
    if payload.visual_capture_status != "not_requested":
        lifecycle.visual.transition("running")
        if not isinstance(consent, dict) or consent.get("granted") is not True:
            if payload.visual_image_base64 is not None:
                return {"success": False, "status": "visual_capture_consent_missing"}
            visual_result["status"] = "unavailable"
            visual_result["reason"] = "visual_capture_consent_missing"
            lifecycle.visual.transition("unavailable", metadata={"reason": "visual_capture_consent_missing"})
        elif (
            type(consent.get("schema_version")) is not int
            or consent.get("schema_version") != 1
            or consent.get("source") != "authenticated_desktop_decision"
            or consent.get("operation_id") != operation_id
            or consent.get("request_id") != payload.request_id
            or consent.get("conversation_id") != payload.conversation_id
            or consent.get("approved_proposal_digest") != operation.get("decision_request_digest")
            or consent.get("target_application_id") != application_id
            or consent.get("capture_mode") != "one_shot"
            or type(consent.get("max_frames")) is not int
            or consent.get("max_frames") != 1
            or type(consent.get("retention_seconds")) is not int
            or not 1 <= consent["retention_seconds"] <= 30
        ):
            return {"success": False, "status": "visual_capture_consent_scope_mismatch"}
        elif not visual_evidence_store.claim_capture_attempt(
            operation_id=operation_id,
            approval_id=payload.approval_id,
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            operation_digest=payload.digest,
            application_id=application_id,
            retention_seconds=max(1, min(900, int(operation_remaining_seconds))),
        ):
            visual_result.update({
                "status": "failed",
                "reason": "visual_capture_attempt_already_consumed",
            })
            lifecycle.visual.transition(
                "failed",
                metadata={"reason": "visual_capture_attempt_already_consumed"},
            )
        elif payload.visual_capture_status == "complete":
            if payload.visual_image_base64 is None:
                return {"success": False, "status": "visual_capture_bytes_missing"}
            try:
                image_bytes = base64.b64decode(payload.visual_image_base64, validate=True)
                retention_remaining = int(
                    (operation_deadline - datetime.now(UTC)).total_seconds()
                )
                if retention_remaining < 1:
                    visual_result.update({"status": "expired", "reason": "operation_deadline_expired"})
                    lifecycle.visual.transition("expired", metadata={"reason": "operation_deadline_expired"})
                    stored = None
                else:
                    stored = visual_evidence_store.put(
                        image_bytes,
                        operation_id=operation_id,
                        approval_id=payload.approval_id,
                        request_id=payload.request_id,
                        conversation_id=payload.conversation_id,
                        operation_digest=payload.digest,
                        application_id=application_id,
                        window_id=payload.visual_window_id,
                        window_frame=payload.visual_window_frame,
                        retention_seconds=min(consent["retention_seconds"], retention_remaining),
                    )
                if stored is not None:
                    visual_result.update({
                        "status": "complete",
                        "reference": stored["reference"],
                        "sha256": stored["sha256"],
                        "observed_at": stored["observed_at"],
                        "expires_at": stored["expires_at"],
                        "target_application_id": application_id,
                        "window_id": stored["window_id"],
                        "window_frame": stored["window_frame"],
                    })
                    lifecycle.visual.transition("complete", reference=stored["reference"], metadata={
                        "sha256": stored["sha256"], "target_application_id": application_id,
                        "window_id": stored["window_id"],
                        "window_frame": stored["window_frame"],
                        "observed_at": stored["observed_at"], "expires_at": stored["expires_at"],
                    })
            except (ValueError, TypeError, binascii.Error, VisualEvidenceValidationError):
                visual_result.update({"status": "failed", "reason": "visual_evidence_rejected"})
                lifecycle.visual.transition("failed", metadata={"reason": "visual_evidence_rejected"})
        else:
            visual_result["status"] = payload.visual_capture_status
            terminal = payload.visual_capture_status if payload.visual_capture_status in {
                "unavailable", "failed", "timed_out", "cancelled"
            } else "failed"
            lifecycle.visual.transition(terminal, metadata={"reason": "native_capture_" + terminal})

    ax_result = {"status": "not_requested", "reference": None}
    if payload.ax_requested:
        lifecycle.ax.transition("running")
        try:
            observer = MacOSAccessibilityObserver(container.process_manager)
            deadline = datetime.fromisoformat(operation["created_at"]) + timedelta(
                seconds=scope["deadline_seconds"]
            )
            remaining_seconds = (deadline - datetime.now(UTC)).total_seconds()
            if remaining_seconds <= 0:
                ax_result = {"status": "expired", "reference": None, "reason": "operation_deadline_expired"}
                remaining = 0
            else:
                remaining = max(1, min(15, int(remaining_seconds)))
            if remaining == 0:
                raise TimeoutError("Operation deadline expired")
            process_request_token = ProcessManager.set_request_id(payload.request_id)
            try:
                observation = await run_in_threadpool(
                    observer.observe, application_id=application_id, timeout_seconds=remaining
                )
            finally:
                ProcessManager.reset_request_id(process_request_token)
            if datetime.now(UTC) >= operation_deadline:
                raise TimeoutError("Operation deadline expired")
            raw_status = observation.get("status")
            ax_status = "complete" if raw_status == "complete" else (
                "partial" if raw_status == "truncated" else "unavailable"
            )
            observation_ref = None
            if raw_status in {"complete", "truncated"}:
                observation_ref = container.computer_use_observation_registry.register(
                    request_id=payload.request_id, observation=observation
                )
            lifecycle.ax.transition(
                "complete" if ax_status == "complete" else "partial" if ax_status == "partial" else "unavailable",
                reference=observation_ref,
                metadata={"application_id": application_id, "window_id": observation.get("window_id")},
            )
            ax_result = {
                "status": ax_status,
                "reference": observation_ref,
                "observed_at": observation.get("observed_at"),
                "application_id": observation.get("application_id"),
                "window_id": observation.get("window_id"),
                "process_id": observation.get("process_id"),
                "process_instance_id": observation.get("process_instance_id"),
                "text": observation.get("text", ""),
                "elements": observation.get("elements", []),
            }
        except TimeoutError:
            lifecycle.ax.transition("expired", metadata={"reason": "operation_deadline_expired"})
            ax_result = {"status": "expired", "reference": None, "reason": "operation_deadline_expired"}
        except RuntimeError as exc:
            detail = str(exc).lower()
            if "cancel" in detail:
                lifecycle.ax.transition("cancelled", metadata={"reason": "parent_request_cancelled"})
                ax_result = {"status": "cancelled", "reference": None, "reason": "parent_request_cancelled"}
            elif "timed out" in detail or "timeout" in detail:
                lifecycle.ax.transition("timed_out", metadata={"reason": "ax_observer_timeout"})
                ax_result = {"status": "timed_out", "reference": None, "reason": "ax_observer_timeout"}
            else:
                lifecycle.ax.transition("unavailable", metadata={"reason": "ax_observer_unavailable"})
                ax_result = {"status": "unavailable", "reference": None, "reason": "ax_observer_unavailable"}
        except (OSError, TypeError, ValueError):
            lifecycle.ax.transition("unavailable", metadata={"reason": "ax_observer_unavailable"})
            ax_result = {"status": "unavailable", "reference": None, "reason": "ax_observer_unavailable"}

    latest_request_state = container.request_manager.get(payload.request_id)
    if isinstance(latest_request_state, dict) and latest_request_state.get("status") == "cancelled":
        visual_evidence_store.clear_request(payload.request_id)
        container.computer_use_observation_registry.clear_request(payload.request_id)
        if lifecycle.ax.status in {"complete", "partial"}:
            lifecycle.ax.reference = None
            lifecycle.ax.metadata["suppressed_on_parent_cancel"] = True
        if lifecycle.visual.status == "complete":
            lifecycle.visual.reference = None
            lifecycle.visual.metadata["cleared_on_parent_cancel"] = True
        return {
            "success": False,
            "status": "cancelled",
            "ax": {"status": "cancelled", "reference": None},
            "visual": {"status": "cancelled", "reference": None},
            "lifecycle": lifecycle.to_dict(),
        }
    return {
        "success": True,
        "operation_id": operation_id,
        "operation_digest": payload.digest,
        "ax": ax_result,
        "visual": visual_result,
        "lifecycle": lifecycle.to_dict(),
    }


@router.post("/operations/{operation_id}/actions")
async def admit_operation_action_api(operation_id: str, payload: OperationActionAdmissionRequest):
    """Admit one narrowly supported Action under the approved Operation envelope."""
    action = ActionRequest(
        name="computer_use",
        request_id=payload.request_id,
        parameters={
            "action": payload.action,
            "parameters": payload.parameters,
            "timeout_seconds": 30,
            "destructive": False,
            "confirmation_required": False,
        },
    )
    result = await run_in_threadpool(
        admit_operation_action,
        action,
        operation_id=operation_id,
        approval_id=payload.approval_id,
        expected_digest=payload.digest,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
        idempotency_key=payload.idempotency_key,
        request_manager=container.request_manager,
        approval_store=approval_store,
        conversation_id_for_request=conversation_store.find_request_conversation,
        engine=container.computer_use_engine,
        native_input=container.computer_use_native_input,
    )
    return {
        "success": result.success,
        "status": result.status,
        "action": result.action,
        "reason": result.reason,
        "execution_enabled": _operation_execution_enabled(),
    }


@router.post("/operations/{operation_id}/actions/{action_id}/execute")
async def execute_operation_action_api(
    operation_id: str,
    action_id: str,
    payload: OperationActionExecutionApiRequest,
):
    """Execute one previously admitted Action through the trusted Backend consumer."""
    request = OperationActionExecutionRequest(
        operation_id=operation_id,
        action_id=action_id,
        approval_id=payload.approval_id,
        expected_operation_digest=payload.digest,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
    )
    result = await run_in_threadpool(operation_action_execution_use_case.execute, request)
    return {
        "success": result.status.value == "succeeded",
        "operation_id": result.operation_id,
        "action_id": result.action_id,
        "status": result.status.value,
        "result_code": result.result_code,
        "execution_enabled": _operation_execution_enabled(),
    }


@router.post("/operations/{operation_id}/actions/{action_id}/reconcile")
async def reconcile_operation_action_api(
    operation_id: str,
    action_id: str,
    payload: OperationActionExecutionApiRequest,
):
    """Reconcile an unknown dispatched Action using trusted read-only verification only."""
    try:
        operation = await run_in_threadpool(approval_store.get_operation, operation_id)
    except (TypeError, ValueError, OSError):
        return {"success": False, "status": "invalid_request"}
    if not isinstance(operation, dict):
        return {"success": False, "status": "not_found"}
    if (
        operation.get("approval_id") != payload.approval_id
        or operation.get("operation_digest") != payload.digest
        or operation.get("request_id") != payload.request_id
        or operation.get("conversation_id") != payload.conversation_id
    ):
        return {"success": False, "status": "operation_identity_mismatch"}
    if conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    request = OperationActionExecutionRequest(
        operation_id=operation_id,
        action_id=action_id,
        approval_id=payload.approval_id,
        expected_operation_digest=payload.digest,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
    )
    result = await run_in_threadpool(
        operation_action_execution_use_case.reconcile_unknown_action,
        request,
    )
    return {
        "success": result.status.value in {"succeeded", "failed"},
        "operation_id": result.operation_id,
        "action_id": result.action_id,
        "status": result.status.value,
        "result_code": result.result_code,
        "execution_enabled": _operation_execution_enabled(),
    }


@router.post("/operations/{operation_id}/finalize")
async def finalize_operation_api(
    operation_id: str,
    payload: OperationTerminalVerificationApiRequest,
):
    """Independently verify and durably finalize an Operation after its Actions."""
    request = OperationTerminalVerificationRequest(
        operation_id=operation_id,
        expected_operation_digest=payload.digest,
        request_id=payload.request_id,
        conversation_id=payload.conversation_id,
    )
    result = await run_in_threadpool(
        operation_terminal_verification_use_case.verify_and_finalize,
        request,
    )
    provider_feedback = None
    if result.status.value in {"succeeded", "failed"}:
        try:
            from api.task import runner as task_runner

            provider_feedback = await task_runner.resume_computer_use_feedback(
                payload.request_id,
                operation_id,
            )
        # Terminal verification is durable even if best-effort feedback dispatch fails.
        except Exception as exc:  # noqa: BLE001
            _logger.error(
                "COMPUTER_USE_PROVIDER_FEEDBACK_DISPATCH_FAILED request_id=%s operation_id=%s error_type=%s",
                payload.request_id,
                operation_id,
                type(exc).__name__,
            )
            provider_feedback = {
                "success": False,
                "status": "feedback_dispatch_failed",
                "error_type": type(exc).__name__,
            }
    return {
        "success": result.status.value == "succeeded",
        "operation_id": result.operation_id,
        "status": result.status.value,
        "result_code": result.result_code,
        "provider_feedback": provider_feedback,
        "execution_enabled": _operation_execution_enabled(),
    }


@router.post("/proposals")
async def create_proposal(payload: ProposalRequest):
    if payload.schema_version != 1:
        return {"success": False, "status": "unsupported_schema"}
    if payload.computer_use_enabled is not True:
        return {"success": False, "status": "computer_use_disabled"}
    try:
        conversation = conversation_store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_conversation_id"}
    if conversation is None:
        return {"success": False, "status": "not_found"}
    if conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(payload.request_id)
    if not isinstance(request_state, dict) or request_state.get("computer_use_enabled") is not True:
        return {"success": False, "status": "request_identity_invalid"}
    if request_state.get("status") == "cancelled":
        return {"success": False, "status": "request_cancelled"}
    if request_state.get("status") != "awaiting_computer_use":
        return {"success": False, "status": "computer_use_session_not_active"}
    # Never trust destination identity supplied by the proposal body.
    if (
        request_state.get("provider") != payload.provider_id
        or request_state.get("computer_use_model_id") != payload.model_id
    ):
        return {"success": False, "status": "request_destination_mismatch"}
    try:
        canonical = ActionProtocol.normalize_many_strict([{
            "name": "computer_use",
            "parameters": {
                "action": payload.action,
                "parameters": payload.parameters,
                "timeout_seconds": payload.timeout_seconds,
                "destructive": payload.action == ComputerUseAction.CLOSE_APPLICATION.value,
                "confirmation_required": payload.action == ComputerUseAction.CLOSE_APPLICATION.value,
            },
        }])[0]
        if canonical.name != "computer_use":
            return {"success": False, "status": "unsupported_action"}
        action = ComputerUseAction(canonical.parameters["action"])
    except (IndexError, KeyError, TypeError, ValueError):
        return {"success": False, "status": "unsupported_action"}
    canonical_parameters = dict(canonical.parameters["parameters"])
    registered_prompt = request_state.get("prompt")
    if action is ComputerUseAction.PRESS_KEY:
        if not proposal_matches_press_key_intent(
            registered_prompt,
            canonical_parameters.get("key"),
            canonical_parameters.get("target_application"),
        ):
            return {
                "success": False,
                "status": "denied",
                "reason": "press_key_does_not_match_explicit_user_intent",
            }
        # High-impact keys remain unavailable until a distinct second-confirmation
        # control is implemented in the Desktop approval surface.
        intent_key = requested_press_key_intent(registered_prompt)[0]
        if press_key_requires_stronger_confirmation(intent_key):
            return {
                "success": False,
                "status": "denied",
                "reason": "press_key_requires_separate_confirmation",
            }
        # Store the intent resolver's canonical spelling in the immutable digest.
        canonical_parameters["key"] = intent_key
    if action is ComputerUseAction.IMPORT_PAYLOAD:
        payload_source, payload_error = _validate_payload_import_binding(
            payload.request_id, registered_prompt, canonical_parameters
        )
        if payload_error is not None:
            return {"success": False, "status": "denied", "reason": payload_error}
        # Trusted request-owned envelope metadata, never Provider-authored.
        canonical_parameters["payload_source"] = payload_source
    if action is ComputerUseAction.LAUNCH_APPLICATION:
        proposed_application = payload.parameters.get("application")
        if not proposal_matches_launch_intent(registered_prompt, proposed_application):
            return {
                "success": False,
                "status": "denied",
                "reason": "launch_target_does_not_match_explicit_user_intent",
            }
    if action is ComputerUseAction.FOCUS_APPLICATION:
        registered_prompt = request_state.get("prompt")
        proposed_application = payload.parameters.get("application")
        if not proposal_matches_focus_intent(registered_prompt, proposed_application):
            return {
                "success": False,
                "status": "denied",
                "reason": "focus_target_does_not_match_explicit_user_intent",
            }
    if (
        action is ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS
        and (
            not proposal_matches_running_application_discovery_intent(registered_prompt)
            or canonical_parameters
        )
    ):
            return {
                "success": False,
                "status": "denied",
                "reason": "running_application_discovery_does_not_match_explicit_user_intent",
            }
    if (
        action is ComputerUseAction.OBSERVE_UI_TEXT
        and proposal_matches_running_application_discovery_intent(registered_prompt)
    ):
        # Older/local models may still emit a targeted OBSERVE_UI_TEXT proposal.
        # For an explicit global inventory request, ignore that model-selected
        # application and canonicalize to a target-free Backend Action.
        if (
            set(canonical_parameters) != {"application_id"}
            or not isinstance(canonical_parameters.get("application_id"), str)
            or not canonical_parameters["application_id"].strip()
            or len(canonical_parameters["application_id"]) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in canonical_parameters["application_id"])
        ):
            return {
                "success": False,
                "status": "denied",
                "reason": "running_application_discovery_proposal_shape_invalid",
            }
        action = ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS
        canonical_parameters = {}
    elif action is ComputerUseAction.OBSERVE_UI_TEXT:
        registered_prompt = request_state.get("prompt")
        if not proposal_matches_observation_intent(
            registered_prompt,
            payload.parameters.get("application_id"),
            payload.parameters.get("window_id"),
        ):
            return {
                "success": False,
                "status": "denied",
                "reason": "observation_target_does_not_match_explicit_user_intent",
            }
    binding_error = _validate_ui_target_binding(
        payload.request_id,
        action,
        canonical_parameters,
    )
    if binding_error is not None:
        return {"success": False, "status": "denied", "reason": binding_error}
    destructive = action is ComputerUseAction.CLOSE_APPLICATION
    request = ComputerUseRequest(
        action=action,
        parameters=canonical_parameters,
        timeout_seconds=canonical.parameters["timeout_seconds"],
        destructive=destructive,
        confirmation_required=destructive,
    )
    validation_error = container.computer_use_engine.validate_proposal_request(request)
    if validation_error is not None:
        return {"success": False, "status": "denied", "reason": validation_error}
    try:
        record = approval_store.create(
            request_id=payload.request_id,
            conversation_id=payload.conversation_id,
            provider_id=payload.provider_id,
            model_id=payload.model_id,
            action=action.value,
            parameters=canonical_parameters,
            timeout_seconds=payload.timeout_seconds,
            destructive=destructive,
            idempotency_key=payload.idempotency_key,
            reject_active_duplicate=action is ComputerUseAction.LAUNCH_APPLICATION,
        )
    except ApprovalConflict as exc:
        return {"success": False, "status": "conflict", "message": str(exc)}
    except (TypeError, ValueError) as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    # Recheck after persistence to close the race where cancellation wins
    # between the admission check and the durable proposal write.
    request_state = container.request_manager.get(payload.request_id)
    if not isinstance(request_state, dict) or request_state.get("computer_use_enabled") is not True:
        approval_store.cancel_unconsumed_for_request(payload.request_id)
        return {"success": False, "status": "request_identity_invalid"}
    if request_state.get("status") == "cancelled":
        approval_store.cancel_unconsumed_for_request(payload.request_id)
        return {"success": False, "status": "request_cancelled"}
    if request_state.get("status") != "awaiting_computer_use":
        approval_store.cancel_unconsumed_for_request(payload.request_id)
        return {"success": False, "status": "computer_use_session_not_active"}
    return JSONResponse(
        status_code=201,
        content={"success": True, "proposal": record, "execution_enabled": _execution_enabled()},
    )


class ExecuteProposalRequest(BaseModel):
    digest: str = Field(min_length=64, max_length=64)


@router.post("/proposals/{proposal_id}/execute")
async def execute_proposal(proposal_id: str, payload: ExecuteProposalRequest):
    """Execute one approved proposal under request-scoped admission and validation."""
    proposal = approval_store.get(proposal_id)
    if proposal is None:
        return {"success": False, "status": "not_found"}
    if proposal.get("status") != "approved":
        return {"success": False, "status": "conflict", "reason": "proposal_not_approved"}
    if proposal.get("digest") != payload.digest:
        return {"success": False, "status": "conflict", "reason": "proposal_digest_mismatch"}
    request_id = proposal.get("request_id")
    conversation_id = proposal.get("conversation_id")
    if not isinstance(request_id, str) or not isinstance(conversation_id, str):
        return {"success": False, "status": "conflict", "reason": "proposal_identity_invalid"}
    if conversation_store.find_request_conversation(request_id) != conversation_id:
        return {"success": False, "status": "conflict", "reason": "request_conversation_mismatch"}
    request = ComputerUseExecutionRequest(
        proposal_id=proposal_id,
        expected_digest=payload.digest,
        request_id=request_id,
        conversation_id=conversation_id,
        provider_id=proposal.get("provider_id"),
        model_id=proposal.get("model_id"),
    )
    result = await run_in_threadpool(execution_use_case.execute, request)
    return {
        "success": result.status.value == "succeeded",
        "proposal_id": result.proposal_id,
        "status": result.status.value,
        "result_code": result.result_code,
        "execution_id": getattr(result, "execution_id", None),
        "result_data": getattr(result, "result_data", None),
        "execution_enabled": _execution_enabled(),
    }


@router.post("/proposals/{proposal_id}/cancel")
async def cancel_proposal_execution(proposal_id: str):
    """Request termination of a currently tracked, approved OS helper process.

    This does not cancel RequestState admission or prove that an OS side effect
    was not already applied. The execution outcome remains unknown until the
    original worker persists its terminal result.
    """
    proposal = approval_store.get(proposal_id)
    if proposal is None:
        return {"success": False, "status": "not_found"}
    if proposal.get("status") != "executing":
        return {
            "success": False,
            "status": "conflict",
            "reason": "proposal_not_executing",
            "outcome": "unknown",
        }
    request_id = proposal.get("request_id")
    conversation_id = proposal.get("conversation_id")
    if (
        not isinstance(request_id, str)
        or not isinstance(conversation_id, str)
        or conversation_store.find_request_conversation(request_id) != conversation_id
    ):
        return {"success": False, "status": "conflict", "reason": "proposal_identity_invalid"}
    request_state = container.request_manager.get(request_id)
    if (
        not isinstance(request_state, dict)
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("computer_use_execution_admitted") is not True
    ):
        return {"success": False, "status": "conflict", "reason": "execution_admission_invalid"}
    cancellable_actions = {
        ComputerUseAction.LAUNCH_APPLICATION.value,
        ComputerUseAction.FOCUS_APPLICATION.value,
        ComputerUseAction.CLICK.value,
        ComputerUseAction.TYPE_TEXT.value,
        ComputerUseAction.PRESS_KEY.value,
        ComputerUseAction.OBSERVE_UI_TEXT.value,
        ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS.value,
        ComputerUseAction.IMPORT_PAYLOAD.value,
    }
    if proposal.get("action") not in cancellable_actions:
        return {
            "success": False,
            "status": "unsupported",
            "reason": "action_has_no_managed_cancellation_boundary",
            "outcome": "unknown",
        }
    confirmed = container.computer_use_engine.cancel(request_id)
    return {
        "success": confirmed is True,
        "status": "cancellation_confirmed" if confirmed is True else "cancellation_unconfirmed",
        "proposal_id": proposal_id,
        "outcome": "unknown",
    }


@router.get("/proposals/{proposal_id}/execution")
async def get_proposal_execution_status(proposal_id: str):
    execution_status = approval_store.get_execution_status(proposal_id)
    if execution_status is None:
        return {"success": False, "status": "not_found"}
    return {
        "success": True,
        "proposal_id": proposal_id,
        "status": execution_status.get("status"),
        "result_code": execution_status.get("execution_result_code"),
        "execution_id": execution_status.get("execution_id"),
        "result_data": execution_status.get("execution_result_data"),
        "started_at": execution_status.get("execution_started_at"),
        "finished_at": execution_status.get("execution_finished_at"),
        "execution_enabled": _execution_enabled(),
    }


@router.get("/proposals")
async def list_proposals(conversation_id: str):
    if len(conversation_id) != 32:
        return {"success": False, "status": "invalid_request"}
    try:
        conversation = conversation_store.get(conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if conversation is None:
        return {"success": False, "status": "not_found"}
    return {"success": True, "proposals": approval_store.list_for_conversation(conversation_id), "execution_enabled": _execution_enabled()}


@router.post("/proposals/{proposal_id}/decision")
async def decide_proposal(proposal_id: str, payload: DecisionRequest):
    existing = approval_store.get(proposal_id)
    if existing is None:
        return {"success": False, "status": "not_found"}
    if existing.get("conversation_id") != payload.conversation_id:
        return {"success": False, "status": "conversation_mismatch"}
    try:
        conversation = conversation_store.get(payload.conversation_id)
    except ValueError:
        return {"success": False, "status": "invalid_request"}
    if conversation is None:
        return {"success": False, "status": "not_found"}
    request_state = container.request_manager.get(existing.get("request_id"))
    if isinstance(request_state, dict) and request_state.get("status") == "cancelled":
        approval_store.cancel_unconsumed_for_request(existing.get("request_id"))
        return {"success": False, "status": "cancelled", "execution_enabled": _execution_enabled()}
    if not isinstance(request_state, dict) or request_state.get("status") != "awaiting_computer_use":
        return {"success": False, "status": "computer_use_session_not_active", "execution_enabled": _execution_enabled()}
    try:
        record = approval_store.decide(proposal_id, decision=payload.decision, expected_digest=payload.digest)
    except ApprovalNotFound:
        return {"success": False, "status": "not_found"}
    except ApprovalConflict as exc:
        return {"success": False, "status": "conflict", "message": str(exc)}
    except ValueError as exc:
        return {"success": False, "status": "invalid_request", "message": str(exc)}
    # CU-03 records a review decision only. Approval is not an execution trigger.
    return {"success": True, "proposal": record, "execution_enabled": _execution_enabled()}


class WorkspaceOperationDecisionRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=256, strict=True)
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)
    approval_id: str = Field(min_length=32, max_length=32, strict=True)
    operation_digest: str = Field(min_length=64, max_length=64, strict=True)
    decision: str = Field(pattern="^(approved|rejected)$")


class WorkspaceOperationListRequest(BaseModel):
    conversation_id: str = Field(min_length=32, max_length=32, strict=True)


@router.post("/workspace-operations/list")
async def list_workspace_operations(payload: WorkspaceOperationListRequest):
    """List only Workspace Operations belonging to one Conversation."""
    try:
        if conversation_store.get(payload.conversation_id) is None:
            return {"success": False, "status": "not_found"}
        records = await run_in_threadpool(
            workspace_operation_store.list_for_conversation, payload.conversation_id,
        )
    except (WorkspaceOperationError, OSError, ValueError):
        return {"success": False, "status": "workspace_operation_store_unavailable"}
    return {"success": True, "operations": records}


@router.post("/workspace-operations/{operation_id}/decision")
async def decide_workspace_operation(operation_id: str, payload: WorkspaceOperationDecisionRequest):
    """Record an independent explicit Workspace approval or rejection."""
    try:
        existing = await run_in_threadpool(workspace_operation_store.get, operation_id)
    except (WorkspaceOperationError, OSError, ValueError):
        return {"success": False, "status": "workspace_operation_unavailable"}
    if existing is None:
        return {"success": False, "status": "not_found"}
    if (
        existing.get("request_id") != payload.request_id
        or existing.get("conversation_id") != payload.conversation_id
        or existing.get("approval_id") != payload.approval_id
        or existing.get("operation_digest") != payload.operation_digest
    ):
        return {"success": False, "status": "workspace_operation_binding_mismatch"}
    if conversation_store.find_request_conversation(payload.request_id) != payload.conversation_id:
        return {"success": False, "status": "request_conversation_mismatch"}
    request_state = container.request_manager.get(payload.request_id)
    if (
        type(request_state) is not dict
        or request_state.get("request_id") != payload.request_id
        or request_state.get("conversation_id") != payload.conversation_id
        or request_state.get("computer_use_enabled") is not True
        or request_state.get("status") not in {"running", "awaiting_computer_use"}
    ):
        return {"success": False, "status": "request_not_active"}
    session = container.computer_use_session_store.get(existing["session_id"])
    deadline_value = session.get("deadline_at") if type(session) is dict else None
    try:
        session_deadline = datetime.fromisoformat(deadline_value)
        session_deadline_live = (
            session_deadline.tzinfo is not None
            and session_deadline.utcoffset() is not None
            and session_deadline.astimezone(UTC) > datetime.now(UTC)
        )
    except (AttributeError, TypeError, ValueError):
        session_deadline_live = False
    if (
        type(session) is not dict
        or session.get("session_id") != existing["session_id"]
        or session.get("request_id") != payload.request_id
        or session.get("conversation_id") != payload.conversation_id
        or session.get("provider_id") != existing.get("provider_id")
        or session.get("model_id") != existing.get("model_id")
        or request_state.get("provider") != existing.get("provider_id")
        or request_state.get("computer_use_model_id") != existing.get("model_id")
        or session.get("workspace_id") != existing.get("workspace_id")
        or session.get("status") != "active"
        or session.get("cancellation_state") != "not_cancelled"
        or not session_deadline_live
        or container.workspace_manager.get_workspace_identity() != existing.get("workspace_id")
    ):
        return {"success": False, "status": "workspace_session_scope_stale"}
    try:
        record = await run_in_threadpool(
            workspace_operation_store.decide, operation_id,
            approval_id=payload.approval_id, expected_digest=payload.operation_digest,
            request_id=payload.request_id, conversation_id=payload.conversation_id,
            decision=payload.decision,
        )
    except KeyError:
        return {"success": False, "status": "not_found"}
    except (WorkspaceOperationError, OSError, ValueError):
        return {"success": False, "status": "workspace_operation_decision_rejected"}
    return {"success": True, "operation": record}
