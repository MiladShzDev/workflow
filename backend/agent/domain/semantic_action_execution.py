"""Phase 19 Batch 7 boundary from structured Intelligence results to canonical Action execution."""

from __future__ import annotations

from typing import Any, Mapping

from agent.actions.executor import ActionExecutor
from agent.actions.models import ActionExecutionResult, ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.actions.validator import ActionValidator
from agent.semantic.action_mapper import ActionMapper
from agent.semantic.models import SemanticOperation, StructuredIntent
from agent.domain.provider_intelligence_assignment import StructuredIntelligenceResult


class StructuredIntelligenceActionExecutionBoundary:
    """Translate trusted structured result data into validated canonical Actions.

    The boundary does not select providers, mutate Workspace, or execute an
    Action directly. ActionValidator remains the policy gate and
    ActionExecutor remains the sole execution authority.
    """

    def __init__(
        self,
        *,
        action_mapper: ActionMapper,
        action_validator: ActionValidator,
        action_executor: ActionExecutor,
    ) -> None:
        if not isinstance(action_mapper, ActionMapper):
            raise TypeError("action_mapper must be an ActionMapper")
        if not isinstance(action_validator, ActionValidator):
            raise TypeError("action_validator must be an ActionValidator")
        if not isinstance(action_executor, ActionExecutor):
            raise TypeError("action_executor must be an ActionExecutor")
        self._action_mapper = action_mapper
        self._action_validator = action_validator
        self._action_executor = action_executor

    def prepare(
        self,
        result: StructuredIntelligenceResult,
        *,
        expected_task_id: str | None = None,
        expected_request_id: str | None = None,
    ) -> tuple[ActionRequest, ...]:
        self._validate_result_identity(
            result,
            expected_task_id=expected_task_id,
            expected_request_id=expected_request_id,
        )

        if not result.success:
            raise ValueError("cannot execute an unsuccessful Intelligence result")

        semantic = result.semantic
        if semantic is not None and not isinstance(semantic, Mapping):
            raise ValueError("result.semantic must be a mapping")

        operations: list[SemanticOperation] = []
        for index, raw_action in enumerate(result.actions):
            if not isinstance(raw_action, Mapping):
                raise ValueError(f"Invalid structured action at index {index}")

            name = raw_action.get("name", raw_action.get("action"))
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"Structured action name is required at index {index}")

            parameters = raw_action.get("parameters")
            if parameters is None:
                parameters = {
                    key: value
                    for key, value in raw_action.items()
                    if key not in {"name", "action"}
                }
            if not isinstance(parameters, Mapping):
                raise ValueError(
                    f"Structured action parameters must be a mapping at index {index}"
                )

            operations.append(
                SemanticOperation(
                    name=name,
                    parameters=dict(parameters),
                )
            )

        semantic_intent = "structured_result"
        requires_execution = bool(operations)
        if semantic is not None:
            declared_intent = semantic.get("intent", semantic_intent)
            if declared_intent is not None and not isinstance(declared_intent, str):
                raise ValueError("result.semantic.intent must be a string")
            if isinstance(declared_intent, str) and declared_intent.strip():
                semantic_intent = declared_intent.strip()

            declared_execution = semantic.get("requires_execution")
            if declared_execution is not None:
                if type(declared_execution) is not bool:
                    raise ValueError("result.semantic.requires_execution must be a boolean")
                if operations and not declared_execution:
                    raise ValueError(
                        "structured actions require semantic requires_execution=true"
                    )
                requires_execution = declared_execution

        intent = StructuredIntent(
            intent=semantic_intent,
            requires_execution=requires_execution,
            operations=operations,
            explanation=result.result,
            metadata=dict(semantic or {}),
        )
        mapped = self._action_mapper.map(intent)
        if len(mapped) != len(operations):
            raise ValueError("Semantic layer dropped a structured action")

        normalized = ActionProtocol.normalize_many_strict(mapped)
        if len(normalized) != len(operations):
            raise ValueError("ActionProtocol changed structured action cardinality")

        return tuple(normalized)

    def execute(
        self,
        result: StructuredIntelligenceResult,
        *,
        expected_task_id: str | None = None,
        expected_request_id: str | None = None,
    ) -> tuple[ActionExecutionResult, ...]:
        actions = self.prepare(
            result,
            expected_task_id=expected_task_id,
            expected_request_id=expected_request_id,
        )

        # Validate every action before executing the first one. This prevents
        # a later validation failure from causing a partial execution batch.
        for index, action in enumerate(actions):
            validation = self._action_validator.validate(action)
            if not validation.success:
                raise ValueError(
                    f"Action validation rejected index {index}: {validation.message}"
                )

        executions: list[ActionExecutionResult] = []
        for action in actions:
            execution_result = self._action_executor.execute(action)
            if not hasattr(execution_result, "success"):
                raise ValueError("ActionExecutor returned an invalid result")
            executions.append(
                ActionExecutionResult(
                    request=action,
                    result=execution_result,
                    request_id=result.request_id,
                )
            )
            if not execution_result.success:
                break

        return tuple(executions)

    @staticmethod
    def _validate_result_identity(
        result: StructuredIntelligenceResult,
        *,
        expected_task_id: str | None,
        expected_request_id: str | None,
    ) -> None:
        if not isinstance(result, StructuredIntelligenceResult):
            raise ValueError("result must be a StructuredIntelligenceResult")
        if expected_task_id is not None and result.task_id != expected_task_id:
            raise ValueError("structured result task_id does not match expected task")
        if expected_request_id is not None and result.request_id != expected_request_id:
            raise ValueError("structured result request_id does not match expected request")
