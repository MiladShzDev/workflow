import asyncio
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
from agent.runtime.autonomous_project_intent_integration import AutonomousProjectIntentIntegrationBoundary
from agent.runtime.generic_project_execution_application import GenericProjectExecutionApplicationBoundary


class TaskRunner:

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
        autonomous_project_intent_integration: AutonomousProjectIntentIntegrationBoundary | None = None,
        generic_project_execution_application: GenericProjectExecutionApplicationBoundary | None = None,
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
        self.autonomous_project_intent_integration = autonomous_project_intent_integration
        self.generic_project_execution_application = generic_project_execution_application

    async def queue(
        self,
        task: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
    ) -> dict[str, Any]:
        """Persist a request and start execution without blocking the HTTP request."""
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

        request_id = str(uuid.uuid4())
        request_provider = (
            ",".join(provider_names)
            if provider_names is not None
            else provider_name or "auto"
        )
        self.request_manager.create(request_id, request_provider, task)
        if not self.request_manager.update_status(request_id, "queued"):
            raise RuntimeError("Request could not transition to queued state")

        asyncio.create_task(
            self._run_queued(
                task,
                provider_name=provider_name,
                provider_names=provider_names,
                request_id=request_id,
            )
        )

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

    async def _run_queued(
        self,
        task: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
        *,
        request_id: str,
    ) -> None:
        try:
            await self.run(
                task,
                provider_name=provider_name,
                provider_names=provider_names,
                request_id=request_id,
            )
        except Exception as exc:
            self.request_manager.set_response(
                request_id,
                {
                    "success": False,
                    "status": "failed",
                    "reason": str(exc),
                },
            )

    async def run(
        self,
        task: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
        *,
        request_id: str | None = None,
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

        if request_id is None:
            request_id = str(uuid.uuid4())
            request_provider = (
                ",".join(provider_names)
                if provider_names is not None
                else provider_name or "auto"
            )
            self.request_manager.create(request_id, request_provider, task)
        elif self.request_manager.get(request_id) is None:
            raise RuntimeError("Queued request does not exist")

        if (
            self.autonomous_project_intent_integration is not None
            and self.generic_project_execution_application is not None
        ):
            autonomous = await self.autonomous_project_intent_integration.evaluate(
                request_id=request_id,
                task=task,
            )
            if autonomous.handled:
                if autonomous.error is not None or autonomous.proposal is None or autonomous.bootstrap is None:
                    reason = autonomous.error or "autonomous project planning failed"
                    self.request_manager.set_response(
                        request_id,
                        {"success": False, "status": "failed", "reason": reason},
                    )
                    state = self.request_manager.get(request_id) or {}
                    return {
                        "success": False,
                        "id": request_id,
                        "task": task,
                        "status": "failed",
                        "message": reason,
                        "created_at": state.get("created_at", datetime.now().isoformat()),
                        "data": state.get("response") if isinstance(state.get("response"), dict) else {},
                        "actions": [],
                    }

                try:
                    execution = await self.generic_project_execution_application.run(
                        plan=autonomous.proposal.project_plan,
                        model=autonomous.proposal.execution_model,
                        request_id=request_id,
                    )
                except Exception as exc:
                    reason = str(exc)
                    self.request_manager.set_response(
                        request_id,
                        {"success": False, "status": "failed", "reason": reason},
                    )
                    state = self.request_manager.get(request_id) or {}
                    return {
                        "success": False,
                        "id": request_id,
                        "task": task,
                        "status": "failed",
                        "message": reason,
                        "created_at": state.get("created_at", datetime.now().isoformat()),
                        "data": state.get("response") if isinstance(state.get("response"), dict) else {},
                        "actions": [],
                    }

                state = execution.execution.state
                response = {
                    "success": state.status.value == "completed",
                    "status": state.status.value,
                    "intent": {
                        "handled": True,
                        "decision": "propose",
                    },
                    "mission": {
                        "id": autonomous.proposal.mission.id,
                        "title": autonomous.proposal.mission.title,
                        "objective": autonomous.proposal.mission.objective,
                        "acceptance_criteria": list(autonomous.proposal.mission.acceptance_criteria),
                    },
                    "project": {
                        "id": autonomous.proposal.project.id,
                        "name": autonomous.proposal.project.name,
                        "workspace_id": autonomous.proposal.project.workspace_id,
                    },
                    "project_plan": {
                        "id": autonomous.proposal.project_plan.plan_id,
                        "task_graph_id": autonomous.proposal.project_plan.task_graph.id,
                        "task_ids": list(autonomous.proposal.project_plan.task_graph.task_ids),
                    },
                    "execution_model": {
                        "phase_ids": [phase.id for phase in autonomous.proposal.execution_model.phases],
                        "batch_ids": [batch.id for batch in autonomous.proposal.execution_model.batches],
                    },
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
                                "task_id": item.task_id,
                                "status": item.status.value,
                                "attempt_count": item.attempt_count,
                                "last_error": item.last_error,
                                "verification_status": item.verification_status.value,
                                "verification_reason": item.verification_reason,
                            }
                            for item in state.tasks
                        ],
                    },
                }
                self.request_manager.set_response(request_id, response)
                persisted = self.request_manager.get(request_id) or {}
                return {
                    "success": response["success"],
                    "id": request_id,
                    "task": task,
                    "status": response["status"],
                    "message": (
                        "Autonomous project execution completed and verified"
                        if response["success"]
                        else "Autonomous project execution failed"
                    ),
                    "created_at": persisted.get("created_at", datetime.now().isoformat()),
                    "data": response,
                    "actions": [],
                }

        if self.intent_integration is not None:
            intent_result = self.intent_integration.evaluate(
                request_id=request_id,
                task=task,
            )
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

                if self.project_mission_initialization is not None:
                    if self.project_execution_application is not None:
                        if not self.request_manager.update_status(request_id, "queued"):
                            raise RuntimeError("Request could not transition to queued state")
                        if not self.request_manager.update_status(request_id, "running"):
                            raise RuntimeError("Request could not transition to running state")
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

        submitted = await self._request_worker.submit(
            request_id=request_id,
            project_id="default",
            capability="coding",
            task=task,
            request_manager=self.request_manager,
            provider_name=provider_name,
            provider_names=provider_names,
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

    def cancel(self, request_id: str) -> bool:
        return self._request_worker.cancel(request_id, self.request_manager)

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
