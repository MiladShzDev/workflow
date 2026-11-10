import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent.computer_use.text_contract import validate_text_only_payload


class ComputerUseAction(str, Enum):
    LAUNCH_APPLICATION = "launch_application"
    FOCUS_APPLICATION = "focus_application"
    FIND_WINDOW = "find_window"
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    TYPE_TEXT = "type_text"
    PRESS_KEY = "press_key"
    HOTKEY = "hotkey"
    SCROLL = "scroll"
    DRAG = "drag"
    # Legacy image-valued action retained only for compatibility with stored proposals.
    # ComputerUsePolicy rejects it under ADR-073.
    READ_SCREEN = "read_screen"
    OBSERVE_UI_TEXT = "observe_ui_text"
    OBSERVE_RUNNING_APPLICATIONS = "observe_running_applications"
    WAIT_FOR = "wait_for"
    CLOSE_APPLICATION = "close_application"
    RUN_PROCESS = "run_process"
    IMPORT_PAYLOAD = "import_payload"


@dataclass(frozen=True)
class ComputerUseRequest:
    action: ComputerUseAction
    parameters: dict[str, Any] = field(default_factory=dict)
    timeout_seconds: int = 30
    destructive: bool = False
    confirmation_required: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.action, ComputerUseAction):
            raise ValueError("action must be a ComputerUseAction")
        if not isinstance(self.parameters, dict):
            raise ValueError("computer-use parameters must be an object")
        validate_text_only_payload(self.parameters)
        # Timeout policy remains centralized in ComputerUsePolicy so rejected
        # requests preserve the existing non-throwing engine validation path.
        if type(self.destructive) is not bool or type(self.confirmation_required) is not bool:
            raise ValueError("computer-use flags must be booleans")


@dataclass(frozen=True)
class ComputerUseResult:
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    cancelled: bool = False

    def __post_init__(self) -> None:
        if type(self.success) is not bool or type(self.cancelled) is not bool:
            raise ValueError("computer-use result flags must be booleans")
        if not isinstance(self.message, str):
            raise ValueError("computer-use result message must be text")
        if not isinstance(self.data, dict):
            raise ValueError("computer-use result data must be an object")
        validate_text_only_payload(self.data)


@dataclass(frozen=True)
class ComputerUsePolicy:
    allowed_actions: frozenset[ComputerUseAction]
    allow_destructive: bool = False
    require_confirmation_for_destructive: bool = True
    max_timeout_seconds: int = 120

    @property
    def fingerprint(self) -> str:
        """Deterministic version of every declared policy constraint (format v1)."""
        payload = {
            "format": "myagent.computer-use-policy-fingerprint.v1",
            "allowed_actions": sorted(action.value for action in self.allowed_actions),
            "allow_destructive": self.allow_destructive,
            "require_confirmation_for_destructive": self.require_confirmation_for_destructive,
            "max_timeout_seconds": self.max_timeout_seconds,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        return "cup1:" + hashlib.sha256(canonical).hexdigest()

    def validate(self, request: ComputerUseRequest) -> str | None:
        if request.action is ComputerUseAction.READ_SCREEN:
            return "Image-valued READ_SCREEN is forbidden by the text-only Computer Use contract"
        if request.action not in self.allowed_actions:
            return "Computer-use action is not allowed"
        if not isinstance(request.timeout_seconds, int) or isinstance(request.timeout_seconds, bool):
            return "Invalid computer-use timeout"
        if request.timeout_seconds < 1 or request.timeout_seconds > self.max_timeout_seconds:
            return "Computer-use timeout is outside the allowed range"
        if request.destructive and not self.allow_destructive:
            return "Destructive computer-use action is not allowed"
        if request.destructive and self.require_confirmation_for_destructive and not request.confirmation_required:
            return "Destructive computer-use action requires confirmation"
        return None
