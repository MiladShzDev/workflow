from __future__ import annotations

from enum import Enum
from typing import Any

from agent.actions.models import ActionRequest
from agent.actions.protocol import ActionProtocol
from agent.computer_use.models import ComputerUseAction


class SideEffectClassification(str, Enum):
    IDEMPOTENT = "IDEMPOTENT"
    RETRY_SAFE = "RETRY_SAFE"
    RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"


class SideEffectClassificationError(ValueError):
    """Raised when an action cannot be classified safely."""


class ActionSideEffectClassifier:
    """Deterministic, execution-free classification of canonical actions."""

    _TOP_LEVEL = {
        "read_file": SideEffectClassification.IDEMPOTENT,
        "list_files": SideEffectClassification.IDEMPOTENT,
        "search_files": SideEffectClassification.IDEMPOTENT,
        "git": SideEffectClassification.IDEMPOTENT,
        "create_directory": SideEffectClassification.IDEMPOTENT,
        "create_file": SideEffectClassification.RECONCILIATION_REQUIRED,
        "write_file": SideEffectClassification.RECONCILIATION_REQUIRED,
        "delete_file": SideEffectClassification.RECONCILIATION_REQUIRED,
        "move_file": SideEffectClassification.RECONCILIATION_REQUIRED,
        "command": SideEffectClassification.RECONCILIATION_REQUIRED,
        "process": SideEffectClassification.RECONCILIATION_REQUIRED,
        "ide": SideEffectClassification.RECONCILIATION_REQUIRED,
    }

    _COMPUTER_USE = {
        ComputerUseAction.READ_SCREEN.value: SideEffectClassification.IDEMPOTENT,
        ComputerUseAction.FIND_WINDOW.value: SideEffectClassification.IDEMPOTENT,
        ComputerUseAction.WAIT_FOR.value: SideEffectClassification.IDEMPOTENT,
        ComputerUseAction.FOCUS_APPLICATION.value: SideEffectClassification.IDEMPOTENT,
        ComputerUseAction.LAUNCH_APPLICATION.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.CLOSE_APPLICATION.value: SideEffectClassification.CONFIRMATION_REQUIRED,
        ComputerUseAction.CLICK.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.DOUBLE_CLICK.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.TYPE_TEXT.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.PRESS_KEY.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.HOTKEY.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.SCROLL.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.DRAG.value: SideEffectClassification.RECONCILIATION_REQUIRED,
        ComputerUseAction.RUN_PROCESS.value: SideEffectClassification.RECONCILIATION_REQUIRED,
    }

    @classmethod
    def classify(cls, request: ActionRequest) -> SideEffectClassification:
        if not isinstance(request, ActionRequest):
            raise SideEffectClassificationError("request must be ActionRequest")

        canonical_name = ActionProtocol.canonical_name(request.name)
        if not canonical_name or request.name != canonical_name:
            raise SideEffectClassificationError(
                f"Action must use canonical name: {request.name}"
            )

        if canonical_name != "computer_use":
            classification = cls._TOP_LEVEL.get(canonical_name)
            if classification is None:
                raise SideEffectClassificationError(
                    f"Unclassified action: {canonical_name}"
                )
            return classification

        return cls._classify_computer_use(request.parameters)

    @classmethod
    def _classify_computer_use(
        cls,
        parameters: dict[str, Any],
    ) -> SideEffectClassification:
        if not isinstance(parameters, dict):
            raise SideEffectClassificationError(
                "computer_use parameters must be an object"
            )

        nested_action = parameters.get("action")
        if isinstance(nested_action, ComputerUseAction):
            nested_action = nested_action.value

        if not isinstance(nested_action, str):
            raise SideEffectClassificationError(
                "computer_use action is required"
            )

        nested_action = nested_action.strip().lower()
        classification = cls._COMPUTER_USE.get(nested_action)
        if classification is None:
            raise SideEffectClassificationError(
                f"Unclassified computer-use action: {nested_action}"
            )

        # Policy flags can only make the request stricter; they never prove
        # idempotency or absence of a prior external side effect.
        destructive = parameters.get("destructive", False)
        confirmation_required = parameters.get("confirmation_required", False)
        if not isinstance(destructive, bool) or not isinstance(
            confirmation_required, bool
        ):
            raise SideEffectClassificationError(
                "computer_use policy flags must be boolean"
            )

        if destructive and classification is SideEffectClassification.IDEMPOTENT:
            raise SideEffectClassificationError(
                "Destructive computer-use request cannot weaken safety classification"
            )

        if destructive or confirmation_required:
            if classification is SideEffectClassification.IDEMPOTENT:
                raise SideEffectClassificationError(
                    "Computer-use policy flags cannot downgrade classification"
                )
            return SideEffectClassification.CONFIRMATION_REQUIRED

        return classification

    @classmethod
    def registry(cls) -> dict[str, SideEffectClassification]:
        """Return a stable copy of the current classification registry."""
        result = dict(cls._TOP_LEVEL)
        result.update(
            {
                f"computer_use.{name}": classification
                for name, classification in cls._COMPUTER_USE.items()
            }
        )
        return result
