import asyncio
import logging
import traceback
import uuid
from datetime import datetime
from typing import Any

from agent.workspace import WorkspaceManager
from agent.orchestrator import Orchestrator
from agent.planner.planner import ActionPlanner
from agent.execution.request_worker import RequestWorker
from agent.context.project_context import ProjectContext
from agent.core.request_state import RequestStateManager
from agent.storage.history_metadata_store import HistoryMetadataStore
from agent.runtime.application_intent_integration import ApplicationIntentIntegrationBoundary
from agent.project.project_mission_initialization import ProjectMissionInitializationBoundary
from agent.runtime.project_execution_application import ProjectExecutionApplicationBoundary
from agent.execution.coding_task_decomposer import CodingTaskDecomposer


class TaskRunner:

    _logger = logging.getLogger(__name__)

    _EXPLICIT_PREFIXES = ("mission:", "project:")

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        orchestrator: Orchestrator,
        planner: ActionPlanner,
        request_worker: RequestWorker,
        context: ProjectContext,
        request_manager: RequestStateManager,
        history_metadata_store: HistoryMetadataStore | None = None,
        intent_integration: ApplicationIntentIntegrationBoundary | None = None,
        project_mission_initialization: ProjectMissionInitializationBoundary | None = None,
        project_execution_application: ProjectExecutionApplicationBoundary | None = None,
    ):
        self._workspace_manager = workspace_manager
        self._orchestrator = orchestrator
        self._planner = planner
        self._request_worker = request_worker
        self.context = context
        self.request_manager = request_manager
        self.history_metadata_store = history_metadata_store or HistoryMetadataStore()
        self.intent_integration = intent_integration
        self.project_mission_initialization = project_mission_initialization
        self.project_execution_application = project_execution_application
        self._coding_task_decomposer = CodingTaskDecomposer()
        self._background_runs: set[asyncio.Task] = set()
        self._deferred_runs: dict[str, asyncio.Task] = {}

    def _set_progress(self, request_id: str, progress_id: str, label: str, *, active: bool = True) -> None:
        self.request_manager.set_progress(request_id, progress_id, label, active=active)

    async def run(
        self,
        task: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
        *,
        _request_id: str | None = None,
        _deferred: bool = False,
    ) -> dict[str, Any]:
        task = task.strip()
        if not task:
            return {
                "success": False,
                "id": None,
                "task": "",
                "status": "failed",
                "message": "Task cannot be empty",
                "created_at": datetime.now().isoformat(),
                "data": {},
                "actions": [],
            }

        if provider_names is not None and provider_name is not None:
            return {
                "success": False,
                "id": None,
                "task": task,
                "status": "failed",
                "message": "provider_name and provider_names cannot be used together",
                "created_at": datetime.now().isoformat(),
                "data": {},
                "actions": [],
            }

        request_id = _request_id or str(uuid.uuid4())
        request_provider = (
            ",".join(provider_names)
            if provider_names is not None
            else provider_name or "auto"
        )
        self.request_manager.create(request_id, request_provider, task)

        # Provider-backed generic natural-language admission may take longer than
        # the HTTP submission SLA because it waits for a WebView provider. The
        # task endpoint must acknowledge acceptance before that work starts.
        # Explicit mission/project contracts keep their synchronous admission
        # semantics; generic requests are continued in a background coroutine.
        if self.intent_integration is not None and not _deferred:
            normalized = task.casefold()
            if not normalized.startswith(self._EXPLICIT_PREFIXES):
                background = asyncio.create_task(
                    self._run_deferred(
                        task=task,
                        provider_name=provider_name,
                        provider_names=provider_names,
                        request_id=request_id,
                    )
                )
                self._background_runs.add(background)
                self._deferred_runs[request_id] = background
                background.add_done_callback(
                    lambda completed, current_id=request_id: self._cleanup_deferred_run(
                        current_id,
                        completed,
                    )
                )
                state = self.request_manager.get(request_id) or {}
                return {
                    "success": True,
                    "id": request_id,
                    "task": task,
                    "status": "queued",
                    "message": "Task queued successfully",
                    "created_at": state.get(
                        "created_at",
                        datetime.now().isoformat(),
                    ),
                    "data": {},
                    "actions": [],
                }

        if self.intent_integration is not None:
            evaluate_async = getattr(self.intent_integration, "evaluate_async", None)
            if evaluate_async is not None:
                self._logger.info("LIFECYCLE semantic_admission START request_id=%s", request_id)
                self._set_progress(request_id, "semantic_admission", "در حال تحلیل درخواست و تشخیص هدف...")
                intent_result = await evaluate_async(
                    request_id=request_id,
                    task=task,
                )
                state = self.request_manager.get(request_id)
                if state is None:
                    self._logger.warning(
                        "LIFECYCLE semantic_admission late_result_ignored request_id=%s reason=request_missing",
                        request_id,
                    )
                    return {
                        "success": False,
                        "id": request_id,
                        "task": task,
                        "status": "failed",
                        "message": "Request state disappeared during semantic admission",
                        "created_at": datetime.now().isoformat(),
                        "data": {},
                        "actions": [],
                    }
                if state.get("status") in self.request_manager.TERMINAL_STATUSES:
                    response = state.get("response")
                    response_data = response if isinstance(response, dict) else {}
                    terminal_status = state.get("status", "failed")
                    self._logger.warning(
                        "LIFECYCLE semantic_admission late_result_ignored request_id=%s status=%s",
                        request_id,
                        terminal_status,
                    )
                    return {
                        "success": response_data.get("success") is True,
                        "id": request_id,
                        "task": task,
                        "status": terminal_status,
                        "message": (
                            response_data.get("reason")
                            or response_data.get("message")
                            or "Request reached a terminal state during semantic admission"
                        ),
                        "created_at": state.get("created_at", datetime.now().isoformat()),
                        "data": response_data,
                        "actions": [],
                    }
            else:
                intent_result = self.intent_integration.evaluate(
                    request_id=request_id,
                    task=task,
                )
            self._logger.info(
                "LIFECYCLE semantic_admission COMPLETE request_id=%s handled=%s kind=%s",
                request_id,
                intent_result.handled,
                getattr(intent_result, "kind", None),
            )
            self._set_progress(request_id, "semantic_admission", "در حال تحلیل درخواست و تشخیص هدف...", active=False)
            if intent_result.handled:
                summary = self.intent_integration.summarize(intent_result)
                decision_kind = intent_result.kind
                if decision_kind != "propose":
                    self.request_manager.set_response(
                        request_id,
                        {
                            "success": False,
                            "status": decision_kind or "rejected",
                            "reason": summary.get(
                                "reason",
                                "Intent decision did not authorize execution",
                            ),
                            "intent": summary,
                        },
                    )
                    state = self.request_manager.get(request_id) or {}
                    return {
                        "success": False,
                        "id": request_id,
                        "task": task,
                        "status": decision_kind or "rejected",
                        "message": summary.get(
                            "reason",
                            "Intent decision did not authorize execution",
                        ),
                        "created_at": state.get(
                            "created_at",
                            datetime.now().isoformat(),
                        ),
                        "data": state.get("response")
                        if isinstance(state.get("response"), dict)
                        else {},
                        "actions": [],
                    }

                self._logger.info(
                    "E2E PROVIDER_PLANNING request=%s intent=%s provider_plan=%s routing_requirements=%s",
                    request_id,
                    getattr(intent_result.resolved_intent, "value", intent_result.resolved_intent),
                    intent_result.provider_plan is not None,
                    intent_result.provider_plan.routing_requirements is not None
                    if intent_result.provider_plan is not None
                    else False,
                )
                if self.project_mission_initialization is not None:
                    if self.project_execution_application is not None:
                        if not self.request_manager.update_status(request_id, "queued"):
                            raise RuntimeError("Request could not transition to queued state")
                        if not self.request_manager.update_status(request_id, "running"):
                            raise RuntimeError("Request could not transition to running state")
                    self._set_progress(request_id, "project_initialization", "در حال آماده‌سازی پروژه و محیط کار...")
                    try:
                        initialization = self.project_mission_initialization.initialize(
                            plan=intent_result.plan,
                        )
                    except (TypeError, ValueError, OSError) as exc:
                        self.request_manager.set_response(
                            request_id,
                            {
                                "success": False,
                                "status": "failed",
                                "reason": str(exc),
                                "intent": summary,
                            },
                        )
                        state = self.request_manager.get(request_id) or {}
                        return {
                            "success": False,
                            "id": request_id,
                            "task": task,
                            "status": "failed",
                            "message": str(exc),
                            "created_at": state.get(
                                "created_at",
                                datetime.now().isoformat(),
                            ),
                            "data": state.get("response")
                            if isinstance(state.get("response"), dict)
                            else {},
                            "actions": [],
                        }

                    self._set_progress(request_id, "project_initialization", "در حال آماده‌سازی پروژه و محیط کار...", active=False)
                    response = {
                        "success": initialization.succeeded,
                        "status": "project_initialized" if initialization.succeeded else "failed",
                        "intent": summary,
                        "project": {
                            "id": initialization.project_id,
                            "workspace_id": initialization.workspace_id,
                            "initialized": initialization.project_initialized,
                            "lifecycle_stage": initialization.lifecycle_state.stage.value,
                        },
                    }
                    if not initialization.succeeded:
                        response["reason"] = initialization.failure_reason
                    elif self.project_execution_application is not None:
                        try:
                            execution = await self.project_execution_application.run(
                                plan=intent_result.plan,
                                request_id=request_id,
                                progress_callback=lambda task_id, label, active: self._set_progress(
                                    request_id, task_id, label, active=active
                                ),
                                routing_requirements=(
                                    intent_result.provider_plan.routing_requirements
                                    if intent_result.provider_plan is not None
                                    else None
                                ),
                            )
                        except (TypeError, ValueError, OSError, RuntimeError) as exc:
                            response = {
                                "success": False,
                                "status": "failed",
                                "intent": summary,
                                "project": response.get("project", {}),
                                "reason": str(exc),
                            }
                        else:
                            state = execution.execution.state
                            response = {
                                "success": state.status.value == "completed",
                                "status": state.status.value,
                                "intent": summary,
                                "project": response.get("project", {}),
                                "execution": {
                                    "plan_id": state.plan_id,
                                    "project_id": state.project_id,
                                    "workspace_id": state.workspace_id,
                                    "status": state.status.value,
                                    "verification_status": state.verification_status.value,
                                    "verification_reason": state.verification_reason,
                                    "recovery_attempts": state.recovery_attempts,
                                    "replan_attempts": state.replan_attempts,
                                    "tasks": [
                                        {
                                            "task_id": task_state.task_id,
                                            "status": task_state.status.value,
                                            "attempt_count": task_state.attempt_count,
                                            "last_error": task_state.last_error,
                                            "verification_status": task_state.verification_status.value,
                                            "verification_reason": task_state.verification_reason,
                                        }
                                        for task_state in state.tasks
                                    ],
                                },
                            }

                    self.request_manager.set_response(request_id, response)
                    state = self.request_manager.get(request_id) or {}
                    return {
                        "success": response["success"],
                        "id": request_id,
                        "task": task,
                        "status": response["status"],
                        "message": (
                            "Project execution completed and verified"
                            if response.get("status") == "completed"
                            else (
                                "Project mission initialized; execution remains pending"
                                if response.get("status") == "project_initialized"
                                else response.get("reason")
                                or initialization.failure_reason
                                or "Project execution failed"
                            )
                        ),
                        "created_at": state.get(
                            "created_at",
                            datetime.now().isoformat(),
                        ),
                        "data": response,
                        "actions": [],
                    }

                self.request_manager.set_response(
                    request_id,
                    {
                        "success": True,
                        "status": "intelligence_proposed",
                        "intent": summary,
                    },
                )
                state = self.request_manager.get(request_id) or {}
                return {
                    "success": True,
                    "id": request_id,
                    "task": task,
                    "status": "intelligence_proposed",
                    "message": (
                        "Intent accepted by Intelligence; execution awaits "
                        "the application workflow boundary"
                    ),
                    "created_at": state.get(
                        "created_at",
                        datetime.now().isoformat(),
                    ),
                    "data": state.get("response")
                    if isinstance(state.get("response"), dict)
                    else {},
                    "actions": [],
                }

        self._logger.info(
            "LIFECYCLE execution_submit START request_id=%s semantic_intent=%s",
            request_id,
            (
                intent_result.execution_intent is not None
                if self.intent_integration is not None
                else False
            ),
        )
        submitted = await self._request_worker.submit(
            request_id=request_id,
            project_id="default",
            capability=(
                "coding"
                if self._coding_task_decomposer.decompose(task) is not None
                else "text-generation"
            ),
            task=task,
            request_manager=self.request_manager,
            provider_name=provider_name,
            provider_names=provider_names,
            semantic_intent=(
                (
                    intent_result.execution_intent
                    if intent_result.execution_intent is not None
                    else intent_result.resolved_intent
                )
                if self.intent_integration is not None
                and not intent_result.handled
                else None
            ),
        )

        self._logger.info(
            "LIFECYCLE execution_submit COMPLETE request_id=%s submitted=%s",
            request_id,
            submitted,
        )

        if not submitted:
            self.request_manager.set_response(
                request_id,
                {
                    "success": False,
                    "status": "failed",
                    "reason": "Task could not be queued",
                },
            )
            state = self.request_manager.get(request_id) or {}
            return {
                "success": False,
                "id": request_id,
                "task": task,
                "status": state.get("status", "failed"),
                "message": "Task could not be queued",
                "created_at": state.get("created_at", datetime.now().isoformat()),
                "data": state.get("response") if isinstance(state.get("response"), dict) else {},
                "actions": [],
            }

        state = self.request_manager.get(request_id) or {}
        return {
            "success": True,
            "id": request_id,
            "task": task,
            "status": state.get("status", "queued"),
            "message": "Task queued successfully",
            "created_at": state.get("created_at", datetime.now().isoformat()),
            "data": {},
            "actions": [],
        }

    async def _run_deferred(
        self,
        *,
        task: str,
        provider_name: str | None,
        provider_names: list[str] | None,
        request_id: str,
    ) -> None:
        try:
            result = await self.run(
                task,
                provider_name=provider_name,
                provider_names=provider_names,
                _request_id=request_id,
                _deferred=True,
            )
            result_status = (
                result.get("status")
                if isinstance(result, dict)
                else "invalid_response"
            )
            if result_status in {"failed", "invalid_response"}:
                data = result.get("data") if isinstance(result, dict) else None
                self._logger.warning(
                    "LIFECYCLE deferred_task finished request_id=%s status=%s "
                    "response_keys=%s",
                    request_id,
                    result_status,
                    sorted(data.keys()) if isinstance(data, dict) else [],
                )
            else:
                self._logger.info(
                    "LIFECYCLE deferred_task finished request_id=%s status=%s",
                    request_id,
                    result_status,
                )
        except Exception as exc:
            # Log traceback locations and exception type, but not exception text:
            # provider/task errors may contain user input or other sensitive data.
            frames = [
                (frame.filename, frame.lineno, frame.name)
                for frame in traceback.extract_tb(exc.__traceback__)
            ]
            self._logger.error(
                "LIFECYCLE deferred_task exception request_id=%s "
                "exception_type=%s traceback_frames=%s",
                request_id,
                type(exc).__name__,
                frames,
            )
            recorded = self.request_manager.set_response(
                request_id,
                {
                    "success": False,
                    "status": "failed",
                    "reason": f"Deferred task execution failed: {exc}",
                },
            )
            state = self.request_manager.get(request_id) or {}
            self._logger.warning(
                "LIFECYCLE deferred_task failure_recorded request_id=%s "
                "recorded=%s final_status=%s",
                request_id,
                recorded,
                state.get("status", "unknown"),
            )

    def _cleanup_deferred_run(self, request_id: str, task: asyncio.Task) -> None:
        self._background_runs.discard(task)
        if self._deferred_runs.get(request_id) is task:
            self._deferred_runs.pop(request_id, None)
        if task.cancelled():
            self._logger.info(
                "LIFECYCLE deferred_task cancelled request_id=%s",
                request_id,
            )
            return
        exception = task.exception()
        if exception is not None:
            self._logger.error(
                "LIFECYCLE deferred_task unhandled_exception request_id=%s type=%s",
                request_id,
                type(exception).__name__,
            )

    def cancel(self, request_id: str) -> bool:
        cancelled = self._request_worker.cancel(request_id, self.request_manager)
        if not cancelled:
            return False

        deferred = self._deferred_runs.get(request_id)
        if deferred is not None and not deferred.done():
            self._logger.info(
                "LIFECYCLE deferred_task cancellation_requested request_id=%s",
                request_id,
            )
            deferred.cancel()
        return True

    def get_status(self, request_id: str) -> dict[str, Any] | None:
        state = self.request_manager.get(request_id)
        if state is None:
            return None

        response = state.get("response")
        data = response if isinstance(response, dict) else {}
        actions = []
        execution = data.get("execution") if isinstance(data, dict) else None
        if isinstance(execution, dict):
            actions = execution.get("actions", [])

        return {
            "id": request_id,
            "task": state.get("prompt", ""),
            "status": state.get("status", "unknown"),
            "message": self._message_for(state),
            "created_at": state.get("created_at"),
            "updated_at": state.get("updated_at"),
            "data": data,
            "actions": actions,
        }

    def _message_for(self, state: dict[str, Any]) -> str:
        status = state.get("status")
        if status == "queued":
            return "Task queued successfully"
        if status == "running":
            return "Task is running"
        if status == "completed":
            return "Task completed successfully"
        if status == "cancelled":
            return "Task cancelled"
        if status == "intelligence_proposed":
            return "Intent accepted by Intelligence; execution awaits the application workflow boundary"
        if status == "project_initialized":
            return "Project mission initialized; execution remains pending"
        if status == "clarify":
            response = state.get("response")
            if isinstance(response, dict):
                return str(response.get("reason") or "Clarification is required before execution")
            return "Clarification is required before execution"
        if status == "rejected":
            response = state.get("response")
            if isinstance(response, dict):
                return str(response.get("reason") or "Intent was rejected")
            return "Intent was rejected"
        if status == "failed":
            response = state.get("response")
            if isinstance(response, dict):
                return str(response.get("message") or response.get("error") or response.get("reason") or "Task execution failed")
            return "Task execution failed"
        return "Task status unavailable"

    def get_history(
        self,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
        include_archived: bool = False,
    ) -> list[dict[str, Any]]:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        if offset < 0:
            raise ValueError("offset must be non-negative")

        requests = self.request_manager.list_requests(
            status=status,
            limit=max(len(self.request_manager.requests), 1),
            offset=0,
        )
        visible: list[dict[str, Any]] = []
        for request in requests:
            request_id = request.get("request_id")
            if not isinstance(request_id, str) or not request_id:
                continue
            metadata = self.history_metadata_store.get(request_id)
            if metadata.get("deleted") is True:
                continue
            if metadata.get("archived") is True and not include_archived:
                continue
            item = dict(request)
            item["history"] = {
                "title": metadata.get("title"),
                "annotation": metadata.get("annotation"),
                "archived": metadata.get("archived") is True,
            }
            visible.append(item)

        return visible[offset : offset + limit]

    def update_history_metadata(
        self,
        request_id: str,
        *,
        title: str | None = None,
        annotation: str | None = None,
        archived: bool | None = None,
    ) -> dict[str, Any] | None:
        if self.request_manager.get(request_id) is None:
            return None
        metadata = self.history_metadata_store.get(request_id)
        if title is not None:
            metadata["title"] = title
        if annotation is not None:
            metadata["annotation"] = annotation
        if archived is not None:
            metadata["archived"] = archived
        metadata["deleted"] = False
        self.history_metadata_store.set(request_id, metadata)
        return metadata

    def delete_history_metadata(self, request_id: str) -> bool:
        if self.request_manager.get(request_id) is None:
            return False
        metadata = self.history_metadata_store.get(request_id)
        metadata["deleted"] = True
        self.history_metadata_store.set(request_id, metadata)
        return True
