import asyncio
import logging
import threading
from dataclasses import fields, is_dataclass

from agent.actions.models import ActionExecutionResult, ActionRequest, ActionResult
from agent.actions.protocol import ActionProtocol
from agent.context.context_tracker import ContextTracker
from agent.context.memory_context_projection import MemoryContextProjection
from agent.context.project_context import ProjectContext
from agent.core.decision_aggregator import DecisionAggregator
from agent.core.memory_owner_scope import MemoryOwnerKind, MemoryOwnerScope
from agent.events.event_manager import event_manager
from agent.execution.coding_task_decomposer import CodingTaskDecomposer
from agent.execution.multi_provider_executor import MultiProviderExecutor
from agent.execution.provider_bridge import ProviderBridge
from agent.orchestrator import Orchestrator
from agent.process_manager import ProcessManager
from agent.project.project_manager import ProjectManager
from agent.providers.capability_profile_service import (
    default_capability_profile_service,
)
from agent.providers.health import ProviderHealthTracker
from agent.providers.quota import ProviderQuotaTracker
from agent.providers.registry import ProviderRegistry
from agent.providers.routing import TaskRouter, TaskRoutingRequirements
from agent.router.ai_router import AIRouter
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter


class _TransientExecutionContext:
    """Request-local execution metadata for Conversation and Ephemeral turns."""

    def __init__(self):
        self._data = {
            "project": {},
            "tasks": [],
            "decisions": [],
            "files_changed": [],
            "provider_history": [],
            "updated_at": None,
        }

    def add_task(self, task: str) -> None:
        return None

    def update_task(self, task_index, status, message, result, actions) -> None:
        return None

    def add_decision(self, decision: str) -> None:
        return None

    def add_file_change(self, file: str, action: str) -> None:
        return None

    def add_provider_event(self, provider: str, event: str) -> None:
        return None

    def get_context(self) -> dict:
        return self._data


