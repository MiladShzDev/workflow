import json
import logging
import re
import uuid
from collections.abc import Mapping

from fastapi import APIRouter
from pydantic import BaseModel, Field

from agent.computer_use.session_domain import (
    build_provider_fingerprint,
    build_task_postcondition_manifest,
)
from agent.providers.models import ProviderType
from agent.task_runner import TaskRunner
from api.conversations import store as conversation_store
from core.agent_container import container

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
)


runner = TaskRunner(
    workspace_manager=container.workspace_manager,
    orchestrator=container.orchestrator,
    planner=container.action_planner,
    request_worker=container.request_worker,
    context=container.project_context,
    request_manager=container.request_manager,
    intent_integration=container.application_intent_integration,
    project_mission_initialization=container.project_mission_initialization,
    project_execution_application=container.project_execution_application,
    project_control_plane_materializer=container.project_control_plane_materializer,
    conversation_store=conversation_store,
    computer_use_session_store=container.computer_use_session_store,
)


class WorkspaceVisibilityEvidenceRequest(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    rendered_paths: list[str] = Field(min_length=1, max_length=64)


class HistoryMetadataRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    annotation: str | None = Field(default=None, max_length=2000)
    archived: bool | None = None


def _resolve_computer_use_provider_binding(provider_id: str) -> tuple[str, str] | None:
    """Resolve immutable Computer Use Provider/Model identity from trusted config."""
    provider = container.provider_registry.get(provider_id)
    if (
        provider is None
        or getattr(provider, "id", None) != provider_id
        or getattr(provider, "provider_type", None) not in (ProviderType.API, ProviderType.LOCAL)
        or getattr(provider, "enabled", None) is not True
    ):
        return None

    configuration = getattr(provider, "configuration", None)
    if not isinstance(configuration, Mapping):
        return None
    body = configuration.get("body")
    configured_models = {
        value
        for value in (
            configuration.get("model_id"),
            body.get("model") if isinstance(body, Mapping) else None,
        )
        if isinstance(value, str) and value.strip()
    }
    if len(configured_models) != 1:
        return None
    model_id = next(iter(configured_models))
    try:
        fingerprint = build_provider_fingerprint(provider, model_id)
    except (TypeError, ValueError):
        return None
    return model_id, fingerprint


@router.post("/task")
async def create_task(
    payload: dict,
):
    computer_use_enabled = payload.get("computer_use_enabled", False)
    computer_use_postconditions = payload.get("computer_use_postconditions")
    if type(computer_use_enabled) is not bool:
        return {
            "success": False,
            "status": "invalid_request",
            "error_code": "invalid_computer_use_flag",
            "message": "computer_use_enabled must be a boolean",
        }

    task = payload.get("task")
    if not isinstance(task, str) or not task.strip():
        return {
            "success": False,
            "status": "invalid_request",
            "error_code": "empty_task",
            "message": "task must be a non-empty string",
        }

    if computer_use_enabled:
        try:
            build_task_postcondition_manifest(task, computer_use_postconditions)
        except (TypeError, ValueError) as exc:
            return {
                "success": False, "status": "invalid_request",
                "error_code": "invalid_computer_use_postconditions",
                "message": str(exc),
            }
    elif computer_use_postconditions is not None:
        return {
            "success": False, "status": "invalid_request",
            "error_code": "computer_use_postconditions_require_computer_use",
            "message": "computer_use_postconditions require computer_use_enabled",
        }

    conversation_id = payload.get("conversation_id")
    project_id = payload.get("project_id")
    if conversation_id is not None and project_id is not None:
        return {
            "success": False,
            "status": "invalid_request",
            "error_code": "conflicting_memory_owner",
            "message": "conversation_id and project_id are mutually exclusive",
        }
    if project_id is not None:
        try:
            project_id = container.project_manager._validate_project_id(project_id)
        except (TypeError, ValueError):
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "invalid_project_id",
                "message": "project_id is invalid",
            }
        if not container.project_manager.exists(project_id):
            return {
                "success": False,
                "status": "not_found",
                "project_id": project_id,
            }
    if conversation_id is not None:
        if not isinstance(conversation_id, str) or not conversation_id.strip():
            return {"success": False, "status": "invalid_request", "error_code": "invalid_conversation_id", "message": "conversation_id must be a non-empty string"}
        try:
            conversation = conversation_store.get(conversation_id)
        except ValueError:
            return {"success": False, "status": "invalid_request", "error_code": "invalid_conversation_id", "message": "conversation_id is invalid"}
        if conversation is None:
            return {"success": False, "status": "not_found", "conversation_id": conversation_id}

    provider_name = payload.get("provider_name")
    provider_names = payload.get("provider_names")

    if provider_name is not None and (
        not isinstance(provider_name, str) or not provider_name.strip()
    ):
        return {
            "success": False,
            "status": "invalid_request",
            "error_code": "invalid_provider_name",
            "message": "provider_name must be a non-empty string",
        }

    if provider_names is not None:
        if not isinstance(provider_names, list):
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "invalid_provider_names_type",
                "message": "provider_names must be a list of strings",
            }

        if not provider_names or not all(
            isinstance(name, str) and name.strip()
            for name in provider_names
        ):
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "invalid_provider_names_values",
                "message": "provider_names must be a non-empty list of strings",
            }

    if provider_name is not None and provider_names is not None:
        return {
            "success": False,
            "status": "invalid_request",
            "error_code": "conflicting_provider_selection",
                "message": "provider_name and provider_names cannot be used together",
        }

    if computer_use_enabled:
        selected_provider_count = (
            1 if provider_name is not None else len(provider_names or [])
        )
        if selected_provider_count != 1:
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "computer_use_requires_one_provider",
                "message": "computer_use_enabled requires exactly one selected provider",
            }

    computer_use_provider_id = None
    computer_use_model_id = None
    computer_use_provider_fingerprint = None
    if computer_use_enabled:
        if conversation_id is None:
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "computer_use_requires_conversation",
                "message": "computer_use_enabled requires an existing conversation_id",
            }
        selected_provider_id = provider_name if provider_name is not None else provider_names[0]
        binding = _resolve_computer_use_provider_binding(selected_provider_id)
        if binding is None:
            return {
                "success": False,
                "status": "invalid_request",
                "error_code": "computer_use_provider_not_eligible",
                "message": "Computer Use requires one enabled API or local Provider with one unambiguous configured model and a valid endpoint identity",
            }
        computer_use_provider_id = selected_provider_id
        computer_use_model_id, computer_use_provider_fingerprint = binding

    request_id = str(uuid.uuid4())
    if conversation_id is not None:
        try:
            appended = conversation_store.append_message(conversation_id, "user", task.strip(), status="pending", request_id=request_id)
        except ValueError:
            return {"success": False, "status": "invalid_request", "error_code": "conversation_append_rejected", "message": "conversation message could not be attached"}
        if appended is None:
            return {"success": False, "status": "not_found", "conversation_id": conversation_id}

    runner_kwargs = {
        "provider_name": provider_name,
        "provider_names": provider_names,
        "computer_use_enabled": computer_use_enabled,
        "_request_id": request_id,
        "conversation_id": conversation_id,
        "project_id": project_id,
    }
    if computer_use_enabled:
        runner_kwargs["computer_use_postconditions"] = computer_use_postconditions
    if computer_use_enabled:
        runner_kwargs.update({
            "computer_use_provider_id": computer_use_provider_id,
            "computer_use_model_id": computer_use_model_id,
            "computer_use_provider_fingerprint": computer_use_provider_fingerprint,
        })
    return await runner.run(task, **runner_kwargs)


