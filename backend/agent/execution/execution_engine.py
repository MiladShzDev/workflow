from agent.events.event_manager import event_manager
from agent.execution.provider_bridge import ProviderBridge
from agent.execution.multi_provider_executor import MultiProviderExecutor
from agent.orchestrator import Orchestrator
from agent.router.ai_router import AIRouter
from agent.context.context_tracker import ContextTracker
from agent.semantic.analyzer import SemanticAnalyzer
from agent.semantic.intent_converter import IntentConverter
from agent.semantic.action_mapper import ActionMapper
from agent.actions.protocol import ActionProtocol
from agent.core.decision_aggregator import DecisionAggregator


class ExecutionEngine:

    def __init__(
        self,
        orchestrator: Orchestrator,
        context,
    ):
        self.router = AIRouter()
        self.bridge = ProviderBridge()
        self.multi_provider_executor = MultiProviderExecutor(
            self.bridge
        )
        self.decision_aggregator = DecisionAggregator()

        self.semantic_analyzer = SemanticAnalyzer()
        self.intent_converter = IntentConverter()
        self.action_mapper = ActionMapper()

        self.orchestrator = orchestrator
        self.context = context
        self.context_tracker = ContextTracker(context)

    async def execute(
        self,
        project_id: str,
        capability: str,
        task: str,
        request_id: str,
        provider_name: str | None = None,
        provider_names: list[str] | None = None,
    ) -> dict:

        context = self.context

        self.context_tracker.task_started(
            task
        )

        task_index = len(
            context.get_context()["tasks"]
        ) - 1

        if provider_names is not None:
            return await self._execute_multi_provider(
                project_id=project_id,
                capability=capability,
                task=task,
                request_id=request_id,
                provider_names=provider_names,
                task_index=task_index,
                context=context,
            )

        if provider_name is None:
            local_actions, semantic_intent = (
                self._build_local_actions(task)
            )

            if local_actions:
                return await self._execute_actions(
                    project_id=project_id,
                    task=task,
                    request_id=request_id,
                    provider="local",
                    route={
                        "provider": "local",
                        "reason": "Handled by Semantic Layer",
                    },
                    actions=local_actions,
                    task_index=task_index,
                    context=context,
                    execution_result={
                        "result": "",
                        "metadata": {},
                        "raw": None,
                        "semantic": semantic_intent,
                    },
                    event_type="action_executed",
                    started_event_type="local_execution_started",
                    completion_message="local execution completed",
                    failure_message="local action execution failed",
                )

        if provider_name:
            route = {
                "provider": provider_name,
                "capability": capability,
                "task": task,
            }

            provider = provider_name

        else:
            route = self.router.select_provider(
                capability,
                task,
            )

            if route["provider"] is None:
                context.update_task(
                    task_index,
                    "failed",
                    "no provider available",
                    {},
                    [],
                )

                return {
                    "project": project_id,
                    "task": task,
                    "status": "no_provider_available",
                    "route": route,
                    "context": context.get_context(),
                }

            provider = route["provider"]

        self.context_tracker.provider_used(
            provider,
            "execution_started",
        )

        await event_manager.publish(
            {
                "type": "execution_started",
                "request_id": request_id,
                "provider": provider,
                "task": task,
            }
        )

        bridge_result = await self.bridge.execute(
            provider,
            task,
            request_id,
        )

        if not bridge_result.get(
            "success",
            False,
        ):
            context.update_task(
                task_index,
                "failed",
                "provider execution failed",
                bridge_result,
                [],
            )

            return {
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "failed",
                "route": route,
                "execution": bridge_result,
                "context": context.get_context(),
            }

        provider_actions = bridge_result.get(
            "actions",
            []
        )

        provider_actions = ActionProtocol.normalize_many(
            provider_actions
        )

        return await self._execute_actions(
            project_id=project_id,
            task=task,
            request_id=request_id,
            provider=provider,
            route=route,
            actions=provider_actions,
            task_index=task_index,
            context=context,
            execution_result={
                "result": bridge_result.get(
                    "result",
                    "",
                ),
                "metadata": bridge_result.get(
                    "metadata",
                    {},
                ),
                "raw": bridge_result.get(
                    "raw",
                ),
                "semantic": bridge_result.get(
                    "semantic",
                ),
            },
            event_type="response_action_executed",
            started_event_type=None,
            completion_message="provider execution completed",
            failure_message="provider action execution failed",
        )

    async def _execute_multi_provider(
        self,
        project_id: str,
        capability: str,
        task: str,
        request_id: str,
        provider_names: list[str],
        task_index: int,
        context,
    ) -> dict:
        unique_providers = list(dict.fromkeys(provider_names))
        route = {
            "strategy": "multi_provider",
            "capability": capability,
            "task": task,
            "providers": unique_providers,
        }

        for provider in unique_providers:
            self.context_tracker.provider_used(
                provider,
                "execution_started",
            )

            await event_manager.publish(
                {
                    "type": "execution_started",
                    "request_id": request_id,
                    "provider": provider,
                    "task": task,
                    "strategy": "multi_provider",
                }
            )

        execution = await self.multi_provider_executor.execute(
            unique_providers,
            task,
            request_id,
        )

        decision = self.decision_aggregator.aggregate(
            execution
        )

        if not decision.get("success", False):
            failure = {
                "success": False,
                "provider": None,
                "result": "",
                "actions": [],
                "metadata": {},
                "candidate_results": decision.get(
                    "candidate_results",
                    [],
                ),
                "reason": decision.get(
                    "reason",
                    "Multi-provider decision failed",
                ),
            }

            context.update_task(
                task_index,
                "failed",
                "multi-provider decision failed",
                failure,
                [],
            )

            await event_manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": request_id,
                    "provider": None,
                    "result": failure,
                }
            )

            return {
                "project": project_id,
                "task": task,
                "provider": None,
                "status": "failed",
                "route": route,
                "execution": failure,
                "decision": decision,
                "context": context.get_context(),
            }

        selected_provider = decision.get(
            "selected_provider"
        )
        selected_actions = decision.get(
            "actions",
            [],
        )

        try:
            selected_actions = ActionProtocol.normalize_many_strict(
                selected_actions
            )
        except Exception as exc:
            failure = {
                "success": False,
                "provider": selected_provider,
                "result": decision.get(
                    "result",
                    "",
                ),
                "actions": [],
                "metadata": decision.get(
                    "metadata",
                    {},
                ),
                "reason": f"Invalid selected provider actions: {exc}",
            }

            context.update_task(
                task_index,
                "failed",
                "multi-provider action validation failed",
                failure,
                [],
            )

            await event_manager.publish(
                {
                    "type": "execution_result_ready",
                    "request_id": request_id,
                    "provider": selected_provider,
                    "result": failure,
                }
            )

            return {
                "project": project_id,
                "task": task,
                "provider": selected_provider,
                "status": "failed",
                "route": route,
                "execution": failure,
                "decision": decision,
                "context": context.get_context(),
            }

        return await self._execute_actions(
            project_id=project_id,
            task=task,
            request_id=request_id,
            provider=selected_provider,
            route={
                **route,
                "selected_provider": selected_provider,
                "consensus": decision.get(
                    "consensus",
                    False,
                ),
                "support": decision.get(
                    "support",
                    0,
                ),
            },
            actions=selected_actions,
            task_index=task_index,
            context=context,
            execution_result={
                "result": decision.get(
                    "result",
                    "",
                ),
                "metadata": decision.get(
                    "metadata",
                    {},
                ),
                "raw": None,
                "semantic": None,
            },
            event_type="response_action_executed",
            started_event_type=None,
            completion_message="multi-provider execution completed",
            failure_message="multi-provider action execution failed",
        )

    def _build_local_actions(
        self,
        task: str,
    ):
        semantic_intent = self.semantic_analyzer.analyze(
            task
        )

        structured_intent = self.intent_converter.convert(
            semantic_intent
        )

        actions = self.action_mapper.map(
            structured_intent
        )

        actions = ActionProtocol.normalize_many(
            actions
        )

        return actions, structured_intent

    async def _execute_actions(
        self,
        project_id: str,
        task: str,
        request_id: str,
        provider: str,
        route: dict,
        actions: list,
        task_index: int,
        context,
        execution_result: dict,
        event_type: str,
        started_event_type: str | None,
        completion_message: str,
        failure_message: str,
    ) -> dict:

        if started_event_type:
            await event_manager.publish(
                {
                    "type": started_event_type,
                    "request_id": request_id,
                    "task": task,
                }
            )

        if not actions:
            semantic = execution_result.get(
                "semantic"
            )

            explanation_only = (
                isinstance(semantic, dict)
                and semantic.get(
                    "requires_execution"
                ) is False
            )

            if explanation_only:
                execution = {
                    "success": True,
                    "provider": provider,
                    "result": self._json_safe(
                        execution_result.get(
                            "result",
                            "",
                        )
                    ),
                    "actions": [],
                    "metadata": self._json_safe(
                        execution_result.get(
                            "metadata",
                            {},
                        )
                    ),
                    "raw": self._json_safe(
                        execution_result.get(
                            "raw"
                        )
                    ),
                    "semantic": self._json_safe(
                        semantic
                    ),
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
                "result": execution_result.get(
                    "result",
                    "",
                ),
                "actions": [],
                "metadata": execution_result.get(
                    "metadata",
                    {},
                ),
                "raw": self._json_safe(
                    execution_result.get(
                        "raw"
                    )
                ),
                "semantic": self._json_safe(
                    semantic
                ),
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
                "project": project_id,
                "task": task,
                "provider": provider,
                "status": "failed",
                "route": route,
                "execution": execution,
                "context": context.get_context(),
            }

        action_results_raw = self.orchestrator.execute(
            actions
        )

        action_results = []

        for request, result in zip(
            actions,
            action_results_raw,
        ):
            if result.success:
                file_path = result.data.get(
                    "path"
                )

                if file_path:
                    self.context_tracker.file_changed(
                        file_path,
                        request.name,
                    )

            action_result = {
                "name": request.name,
                "success": result.success,
                "message": result.message,
                "data": self._json_safe(
                    result.data
                ),
            }

            action_results.append(
                action_result
            )

            await event_manager.publish(
                {
                    "type": event_type,
                    "request_id": request_id,
                    "action": request.name,
                    "success": result.success,
                    "message": result.message,
                }
            )

        execution_success = (
            len(action_results_raw) == len(actions)
            and all(
                result.success
                for result in action_results_raw
            )
        )

        execution = {
            "success": execution_success,
            "provider": provider,
            "result": self._json_safe(
                execution_result.get(
                    "result",
                    "",
                )
            ),
            "actions": action_results,
            "metadata": self._json_safe(
                execution_result.get(
                    "metadata",
                    {},
                )
            ),
            "raw": self._json_safe(
                execution_result.get(
                    "raw"
                )
            ),
            "semantic": self._json_safe(
                execution_result.get(
                    "semantic"
                )
            ),
        }

        context.update_task(
            task_index,
            (
                "completed"
                if execution_success
                else "failed"
            ),
            (
                completion_message
                if execution_success
                else failure_message
            ),
            execution,
            action_results,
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
            "project": project_id,
            "task": task,
            "provider": provider,
            "status": (
                "completed"
                if execution_success
                else "failed"
            ),
            "route": route,
            "execution": execution,
            "context": context.get_context(),
        }

    def _json_safe(self, value):
        if value is None:
            return None

        if isinstance(value, dict):
            return {
                str(key): self._json_safe(item)
                for key, item in value.items()
            }

        if isinstance(value, (list, tuple)):
            return [
                self._json_safe(item)
                for item in value
            ]

        if isinstance(value, set):
            return [
                self._json_safe(item)
                for item in value
            ]

        to_dict = getattr(
            value,
            "to_dict",
            None,
        )

        if callable(to_dict):
            return self._json_safe(
                to_dict()
            )

        if isinstance(
            value,
            (str, int, float, bool),
        ):
            return value

        return str(value)