class ExecutionEngine:

    _logger = logging.getLogger(__name__)

    def __init__(
        self,
        orchestrator: Orchestrator,
        context,
        process_manager: ProcessManager | None = None,
        semantic_analyzer: SemanticAnalyzer | None = None,
        provider_registry: ProviderRegistry | None = None,
        capability_profile_service=None,
        workspace_visibility_verifier=None,
    ):
        self.router = AIRouter()
        self.task_router = TaskRouter()
        self.provider_registry = provider_registry
        self.capability_profile_service = capability_profile_service or default_capability_profile_service()
        self.provider_health = ProviderHealthTracker()
        self.provider_quota = ProviderQuotaTracker()
        self.bridge = ProviderBridge(capability_profile_service=self.capability_profile_service)
        self.multi_provider_executor = MultiProviderExecutor(self.bridge)
        self.decision_aggregator = DecisionAggregator()
        self.semantic_analyzer = semantic_analyzer or SemanticAnalyzer()
        self.intent_converter = IntentConverter()
        self.action_mapper = ActionMapper()
        self.coding_task_decomposer = CodingTaskDecomposer()
        self.orchestrator = orchestrator
        self.process_manager = process_manager
        self.context = context
        self._project_contexts = {getattr(context, "project_id", "default"): context}
        self._project_contexts_lock = threading.RLock()
        self.workspace_visibility_verifier = workspace_visibility_verifier

    def _context_for_project(self, project_id: str):
        """Resolve durable execution history by owning Project, never by Provider."""
        project_id = ProjectManager._validate_project_id(project_id)
        if not isinstance(self.context, ProjectContext):
            # Preserve lightweight injected test/integration contexts.
            return self.context
        with self._project_contexts_lock:
            context = self._project_contexts.get(project_id)
            if context is None:
                context = ProjectContext(
                    project_id,
                    storage_path=str(self.context.store.base_path),
                )
                self._project_contexts[project_id] = context
            return context

    def delete_project_context(self, project_id: str, project_manager: ProjectManager) -> bool:
        """Delete a Project record while fencing cached and in-flight context writers."""
        project_id = ProjectManager._validate_project_id(project_id)
        if not isinstance(project_manager, ProjectManager):
            raise TypeError("project_manager must be a ProjectManager")
        with self._project_contexts_lock:
            context = self._project_contexts.pop(project_id, None)
            if isinstance(context, ProjectContext):
                context.invalidate()
            # Keep lookup/creation behind the same lock until the durable record
            # is gone, so a concurrent request cannot reload the record mid-delete.
            return project_manager.delete_project(project_id)

    @staticmethod
    def _is_response_only_intent(semantic_intent) -> bool:
        if isinstance(semantic_intent, dict):
            return semantic_intent.get("requires_execution") is False
        return getattr(semantic_intent, "requires_execution", None) is False

    def latch_cancellation(self, request_id: str) -> bool:
        """Synchronously fence new helpers and stop any active request-owned child."""
        if self.process_manager is None:
            # No local process can cross the native helper boundary in this composition.
            return True
        cancel_request = getattr(self.process_manager, "cancel_request", None)
        if not callable(cancel_request):
            return False
        return cancel_request(request_id) is True

    async def cancel(self, request_id: str) -> bool:
        """Cancel active local processes and the provider bridge request."""
        process_cancelled = False
        if self.process_manager is not None:
            cancel_request = getattr(self.process_manager, "cancel_request", None)
            if callable(cancel_request):
                process_cancelled = cancel_request(request_id) is True
            else:
                process_cancelled = self.process_manager.cancel(request_id) > 0
        provider_cancelled = await self.bridge.cancel(request_id)
        return process_cancelled or provider_cancelled

    async def continue_computer_use_provider_turn(
        self,
        provider_name: str,
        prompt: str,
        request_id: str,
        computer_use_tool_turn,
    ) -> dict:
        """Dispatch one bounded continuation turn without re-running Task intake.

        The RequestWorker owns Session iteration/interaction admission and may
        call this only after a trusted, read-only Tool Result has been produced.
        """
        if not isinstance(provider_name, str) or not provider_name.strip():
            raise ValueError("Computer Use continuation Provider identity is invalid")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Computer Use continuation prompt is invalid")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("Computer Use continuation Request identity is invalid")
        return await self.bridge.execute(
            provider_name,
            prompt,
            request_id,
            interaction_kind="execution",
            computer_use_tool_turn=computer_use_tool_turn,
        )

    async def execute(
        self,
        project_id: str | None,
        capability: str,
        task: str,
        request_id: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
        semantic_intent=None,
        computer_use_tool_turn=None,
        persist_project_context: bool = True,
        memory_owner_scope: MemoryOwnerScope | dict | None = None,
        provider_prompt: str | None = None,
    ) -> dict:
        if provider_prompt is not None and type(provider_prompt) is not str:
            raise TypeError("provider_prompt must be a string")
        owner_scope = MemoryContextProjection.execution_owner_scope(
            project_id,
            persist_project_context=persist_project_context,
            memory_owner_scope=memory_owner_scope,
        )
        response_only = self._is_response_only_intent(semantic_intent)
        if provider_prompt is not None and (
            owner_scope.kind is not MemoryOwnerKind.CONVERSATION or not response_only
        ):
            raise ValueError("Projected provider prompt requires a response-only Conversation owner")
        dispatch_prompt = task if provider_prompt is None else provider_prompt
        context = MemoryContextProjection.execution_context(
            owner_scope,
            project_context_resolver=self._context_for_project,
            transient_context_factory=_TransientExecutionContext,
        )
        context_tracker = ContextTracker(context)
        if response_only:
            # CHAT/QUESTION history is owned exclusively by ConversationStore.
            task_index = -1
        else:
            context_tracker.task_started(task)
            task_index = len(context.get_context()["tasks"]) - 1

        if computer_use_tool_turn is not None and provider_names is not None:
            return {
                "success": False,
                "project": project_id,
                "task": task,
                "status": "computer_use_multi_provider_route_rejected",
                "reason": "Computer Use Provider Tool turns require the exact single bound Provider",
                "context": context.get_context(),
            }

        if provider_names is not None:
            return await self._execute_multi_provider(
                project_id,
                capability,
                task,
                request_id,
                provider_names,
                task_index,
                context,
                response_only=response_only,
                provider_prompt=dispatch_prompt,
            )

        # Identify coding artifacts before local semantic resolution. These
        # requests have a canonical provider-to-artifact path and must not be
        # rejected by local file heuristics before the provider can generate
        # the requested source. Literal-content requests are intentionally
        # excluded by CodingTaskDecomposer and continue through local NLU.
        coding_plan = (
            self.coding_task_decomposer.decompose(task)
            if capability == "coding"
            else None
        )

        if (
            coding_plan is None
            and semantic_intent is not None
            and self._is_canonical_local_intent(semantic_intent)
        ):
            local_actions = self.action_mapper.map(semantic_intent)
            if local_actions:
                return await self._execute_actions(
                    project_id,
                    task,
                    request_id,
                    "local",
                    {"provider": provider_name or "local", "reason": "Handled by admitted Semantic Layer intent"},
                    local_actions,
                    task_index,
                    context,
                    {
                        "result": "",
                        "metadata": {},
                        "raw": None,
                        "semantic": semantic_intent,
                    },
                    "action_executed",
                    "local_execution_started",
                    "local execution completed",
                    "local action execution failed",
                    capability=capability,
                )

        if coding_plan is None and semantic_intent is None:
            try:
                # Request admission is local-only. Never ask a Provider to
                # classify the original user request or build its intent graph.
                local_actions, semantic_intent = self._build_local_actions(task)
            except Exception as exc:  # noqa: BLE001 - explicit Provider fallback covers any local resolver failure.
                if provider_name:
                    self._logger.warning(
                        "Local semantic resolution failed; continuing with explicit provider "
                        "request_id=%s provider=%s error=%s",
                        request_id,
                        provider_name,
                        exc,
                    )
                    local_actions, semantic_intent = [], None
                else:
                    context.update_task(
                        task_index,
                        "failed",
                        "local request resolution failed",
                        {"reason": str(exc)},
                        [],
                    )
                    return {
                        "success": False,
                        "project": project_id,
                        "task": task,
                        "status": "local_request_resolution_failed",
                        "reason": str(exc),
                        "route": {"provider": None, "reason": "local_request_resolution_failed"},
                        "context": context.get_context(),
                    }

            if local_actions and self._is_canonical_local_intent(semantic_intent):
                return await self._execute_actions(
                    project_id,
                    task,
                    request_id,
                    "local",
                    {"provider": provider_name or "local", "reason": "Handled by Semantic Layer"},
                    local_actions,
                    task_index,
                    context,
                    {
                        "result": "",
                        "metadata": {},
                        "raw": None,
                        "semantic": semantic_intent,
                    },
                    "action_executed",
                    "local_execution_started",
                    "local execution completed",
                    "local action execution failed",
                    capability=capability,
                )

        provider_task = (
            coding_plan.provider_prompt
            if coding_plan is not None
            else dispatch_prompt
        )

        if provider_name:
            route = {
                "provider": provider_name,
                "capability": capability,
                "task": task,
            }
            provider = provider_name
        else:
            route = self._select_provider(capability, request_id, task_index, context)
            if route["provider"] is None:
                context.update_task(task_index, "failed", "no provider available", {}, [])
                return {
                    "success": False,
                    "project": project_id,
                    "task": task,
                    "status": "no_provider_available",
                    "route": route,
                    "context": context.get_context(),
                }
            provider = route["provider"]

        if response_only:
            if computer_use_tool_turn is not None:
                return {
                    "success": False,
                    "project": project_id,
                    "task": task,
                    "status": "computer_use_tool_turn_requires_execution_route",
                    "reason": "Computer Use Tool turns require the validated execution route",
                    "route": route,
                    "context": context.get_context(),
                }
            self._logger.info(
                "LIFECYCLE provider_response_only START request_id=%s provider=%s",
                request_id,
                provider,
            )
            response_result = await self.bridge.respond(
                provider,
                dispatch_prompt,
                request_id,
            )
            status = "response_completed" if response_result.get("success") is True else "failed"
            await event_manager.publish({
                "type": "response_result_ready",
                "request_id": request_id,
                "provider": provider,
                "result": response_result,
            })
            return {
                "success": response_result.get("success") is True,
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": status,
                "route": route,
                "response": response_result,
            }

        self._logger.info(
            "LIFECYCLE provider_execution START request_id=%s provider=%s",
            request_id,
            provider,
        )
        context_tracker.provider_used(provider, "execution_started")
        await event_manager.publish({"type": "execution_started", "request_id": request_id, "provider": provider, "task": task})
        bridge_result = await self.bridge.execute(
            provider,
            provider_task,
            request_id,
            interaction_kind="execution",
            computer_use_tool_turn=computer_use_tool_turn,
        )
        self._logger.info(
            "LIFECYCLE provider_execution RESPONSE request_id=%s success=%s",
            request_id,
            bridge_result.get("success") if isinstance(bridge_result, dict) else None,
        )

        tool_call_admission = (
            bridge_result.get("tool_call_admission")
            if isinstance(bridge_result, dict)
            else None
        )
        if tool_call_admission is not None:
            # Preserve the typed admission receipt for RequestWorker. Dispatch
            # and lifecycle completion belong to its trusted consumer boundary.
            return {
                "success": True,
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "tool_call_admitted",
                "tool_call_admission": tool_call_admission,
                "route": route,
                "context": context.get_context(),
            }

        if not self._is_valid_provider_result(bridge_result, provider, request_id):
            failure = {
                "success": False,
                "provider": provider,
                "request_id": request_id,
                "reason": self._provider_result_failure_reason(bridge_result, provider, request_id),
                "result": "",
                "actions": [],
            }
            context.update_task(task_index, "failed", "provider result validation failed", failure, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": failure})
            return {"success": False, "project": project_id, "task": task, "provider": provider, "status": "failed", "route": route, "execution": failure, "context": context.get_context()}

        if bridge_result["success"] is not True:
            failure = {
                "success": False,
                "provider": provider,
                "request_id": request_id,
                "reason": bridge_result.get("reason", "Provider execution failed"),
                "result": self._json_safe(bridge_result["result"]),
                "actions": [],
                "metadata": self._json_safe(bridge_result.get("metadata", {})),
                "raw": self._json_safe(bridge_result.get("raw")),
                "semantic": self._json_safe(bridge_result.get("semantic")),
            }
            context.update_task(task_index, "failed", "provider execution failed", failure, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": failure})
            return {"success": False, "project": project_id, "task": task, "provider": provider, "status": "failed", "route": route, "execution": failure, "context": context.get_context()}

        provider_actions_payload = bridge_result["actions"]

        if coding_plan is not None and not provider_actions_payload:
            source = self.coding_task_decomposer.extract_source(
                bridge_result["result"],
                path=coding_plan.path,
                task=task,
            )
            if source is not None:
                provider_actions_payload = [{
                    "name": "create_file",
                    "parameters": {
                        "path": coding_plan.path,
                        "content": source,
                    },
                }]
                bridge_result = {
                    **bridge_result,
                    "semantic": {
                        **(bridge_result.get("semantic") or {}),
                        "intent": "coding_artifact_generation",
                        "requires_execution": True,
                        "metadata": {
                            **(bridge_result.get("semantic") or {}).get("metadata", {}),
                            "planned_path": coding_plan.path,
                            "decomposition": coding_plan.intent,
                            "source_extracted": True,
                        },
                    },
                }
            else:
                bridge_result = {
                    **bridge_result,
                    "semantic": {
                        **(bridge_result.get("semantic") or {}),
                        "intent": "coding_artifact_generation",
                        "requires_execution": True,
                        "metadata": {
                            **(bridge_result.get("semantic") or {}).get("metadata", {}),
                            "planned_path": coding_plan.path,
                            "decomposition": coding_plan.intent,
                            "source_extracted": False,
                        },
                    },
                    "non_executable_reason": "provider_response_not_executable",
                }

        try:
            provider_actions = ActionProtocol.normalize_many_strict(provider_actions_payload)
        except (TypeError, ValueError) as exc:
            failure = {
                "success": False,
                "provider": provider,
                "result": self._json_safe(bridge_result["result"]),
                "actions": [],
                "metadata": self._json_safe(bridge_result.get("metadata", {})),
                "raw": self._json_safe(bridge_result.get("raw")),
                "semantic": self._json_safe(bridge_result.get("semantic")),
                "reason": f"Invalid provider actions: {exc}",
            }
            context.update_task(task_index, "failed", "provider action validation failed", failure, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": failure})
            return {"success": False, "project": project_id, "task": task, "provider": provider, "status": "failed", "route": route, "execution": failure, "context": context.get_context()}

        return await self._execute_actions(project_id, task, request_id, provider, route, provider_actions, task_index, context, {"result": bridge_result["result"], "metadata": bridge_result.get("metadata", {}), "raw": bridge_result.get("raw"), "semantic": bridge_result.get("semantic")}, "response_action_executed", None, "provider execution completed", "provider action execution failed", capability=capability)

    def _select_provider(self, capability: str, request_id: str, task_index: int, context) -> dict:
        if self.provider_registry is None:
            return {
                "provider": None,
                "reason": "TaskRouter requires the runtime provider registry",
                "fallback": [],
            }

        providers = self.provider_registry.list(include_disabled=False)
        profiles = {}
        for provider in providers:
            try:
                profiles[provider.id] = self.capability_profile_service.initialize(provider)
            except (OSError, ValueError):
                self._logger.warning(
                    "Provider capability profile initialization failed provider_id=%s",
                    provider.id,
                    exc_info=True,
                )
                continue

        requirements = TaskRoutingRequirements(
            task_id=request_id,
            required_capabilities=(capability,),
            modality="text",
            complexity=0.5,
        )
        decision = self.task_router.route(
            requirements,
            providers,
            profiles,
            self.provider_health,
            self.provider_quota,
        )
        candidates = [
            {
                "provider": candidate.provider_id,
                "score": candidate.score,
                "capability_score": candidate.capability_score,
                "reliability": candidate.reliability,
                "latency_ms": candidate.latency_ms,
                "reasons": list(candidate.reasons),
            }
            for candidate in decision.candidates
        ]
        return {
            "provider": decision.selected_provider_id,
            "reason": (
                "TaskRouter selected the highest-scoring eligible provider"
                if decision.routable
                else decision.blocked_reason or "No eligible provider"
            ),
            "capability": capability,
            "candidates": candidates,
        }

    @staticmethod
    def _is_valid_provider_result(result, provider: str, request_id: str) -> bool:
        if not isinstance(result, dict):
            return False
        returned_provider = result.get("provider")
        returned_request_id = result.get("request_id")
        return (
            isinstance(returned_provider, str)
            and returned_provider == provider
            and isinstance(returned_request_id, str)
            and returned_request_id == request_id
            and isinstance(result.get("success"), bool)
            and isinstance(result.get("result"), str)
            and isinstance(result.get("actions"), list)
        )

    @classmethod
    def _provider_result_failure_reason(cls, result, provider: str, request_id: str) -> str:
        if not isinstance(result, dict):
            return "Invalid provider result"
        returned_provider = result.get("provider")
        if not isinstance(returned_provider, str) or returned_provider != provider:
            return "Provider identity mismatch"
        returned_request_id = result.get("request_id")
        if not isinstance(returned_request_id, str) or returned_request_id != request_id:
            return "Request identity mismatch"
        return "Invalid provider result"

    async def _execute_multi_provider(
        self,
        project_id: str | None,
        capability: str,
        task: str,
        request_id: str,
        provider_names: list[str],
        task_index: int,
        context,
        *,
        response_only: bool = False,
        provider_prompt: str | None = None,
    ) -> dict:
        unique_providers = list(dict.fromkeys(provider_names))
        route = {"strategy": "multi_provider", "capability": capability, "task": task, "providers": unique_providers}

        for provider in unique_providers:
            if not response_only:
                ContextTracker(context).provider_used(provider, "execution_started")
            await event_manager.publish({"type": "execution_started", "request_id": request_id, "provider": provider, "task": task, "strategy": "multi_provider"})

        execution = await self.multi_provider_executor.execute(
            unique_providers,
            task if provider_prompt is None else provider_prompt,
            request_id,
        )
        decision = self.decision_aggregator.aggregate(execution)

        if not decision.get("success", False):
            failure = {"success": False, "provider": None, "result": "", "actions": [], "metadata": {}, "candidate_results": decision.get("candidate_results", []), "reason": decision.get("reason", "Multi-provider decision failed")}
            if not response_only:
                context.update_task(task_index, "failed", "multi-provider decision failed", failure, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": None, "result": failure})
            result = {"success": False, "project": project_id, "task": task, "provider": None, "status": "failed", "route": route, "execution": failure, "decision": decision}
            if not response_only:
                result["context"] = context.get_context()
            return result

        selected_provider = decision.get("selected_provider")
        try:
            selected_actions = ActionProtocol.normalize_many_strict(decision.get("actions", []))
        except (TypeError, ValueError) as exc:
            failure = {"success": False, "provider": selected_provider, "result": decision.get("result", ""), "actions": [], "metadata": decision.get("metadata", {}), "reason": f"Invalid selected provider actions: {exc}"}
            if not response_only:
                context.update_task(task_index, "failed", "multi-provider action validation failed", failure, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": selected_provider, "result": failure})
            result = {"success": False, "project": project_id, "task": task, "provider": selected_provider, "status": "failed", "route": route, "execution": failure, "decision": decision}
            if not response_only:
                result["context"] = context.get_context()
            return result

        execution_result = {
            "result": decision.get("result", ""),
            "metadata": decision.get("metadata", {}),
            "raw": decision.get("raw"),
            "semantic": decision.get("semantic"),
        }
        if response_only:
            if selected_actions:
                return {
                    "success": False,
                    "project": project_id,
                    "task": task,
                    "provider": selected_provider,
                    "status": "response_only_actions_rejected",
                    "reason": "Response-only multi-provider requests cannot execute actions",
                    "route": route,
                }
            return {
                "success": True,
                "project": project_id,
                "task": task,
                "provider": selected_provider,
                "status": "response_completed",
                "route": route,
                "response": {
                    "success": True,
                    "provider": selected_provider,
                    "request_id": request_id,
                    "result": self._json_safe(execution_result["result"]),
                    "actions": [],
                    "metadata": self._json_safe(execution_result["metadata"]),
                    "raw": self._json_safe(execution_result["raw"]),
                    "semantic": self._json_safe(execution_result["semantic"]),
                },
                "decision": decision,
            }

        return await self._execute_actions(project_id, task, request_id, selected_provider, {**route, "selected_provider": selected_provider, "consensus": decision.get("consensus", False), "support": decision.get("support", 0)}, selected_actions, task_index, context, execution_result, "response_action_executed", None, "multi-provider execution completed", "multi-provider action execution failed", capability=capability)

    def _build_local_actions(self, task: str):
        semantic_intent = self.semantic_analyzer.analyze(task)
        structured_intent = self.intent_converter.convert(semantic_intent)
        actions = self.action_mapper.map(structured_intent)
        return actions, structured_intent

    @staticmethod
    def _is_canonical_local_intent(intent) -> bool:
        if isinstance(intent, dict):
            # Test/integration seams may provide the already-resolved local
            # semantic contract as a plain mapping. The actual action list is
            # validated separately by ActionProtocol and _execute_actions.
            return intent.get("requires_execution") is True
        metadata = getattr(intent, "metadata", {})
        return (
            getattr(intent, "requires_execution", False) is True
            and bool(getattr(intent, "operations", []))
            and (
                not isinstance(metadata, dict)
                or metadata.get("intent_resolution") in {None, "natural_language", "local_literal"}
            )
        )

    @staticmethod
    def _is_valid_action_result(result, request_id: str) -> bool:
        return (
            isinstance(result, ActionExecutionResult)
            and isinstance(result.request, ActionRequest)
            and isinstance(result.result, ActionResult)
            and isinstance(result.request_id, str)
            and result.request_id == request_id
            and isinstance(result.result.success, bool)
            and isinstance(result.result.message, str)
            and isinstance(result.result.data, dict)
        )

    async def _execute_actions(self, project_id: str | None, task: str, request_id: str, provider: str, route: dict, actions: list, task_index: int, context, execution_result: dict, event_type: str, started_event_type: str | None, completion_message: str, failure_message: str, capability: str | None = None) -> dict:
        if started_event_type:
            await event_manager.publish({"type": started_event_type, "request_id": request_id, "task": task})

        if not actions:
            semantic = execution_result.get("semantic")
            non_executable_reason = execution_result.get("non_executable_reason")
            coding_artifact_required = (
                capability == "coding"
                and self.coding_task_decomposer.decompose(task) is not None
            )
            explanation_only = (
                not coding_artifact_required
                and isinstance(semantic, dict)
                and semantic.get("requires_execution") is False
            )
            if explanation_only:
                execution = {
                    "success": True,
                    "provider": provider,
                    "result": self._json_safe(execution_result.get("result", "")),
                    "actions": [],
                    "metadata": self._json_safe(execution_result.get("metadata", {})),
                    "raw": self._json_safe(execution_result.get("raw")),
                    "semantic": self._json_safe(semantic),
                }
                context.update_task(
                    task_index,
                    "completed",
                    completion_message,
                    execution,
                    [],
                )
                await event_manager.publish(
                    {
                        "type": "execution_result_ready",
                        "request_id": request_id,
                        "provider": provider,
                        "result": execution,
                    }
                )
                return {
                    "success": True,
                    "project": project_id,
                    "task": task,
                    "provider": provider,
                    "status": "completed",
                    "route": route,
                    "execution": execution,
                    "context": context.get_context(),
                }

            execution = {
                "success": False,
                "provider": provider,
                "result": self._json_safe(execution_result.get("result", "")),
                "actions": [],
                "metadata": self._json_safe(execution_result.get("metadata", {})),
                "raw": self._json_safe(execution_result.get("raw")),
                "semantic": self._json_safe(semantic),
                "reason": non_executable_reason or "provider_response_not_executable",
            }
            context.update_task(
                task_index,
                "failed",
                failure_message,
                execution,
                [],
            )
            await event_manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": request_id,
                    "provider": provider,
                    "result": execution,
                }
            )
            return {
                "success": False,
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "failed",
                "route": route,
                "execution": execution,
                "context": context.get_context(),
            }

        try:
            action_results_raw = await asyncio.to_thread(
                self.orchestrator.execute,
                actions,
                request_id=request_id,
            )
        except Exception as exc:  # noqa: BLE001 - isolate arbitrary ActionExecutor runtime failures at the execution boundary.
            execution = {
                "success": False,
                "provider": provider,
                "result": self._json_safe(execution_result.get("result", "")),
                "actions": [],
                "metadata": self._json_safe(execution_result.get("metadata", {})),
                "raw": self._json_safe(execution_result.get("raw")),
                "semantic": self._json_safe(execution_result.get("semantic")),
                "reason": f"Orchestrator execution failed: {exc}",
            }
            context.update_task(task_index, "failed", failure_message, execution, [])
            await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": execution})
            return {"success": False, "project": project_id, "task": task, "provider": provider, "status": "failed", "route": route, "execution": execution, "context": context.get_context()}

        if not isinstance(action_results_raw, list):
            return await self._action_results_contract_failure(
                project_id, task, request_id, provider, route, task_index, context,
                execution_result, failure_message, "Invalid orchestrator result collection",
            )

        if not action_results_raw or len(action_results_raw) > len(actions):
            return await self._action_results_contract_failure(
                project_id, task, request_id, provider, route, task_index, context,
                execution_result, failure_message, "Invalid orchestrator result count",
            )

        if any(not self._is_valid_action_result(result, request_id) for result in action_results_raw):
            return await self._action_results_contract_failure(
                project_id, task, request_id, provider, route, task_index, context,
                execution_result, failure_message, "Invalid orchestrator action result or request identity",
            )

        action_results = []
        for executed in action_results_raw:
            request = executed.request
            result = executed.result
            if result.success:
                file_path = result.data.get("path")
                if file_path:
                    ContextTracker(context).file_changed(file_path, request.name)
            action_result = {"name": request.name, "success": result.success, "message": result.message, "data": self._json_safe(result.data)}
            action_results.append(action_result)
            if result.success:
                ContextTracker(context).decision(f"action executed: {request.name}")
            await event_manager.publish({"type": event_type, "request_id": request_id, "action": request.name, "success": result.success, "message": result.message})

        execution_success = all(executed.result.success for executed in action_results_raw)
        semantic = execution_result.get("semantic")
        semantic_metadata = (
            semantic.get("metadata", {})
            if isinstance(semantic, dict)
            else getattr(semantic, "metadata", {})
        )
        verification = None
        verification_reason = None
        if isinstance(semantic_metadata, dict) and (
            semantic_metadata.get("expected_file_contents")
            or semantic_metadata.get("ui_visibility_paths")
        ):
            expected_contents = semantic_metadata.get("expected_file_contents", {})
            expected_contents = expected_contents if isinstance(expected_contents, dict) else {}
            read_back = {}
            for executed in action_results_raw:
                if executed.request.name != "read_file" or not executed.result.success:
                    continue
                data = executed.result.data
                path = data.get("path") if isinstance(data, dict) else None
                actual = data.get("content") if isinstance(data, dict) else None
                if isinstance(path, str) and isinstance(actual, str):
                    read_back[path] = actual
            content_checks = {}
            for path, expected in expected_contents.items():
                actual = read_back.get(path)
                matches = isinstance(expected, str) and actual == expected
                content_checks[path] = {
                    "success": matches,
                    "read_back": actual is not None,
                    "exact_match": matches,
                }
                if not matches:
                    execution_success = False
            ui_paths = semantic_metadata.get("ui_visibility_paths", [])
            ui_paths = ui_paths if isinstance(ui_paths, list) else []
            verification = {
                "file_content": content_checks,
                "workspace_ui_visibility": {
                    "status": "not_verified" if ui_paths else "not_requested",
                    "paths": ui_paths,
                    "evidence": None,
                },
            }
            if ui_paths:
                if self.workspace_visibility_verifier is None:
                    visibility_result = {
                        "success": False,
                        "status": "not_verified",
                        "reason": "desktop_visibility_verifier_unavailable",
                    }
                else:
                    visibility_result = await self.workspace_visibility_verifier.verify(
                        request_id,
                        ui_paths,
                    )
                verification["workspace_ui_visibility"] = {
                    "status": visibility_result.get("status", "not_verified"),
                    "paths": ui_paths,
                    "evidence": visibility_result.get("evidence"),
                    "reason": visibility_result.get("reason"),
                    "reported_paths": visibility_result.get("reported_paths"),
                }
                if visibility_result.get("success") is not True:
                    execution_success = False
                    verification_reason = (
                        "Desktop did not provide complete, request-correlated "
                        "Workspace Explorer render evidence: "
                        f"{visibility_result.get('reason', 'verification_failed')}."
                    )
            if verification_reason is None and any(not item["success"] for item in content_checks.values()):
                verification_reason = "At least one file read-back did not exactly match the expected content."
        ContextTracker(context).provider_used(provider, "completed" if execution_success else "failed")
        execution = {"success": execution_success, "provider": provider, "result": self._json_safe(execution_result.get("result", "")), "actions": action_results, "metadata": self._json_safe(execution_result.get("metadata", {})), "raw": self._json_safe(execution_result.get("raw")), "semantic": self._json_safe(execution_result.get("semantic"))}
        if verification is not None:
            execution["verification"] = verification
        if verification_reason:
            execution["reason"] = verification_reason
        context.update_task(task_index, "completed" if execution_success else "failed", completion_message if execution_success else failure_message, execution, action_results)
        await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": execution})
        return {"success": execution_success, "project": project_id, "task": task, "provider": provider, "status": "completed" if execution_success else "failed", "route": route, "execution": execution, "context": context.get_context()}

    async def _action_results_contract_failure(self, project_id: str, task: str, request_id: str, provider: str, route: dict, task_index: int, context, execution_result: dict, failure_message: str, reason: str) -> dict:
        execution = {
            "success": False,
            "provider": provider,
            "result": self._json_safe(execution_result.get("result", "")),
            "actions": [],
            "metadata": self._json_safe(execution_result.get("metadata", {})),
            "raw": self._json_safe(execution_result.get("raw")),
            "semantic": self._json_safe(execution_result.get("semantic")),
            "reason": reason,
        }
        context.update_task(task_index, "failed", failure_message, execution, [])
        await event_manager.publish({"type": "execution_result_ready", "request_id": request_id, "provider": provider, "result": execution})
        return {"success": False, "project": project_id, "task": task, "provider": provider, "status": "failed", "route": route, "execution": execution, "context": context.get_context()}

    @staticmethod
    def _json_safe(value):
        if value is None:
            return None
        if is_dataclass(value):
            return {
                field.name: ExecutionEngine._json_safe(getattr(value, field.name))
                for field in fields(value)
            }
        if isinstance(value, dict):
            return {str(key): ExecutionEngine._json_safe(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [ExecutionEngine._json_safe(item) for item in value]
        if isinstance(value, set):
            return [ExecutionEngine._json_safe(item) for item in value]
        return value
