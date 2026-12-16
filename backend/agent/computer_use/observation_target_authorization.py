"""Trusted application-target authorization for ADR-080 CU-C observation."""

from __future__ import annotations

import hashlib
import re

from agent.computer_use.session_domain import validate_task_postcondition_manifest
from agent.core.request_state import RequestStateManager


_REQUEST_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,256}$")


class ObservationTargetAuthorizationError(ValueError):
    """A read-only observation target is not authorized by the owning Task."""


class ObservationTargetAuthorizationResolver:
    """Resolve observation targets only from the immutable Backend Task manifest.

    Provider arguments are compared with this result; they never create or widen
    the authorized target set. The manifest is bound to the original Request
    prompt and is validated again at the point of use.
    """

    def __init__(self, request_state_manager: RequestStateManager) -> None:
        if not isinstance(request_state_manager, RequestStateManager):
            raise TypeError("request_state_manager must be a RequestStateManager")
        self._requests = request_state_manager

    def authorized_application_ids(self, request_id: str) -> frozenset[str]:
        if type(request_id) is not str or not _REQUEST_ID.fullmatch(request_id):
            raise ObservationTargetAuthorizationError("request_identity_invalid")

        try:
            state = self._requests.get(request_id)
        except Exception as exc:  # noqa: BLE001 - authorization lookup fails closed.
            raise ObservationTargetAuthorizationError(
                "request_authorization_state_unavailable"
            ) from exc

        if (
            type(state) is not dict
            or state.get("request_id") != request_id
            or state.get("computer_use_enabled") is not True
            or state.get("status") != "running"
        ):
            raise ObservationTargetAuthorizationError("request_not_active_for_observation")

        prompt = state.get("prompt")
        manifest = state.get("computer_use_task_postcondition_manifest")
        if type(prompt) is not str or not prompt.strip() or type(manifest) is not dict:
            raise ObservationTargetAuthorizationError("task_target_manifest_unavailable")

        task_sha256 = hashlib.sha256(prompt.strip().encode("utf-8")).hexdigest()
        try:
            validate_task_postcondition_manifest(manifest, task_sha256)
        except (TypeError, ValueError) as exc:
            raise ObservationTargetAuthorizationError(
                "task_target_manifest_invalid"
            ) from exc

        if manifest.get("source") != "user_declaration_at_backend_task_admission":
            raise ObservationTargetAuthorizationError("task_target_manifest_not_authorizing")

        targets: set[str] = set()
        if manifest.get("schema_version") == 1:
            # Backward compatibility: v1 encoded observation authority as a
            # required Tool on a verifiable application_focused postcondition.
            if manifest.get("verification_status") != "ready":
                raise ObservationTargetAuthorizationError("task_target_manifest_not_authorizing")
            conditions = manifest.get("postconditions")
            if type(conditions) is not list or not conditions:
                raise ObservationTargetAuthorizationError("task_target_manifest_empty")
            for item in conditions:
                if type(item) is not dict:
                    raise ObservationTargetAuthorizationError("task_target_manifest_invalid")
                if (
                    item.get("condition") != "application_focused"
                    or item.get("required_tool") != "observe_application"
                ):
                    continue
                application_id = item.get("application_id")
                if (
                    type(application_id) is not str
                    or not application_id.strip()
                    or application_id != application_id.strip()
                    or len(application_id) > 256
                    or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
                ):
                    raise ObservationTargetAuthorizationError("task_target_manifest_invalid")
                targets.add(application_id)
        else:
            # v2 keeps read-only observation scope independent from Task
            # completion postconditions; it grants no Action or typing authority.
            observation_targets = manifest.get("observation_targets")
            if type(observation_targets) is not list:
                raise ObservationTargetAuthorizationError("task_target_manifest_invalid")
            targets.update(observation_targets)

        if not targets:
            if (
                manifest.get("schema_version") == 2
                and not manifest.get("postconditions")
            ):
                raise ObservationTargetAuthorizationError(
                    "task_target_manifest_not_authorizing"
                )
            raise ObservationTargetAuthorizationError("task_target_manifest_empty")
        return frozenset(targets)

    def authorize(self, request_id: str, application_id: str) -> str:
        if (
            type(application_id) is not str
            or not application_id.strip()
            or application_id != application_id.strip()
            or len(application_id) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
        ):
            raise ObservationTargetAuthorizationError("observation_target_invalid")
        allowed = self.authorized_application_ids(request_id)
        if application_id not in allowed:
            raise ObservationTargetAuthorizationError("observation_target_not_authorized")
        return application_id
