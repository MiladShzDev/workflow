from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.models import ComputerUsePolicy, ComputerUseRequest, ComputerUseResult


class ComputerUseEngine:
    """Trusted execution boundary between validated intent and an OS adapter."""

    def __init__(self, adapter: ComputerUseAdapter, policy: ComputerUsePolicy):
        self._adapter = adapter
        self._policy = policy

    @property
    def platform(self) -> str:
        return self._adapter.platform

    def validate_request(self, request: ComputerUseRequest) -> str | None:
        """Validate policy and platform capability without causing side effects."""
        if not isinstance(request, ComputerUseRequest):
            return "Invalid computer-use request"
        policy_error = self._policy.validate(request)
        if policy_error is not None:
            return policy_error
        if not self._adapter.supports(request.action):
            return f"Computer-use action is unsupported on platform: {self._adapter.platform}"
        return None

    def validate_proposal_request(self, request: ComputerUseRequest) -> str | None:
        """Validate proposal parameters without executing or changing Workspace/OS state."""
        validation_error = self.validate_request(request)
        if validation_error is not None:
            return validation_error
        return self._adapter.validate_proposal_request(request)

    def execute(self, request: ComputerUseRequest) -> ComputerUseResult:
        validation_error = self.validate_request(request)
        if validation_error is not None:
            return ComputerUseResult(False, validation_error)
        return self._adapter.execute(
            request.action,
            dict(request.parameters),
            request.timeout_seconds,
        )

    def cancel(self, request_id: str) -> bool:
        return self._adapter.cancel(request_id)