@router.get("/task/{request_id}/workspace-visibility")
async def get_workspace_visibility_challenge(request_id: str):
    state = runner.get_status(request_id)
    if state is None:
        return {"success": False, "status": "not_found", "request_id": request_id}
    if state.get("status") in runner.request_manager.TERMINAL_STATUSES:
        return {"success": True, "status": "not_pending", "request_id": request_id}
    challenge = container.workspace_visibility_verifier.get_challenge(request_id)
    if challenge is None:
        return {"success": True, "status": "not_pending", "request_id": request_id}
    return {"success": True, "status": "pending", "challenge": challenge}


@router.post("/task/{request_id}/workspace-visibility")
async def submit_workspace_visibility_evidence(
    request_id: str,
    payload: WorkspaceVisibilityEvidenceRequest,
):
    state = runner.get_status(request_id)
    if state is None:
        return {"success": False, "status": "not_found", "request_id": request_id}
    if state.get("status") in runner.request_manager.TERMINAL_STATUSES:
        return {
            "success": False,
            "status": "terminal",
            "reason": "request_already_terminal",
        }
    return container.workspace_visibility_verifier.submit_evidence(
        request_id,
        payload.token,
        payload.rendered_paths,
    )



def _cancel_unconsumed_computer_use_proposals(request_id: str, request_state: dict) -> int:
    """Reconcile pending approvals when their owning Chat request is cancelled."""
    if request_state.get("status") != "cancelled":
        return 0
    # Import lazily to keep the task runner independent of the approval API at
    # module initialization time. Both routes share the same durable store.
    from api.computer_use_approvals import (
        approval_store,
        visual_evidence_store,
        workspace_operation_store,
    )
    try:
        # Stop any request-owned helper process before releasing its evidence.
        # Latch cancellation even when no child is currently registered so
        # a concurrent Workspace test cannot spawn after Request cancellation.
        container.process_manager.cancel_request(request_id)
        cancelled = approval_store.cancel_unconsumed_for_request(request_id)
        cancelled += approval_store.cancel_unconsumed_operations_for_request(request_id)
        cancelled += workspace_operation_store.cancel_unconsumed_for_request(request_id)
        container.computer_use_observation_registry.clear_request(request_id)
        visual_evidence_store.clear_request(request_id)
        return cancelled
    except (TypeError, ValueError):
        logger.exception("COMPUTER_USE_APPROVAL_CANCELLATION_FAILED request_id=%s", request_id)
        return 0


