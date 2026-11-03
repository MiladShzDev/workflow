from dataclasses import dataclass, field
from enum import Enum
from typing import Any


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
    READ_SCREEN = "read_screen"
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


@dataclass(frozen=True)
class ComputerUseResult:
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    cancelled: bool = False


@dataclass(frozen=True)
class ComputerUsePolicy:
    allowed_actions: frozenset[ComputerUseAction]
    allow_destructive: bool = False
    require_confirmation_for_destructive: bool = True
    max_timeout_seconds: int = 120

    def validate(self, request: ComputerUseRequest) -> str | None:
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
