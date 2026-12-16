"""Read-only AX observation handler for the ADR-080 trusted Tool consumer."""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.observation_target_authorization import (
    ObservationTargetAuthorizationError,
    ObservationTargetAuthorizationResolver,
)
from agent.computer_use.observation_tool_result import (
    ObservationToolResultAssembler,
)
from agent.computer_use.provider_tool_contract import ProviderToolCall
from agent.computer_use.trusted_tool_consumer import (
    TrustedToolHandlerError,
    TrustedToolHandlerResult,
)
from agent.core.request_state import RequestStateManager
from agent.process_manager import ProcessManager


class ObservationToolHandlerError(TrustedToolHandlerError):
    """A read-only application observation cannot be completed safely."""


class ObservationToolHandler:
    """Capture one fresh AX snapshot and return only its bounded projection."""

    def __init__(
        self,
        *,
        request_state_manager: RequestStateManager,
        observer: MacOSAccessibilityObserver,
        observation_registry: ObservationSnapshotRegistry,
        target_authorization: ObservationTargetAuthorizationResolver,
        result_assembler: ObservationToolResultAssembler,
    ) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        if not isinstance(observer, MacOSAccessibilityObserver):
            raise TypeError("observer must be a MacOSAccessibilityObserver")
        if not isinstance(observation_registry, ObservationSnapshotRegistry):
            raise TypeError("observation_registry must be an ObservationSnapshotRegistry")
        if not isinstance(target_authorization, ObservationTargetAuthorizationResolver):
            raise TypeError("target_authorization must be an ObservationTargetAuthorizationResolver")
        if not isinstance(result_assembler, ObservationToolResultAssembler):
            raise TypeError("result_assembler must be an ObservationToolResultAssembler")
        self._requests = request_state_manager
        self._observer = observer
        self._observations = observation_registry
        self._target_authorization = target_authorization
        self._assembler = result_assembler

    def __call__(
        self,
        call: ProviderToolCall,
        session: Mapping[str, Any],
    ) -> TrustedToolHandlerResult:
        if not isinstance(call, ProviderToolCall) or call.tool_name != "observe_application":
            raise ObservationToolHandlerError("unsupported_observation_tool")
        if not isinstance(session, Mapping):
            raise ObservationToolHandlerError("session_binding_invalid")

        request_id = session.get("request_id")
        arguments = call.to_dict()["arguments"]
        if set(arguments) != {"application_id"}:
            raise ObservationToolHandlerError("observation_arguments_invalid")
        application_id = arguments.get("application_id")
        if (
            type(application_id) is not str
            or not application_id.strip()
            or application_id != application_id.strip()
            or len(application_id) > 256
        ):
            raise ObservationToolHandlerError("observation_target_invalid")
        try:
            allowed_targets = self._target_authorization.authorized_application_ids(
                request_id
            )
            if application_id not in allowed_targets:
                raise ObservationTargetAuthorizationError(
                    "observation_target_not_authorized"
                )
        except ObservationTargetAuthorizationError as exc:
            raise ObservationToolHandlerError(str(exc)) from exc

        request_state = self._requests.get(request_id)
        if not isinstance(request_state, dict):
            raise ObservationToolHandlerError("request_state_unavailable")
        deadline_at = request_state.get("deadline_at")
        if not isinstance(deadline_at, str) or not deadline_at.strip():
            raise ObservationToolHandlerError("request_deadline_unavailable")
        try:
            deadline = datetime.fromisoformat(
                deadline_at.removesuffix("Z") + "+00:00"
                if deadline_at.endswith("Z")
                else deadline_at
            )
        except ValueError as exc:
            raise ObservationToolHandlerError("request_deadline_invalid") from exc
        if deadline.tzinfo is None or deadline.utcoffset() is None:
            raise ObservationToolHandlerError("request_deadline_invalid")
        remaining = (deadline.astimezone(UTC) - datetime.now(UTC)).total_seconds()
        if not math.isfinite(remaining) or remaining < 1:
            raise TimeoutError("request_deadline_elapsed")
        timeout_seconds = min(15, int(remaining))

        process_request_token = ProcessManager.set_request_id(request_id)
        try:
            observation = self._observer.observe(
                application_id=application_id,
                timeout_seconds=timeout_seconds,
            )
        finally:
            ProcessManager.reset_request_id(process_request_token)

        if (
            not isinstance(observation, dict)
            or observation.get("status") not in {"complete", "truncated"}
            or observation.get("application_id") != application_id
        ):
            raise ObservationToolHandlerError("fresh_ax_observation_unavailable")

        observation_ref = self._observations.register(
            request_id=request_id,
            observation=observation,
        )
        result = self._assembler.assemble(
            call,
            application_id=application_id,
            authorized_application_ids=allowed_targets,
            observation_ref=observation_ref,
        )
        payload = result.to_dict()
        if (
            payload.get("status") != "succeeded"
            or payload.get("operation_id") is not None
            or not isinstance(payload.get("result"), dict)
        ):
            raise ObservationToolHandlerError("observation_result_invalid")
        return TrustedToolHandlerResult(
            result=payload["result"],
            evidence_refs=tuple(payload["evidence_refs"]),
        )