def _terminal_response_text(request_state: dict) -> str | None:
    """Extract user-facing output, including typed Chat asset markers, recursively."""
    response = request_state.get("response")
    if response is None:
        response = request_state.get("data")

    def find_computer_use_tool_error(value) -> str | None:
        if not isinstance(value, dict):
            return None
        if value.get("reason") != "computer_use_tool_call_rejected":
            return None
        tool_result = value.get("tool_result")
        result = tool_result.get("result") if isinstance(tool_result, dict) else None
        error_code = result.get("error_code") if isinstance(result, dict) else None
        if isinstance(error_code, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,127}", error_code):
            return f"Computer Use tool call was rejected ({error_code})."
        return None

    detailed_tool_error = find_computer_use_tool_error(response)
    if detailed_tool_error:
        return detailed_tool_error

    def find_text(value, depth: int = 0) -> str | None:
        if depth > 8:
            return None
        if isinstance(value, str):
            return value.strip() or None
        if isinstance(value, dict):
            for key in (
                "result", "response", "execution", "data", "content", "text",
                "output", "message", "reason", "error",
            ):
                if key in value:
                    candidate = find_text(value[key], depth + 1)
                    if candidate:
                        return candidate
        return None

    text = find_text(response)
    if text:
        return text
    if isinstance(response, dict):
        return json.dumps(response, ensure_ascii=False, default=str)
    return None


def _persist_terminal_conversation_turn(request_id: str, request_state: dict) -> None:
    """Persist one terminal assistant turn; ConversationStore deduplicates retries."""
    conversation_id = conversation_store.find_request_conversation(request_id)
    if conversation_id is None:
        return
    status = request_state.get("status")
    if status not in runner.request_manager.TERMINAL_STATUSES:
        return
    text = _terminal_response_text(request_state)
    if not text:
        text = "درخواست با وضعیت نهایی " + str(status) + " خاتمه یافت."
    text = text[:100000]
    message_status = "complete" if status in {"completed", "complete", "succeeded"} else ("cancelled" if status == "cancelled" else "failed")
    conversation_store.set_request_message_status(request_id, "user", message_status)
    conversation_store.append_message(conversation_id, "assistant", text, status=message_status, request_id=request_id)


def reconcile_terminal_conversation_turns() -> int:
    """Reconcile all durable terminal Task states into conversations at startup.

    A process can stop after persisting any terminal Task state but before its
    assistant turn reaches ConversationStore. Reconcile every terminal state,
    not only restart-interrupted failures, so transcript consistency does not
    depend on a client polling Task status after the Backend restarts.
    """
    request_ids = list(runner.request_manager.requests)
    reconciled = 0
    for request_id in request_ids:
        try:
            state = runner.get_status(request_id)
            if (
                state is None
                or state.get("status") not in runner.request_manager.TERMINAL_STATUSES
            ):
                continue
            _cancel_unconsumed_computer_use_proposals(request_id, state)
            conversation_id = conversation_store.find_request_conversation(request_id)
            if conversation_id is None:
                continue
            _persist_terminal_conversation_turn(request_id, state)
            reconciled += 1
        except Exception:
            logger.exception("TERMINAL_CONVERSATION_RECONCILIATION_FAILED request_id=%s", request_id)
    return reconciled


