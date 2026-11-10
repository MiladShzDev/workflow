import hashlib
import json

from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.action_descriptor_catalogue import catalogue_action_types
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy, ComputerUseRequest, ComputerUseResult


class ComputerUseEngine:
    """Trusted execution boundary between validated intent and an OS adapter."""

    def __init__(self, adapter: ComputerUseAdapter, policy: ComputerUsePolicy):
        self._adapter = adapter
        self._policy = policy

    @property
    def platform(self) -> str:
        return self._adapter.platform

    @property
    def allowed_operation_action_types(self) -> frozenset[str]:
        """Action names admitted by policy, adapter and durable Operation catalogue."""
        return frozenset(
            action.name for action in ComputerUseAction
            if action.name in catalogue_action_types()
            and action in self._policy.allowed_actions
            and self._adapter.supports(action)
        )

    @property
    def policy_version(self) -> str:
        """Fingerprint policy plus the trusted adapter's effective platform surface."""
        capabilities = sorted(
            action.value for action in ComputerUseAction if self._adapter.supports(action)
        )
        payload = {
            "format": "myagent.computer-use-effective-policy.v1",
            "policy_fingerprint": self._policy.fingerprint,
            "platform": self._adapter.platform,
            "supported_actions": capabilities,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        return "cuep1:" + hashlib.sha256(canonical).hexdigest()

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
