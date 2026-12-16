import hashlib
import json

from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.action_descriptor_catalogue import (
    ACTION_DESCRIPTOR_CATALOGUE_VERSION,
    ActionDescriptorCatalogue,
    DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    catalogue_action_types,
)
from agent.computer_use.models import ComputerUseAction, ComputerUsePolicy, ComputerUseRequest, ComputerUseResult


class ComputerUseEngine:
    """Trusted execution boundary between validated intent and an OS adapter."""

    def __init__(
        self,
        adapter: ComputerUseAdapter,
        policy: ComputerUsePolicy,
        *,
        catalogue: ActionDescriptorCatalogue = DEFAULT_ACTION_DESCRIPTOR_CATALOGUE,
    ):
        self._adapter = adapter
        self._policy = policy
        if not isinstance(catalogue, ActionDescriptorCatalogue):
            raise TypeError("catalogue must be a trusted ActionDescriptorCatalogue")
        self._catalogue = catalogue

    @property
    def platform(self) -> str:
        return self._adapter.platform

    @property
    def allowed_operation_action_types(self) -> frozenset[str]:
        """Action names admitted by policy, adapter and durable Operation catalogue."""
        return frozenset(
            action.name for action in ComputerUseAction
            if action.name in catalogue_action_types(self._catalogue)
            and action in self._policy.allowed_actions
            and self._adapter.supports(action)
        )

    @property
    def adapter_id(self) -> str | None:
        value = getattr(self._adapter, "adapter_id", None)
        return value if isinstance(value, str) and value else None

    @property
    def supports_cancellation(self) -> bool:
        return callable(getattr(self._adapter, "cancel", None))

    @property
    def operation_capabilities(self) -> tuple[str, ...]:
        """Trusted side-effect capabilities declared by the platform adapter."""
        values = getattr(self._adapter, "operation_capabilities", ())
        return tuple(values) if isinstance(values, (tuple, list)) else ()

    @property
    def operation_risk_classes(self) -> tuple[str, ...]:
        """Risk classes admitted by the platform adapter; policy remains separate."""
        values = getattr(self._adapter, "operation_risk_classes", ())
        return tuple(values) if isinstance(values, (tuple, list)) else ()

    @property
    def policy_version(self) -> str:
        """Fingerprint policy plus the trusted adapter's effective platform surface."""
        capabilities = sorted(
            action.value for action in ComputerUseAction if self._adapter.supports(action)
        )
        payload = {
            "format": "myagent.computer-use-effective-policy.v2",
            "action_descriptor_catalogue_version": ACTION_DESCRIPTOR_CATALOGUE_VERSION,
            "policy_fingerprint": self._policy.fingerprint,
            "platform": self._adapter.platform,
            "supported_actions": capabilities,
            "operation_capabilities": sorted(self.operation_capabilities),
            "operation_risk_classes": sorted(self.operation_risk_classes),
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
        if request.action in {
            ComputerUseAction.CLICK,
            ComputerUseAction.PRESS_KEY,
            ComputerUseAction.TYPE_TEXT,
        }:
            return ComputerUseResult(
                False,
                "Native input requires an admitted durable Operation Action execution",
            )
        return self._adapter.execute(
            request.action,
            dict(request.parameters),
            request.timeout_seconds,
        )

    def cancel(self, request_id: str) -> bool:
        return self._adapter.cancel(request_id)