@router.get("/task/{request_id}")
async def get_task_status(request_id: str):
    result = runner.get_status(request_id)
    if result is None:
        return {
            "success": False,
            "request_id": request_id,
            "status": "not_found",
            "message": "Task not found",
        }

    _cancel_unconsumed_computer_use_proposals(request_id, result)
    _persist_terminal_conversation_turn(request_id, result)
    return {
        "success": True,
        "request": result,
    }


@router.post("/task/{request_id}/cancel")
async def cancel_task(request_id: str):
    result = runner.get_status(request_id)
    if result is None:
        return {
            "success": False,
            "request_id": request_id,
            "status": "not_found",
            "message": "Task not found",
        }

    if result["status"] in runner.request_manager.TERMINAL_STATUSES:
        # A terminal Task may have been recovered after restart; reconcile its
        # conversation turn even when the caller retries cancellation instead
        # of reading the status endpoint.
        _cancel_unconsumed_computer_use_proposals(request_id, result)
        _persist_terminal_conversation_turn(request_id, result)
        return {
            "success": False,
            "request": result,
            "message": "Task is already in a terminal state",
        }

    cancelled = runner.cancel(request_id)
    from agent.inference.request_cancellation import cancel_local_inference_request
    local_inference_cancelled = (
        cancel_local_inference_request(request_id) if cancelled else False
    )
    updated = runner.get_status(request_id)
    invalidated_proposals = 0
    if updated is not None:
        invalidated_proposals = _cancel_unconsumed_computer_use_proposals(request_id, updated)
        _persist_terminal_conversation_turn(request_id, updated)
    return {
        "success": cancelled,
        "invalidated_computer_use_proposals": invalidated_proposals,
        "local_inference_cancelled": local_inference_cancelled,
        "request": updated,
        "message": "Task cancelled" if cancelled else "Task could not be cancelled",
    }


@router.get("/task")
async def get_task_history(
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
    include_archived: bool = False,
):
    try:
        tasks = runner.get_history(
            status=status,
            limit=limit,
            offset=offset,
            include_archived=include_archived,
        )
    except ValueError as exc:
        return {
            "success": False,
            "status": "invalid_request",
            "message": str(exc),
            "count": 0,
            "tasks": [],
        }

    return {
        "success": True,
        "count": len(tasks),
        "offset": offset,
        "limit": limit,
        "tasks": [
            {
                "id": task.get("request_id"),
                "task": task.get("prompt", ""),
                "status": task.get("status", "unknown"),
                "message": runner._message_for(task),
                "created_at": task.get("created_at"),
                "updated_at": task.get("updated_at"),
                "history": task.get("history", {}),
            }
            for task in tasks
        ],
    }


@router.patch("/task/{request_id}/history")
async def update_task_history_metadata(
    request_id: str,
    payload: HistoryMetadataRequest,
):
    values = payload.model_dump(exclude_unset=True)
    if not values:
        return {
            "success": False,
            "status": "invalid_request",
            "message": "At least one history metadata field is required",
        }

    if "title" in values and values["title"] is not None:
        values["title"] = values["title"].strip()
        if not values["title"]:
            return {
                "success": False,
                "status": "invalid_request",
                "message": "title must not be blank",
            }

    if "annotation" in values and values["annotation"] is not None:
        values["annotation"] = values["annotation"].strip()

    metadata = runner.update_history_metadata(request_id, **values)
    if metadata is None:
        return {
            "success": False,
            "status": "not_found",
            "message": "Task not found",
        }

    return {
        "success": True,
        "request_id": request_id,
        "history": metadata,
    }


@router.delete("/task/{request_id}/history")
async def delete_task_history_metadata(request_id: str):
    deleted = runner.delete_history_metadata(request_id)
    if not deleted:
        return {
            "success": False,
            "status": "not_found",
            "message": "Task not found",
        }

    return {
        "success": True,
        "request_id": request_id,
        "message": "Task removed from user history metadata; execution evidence remains immutable",
    }
