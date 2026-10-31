from abc import ABC, abstractmethod
from typing import Any

from agent.computer_use.models import ComputerUseAction, ComputerUseResult


class ComputerUseAdapter(ABC):
    """Platform boundary for OS/application interaction.

    Implementations must never be selected from untrusted provider output.
    They are injected by the trusted runtime and must fail closed when a
    capability is unavailable.
    """

    @property
    @abstractmethod
    def platform(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def supports(self, action: ComputerUseAction) -> bool:
        raise NotImplementedError

    @abstractmethod
    def execute(
        self,
        action: ComputerUseAction,
        parameters: dict[str, Any],
        timeout_seconds: int,
    ) -> ComputerUseResult:
        raise NotImplementedError

    def validate_proposal_request(self, request) -> str | None:
        """Optional side-effect-free parameter validation for proposal admission."""
        return None

    def cancel(self, request_id: str) -> bool:
        return False


class UnsupportedPlatformAdapter(ComputerUseAdapter):
    """Safe default used when no trusted OS adapter is installed."""

    @property
    def platform(self) -> str:
        return "unsupported"

    def supports(self, action: ComputerUseAction) -> bool:
        return False

    def execute(
        self,
        action: ComputerUseAction,
        parameters: dict[str, Any],
        timeout_seconds: int,
    ) -> ComputerUseResult:
        return ComputerUseResult(
            False,
            "Computer-use platform adapter is unavailable",
        )
