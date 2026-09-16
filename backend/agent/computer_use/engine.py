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

    def execute(self, request: ComputerUseRequest) -> ComputerUseResult:
        policy_error = self._policy.validate(request)
        if policy_error is not None:
            return ComputerUseResult(False, policy_error)
        if not self._adapter.supports(request.action):
            return ComputerUseResult(
                False,
                f"Computer-use action is unsupported on platform: {self._adapter.platform}",
            )
        return self._adapter.execute(
            request.action,
            dict(request.parameters),
            request.timeout_seconds,
        )

    def cancel(self, request_id: str) -> bool:
        return self._adapter.cancel(request_id)
