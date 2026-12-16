from collections.abc import Mapping

from agent.actions.models import Action, ActionRequest, ActionResult
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.macos_native_input import NativeInputDispatchUnknown, NativeInputError
from agent.computer_use.engine import ComputerUseEngine
from agent.computer_use.models import ComputerUseAction, ComputerUseRequest
from agent.process_manager import ProcessManager


class ComputerUseActionExecutor(Action):
    name = "computer_use"

    @staticmethod
    def _not_dispatched(message: str) -> ActionResult:
        return ActionResult(False, message, {"native_dispatch_state": "not_dispatched"})

    def __init__(
        self,
        engine: ComputerUseEngine,
        *,
        native_input=None,
        native_input_getter=None,
    ):
        if native_input is not None and native_input_getter is not None:
            raise ValueError("provide native_input or native_input_getter, not both")
        if native_input_getter is not None and not callable(native_input_getter):
            raise TypeError("native_input_getter must be callable")
        self._engine = engine
        self._native_input = native_input
        self._native_input_getter = native_input_getter

    def _current_native_input(self):
        if self._native_input_getter is not None:
            try:
                return self._native_input_getter()
            except Exception:
                return None
        return self._native_input

    def execute(self, request: ActionRequest) -> ActionResult:
        parameters = request.parameters
        try:
            action = ComputerUseAction(parameters["action"])
        except (KeyError, ValueError, TypeError):
            return ActionResult(False, "Invalid computer-use action")

        computer_request = ComputerUseRequest(
            action=action,
            parameters=dict(parameters.get("parameters", {})),
            timeout_seconds=parameters.get("timeout_seconds", 30),
            destructive=parameters.get("destructive", False),
            confirmation_required=parameters.get("confirmation_required", False),
        )
        request_token = ProcessManager.set_request_id(request.request_id)
        try:
            if action in {ComputerUseAction.CLICK, ComputerUseAction.PRESS_KEY}:
                context = request.trusted_context
                native_input = self._current_native_input()
                if (
                    not isinstance(context, OperationActionTrustedContext)
                    or context.request_id != request.request_id
                    or native_input is None
                ):
                    return self._not_dispatched("Trusted native UI-action context is unavailable")
                action_parameters = computer_request.parameters
                timeout_seconds = computer_request.timeout_seconds
                if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 15:
                    return self._not_dispatched("Native UI-action timeout is invalid")
                if action is ComputerUseAction.CLICK:
                    if not isinstance(action_parameters, dict) or set(action_parameters) != {"target"}:
                        return self._not_dispatched("Native checkbox target locator is invalid")
                    target_locator = action_parameters["target"]
                    visual_target_keys = {
                        "evidence_ref", "observation_ref", "application_id", "window_id",
                        "ax_window_id", "image_width", "image_height", "window_frame",
                        "x_pixel", "y_pixel",
                    }
                    if isinstance(target_locator, Mapping) and set(target_locator) == visual_target_keys:
                        dispatch = getattr(native_input, "click_visual_for_operation", None)
                    else:
                        dispatch = getattr(native_input, "click_for_operation", None)
                    arguments = (target_locator,)
                else:
                    if (
                        not isinstance(action_parameters, dict)
                        or set(action_parameters) != {"target", "key"}
                        or action_parameters.get("key") != "tab"
                    ):
                        return self._not_dispatched("Native Tab target or key is invalid")
                    dispatch = getattr(native_input, "press_key_for_operation", None)
                    arguments = (action_parameters["target"], action_parameters["key"])
                if not callable(dispatch):
                    return self._not_dispatched("Trusted native UI-action adapter is unavailable")
                try:
                    receipt = dispatch(
                        *arguments, trusted_context=context,
                        timeout_seconds=timeout_seconds,
                    )
                except NativeInputDispatchUnknown:
                    raise
                except NativeInputError:
                    return self._not_dispatched("Native UI-action rejected before dispatch")
                if (
                    getattr(receipt, "status", None) != "dispatched_unverified"
                    or type(getattr(receipt, "event_count", None)) is not int
                    or getattr(receipt, "event_count", None) != 2
                    or type(getattr(receipt, "process_id", None)) is not int
                    or getattr(receipt, "process_id", 0) < 1
                    or not isinstance(getattr(receipt, "verification_target", None), Mapping)
                    or set(receipt.verification_target) != {
                        "observation_ref", "application_id", "window_id", "element_id",
                        "process_id", "process_instance_id", "role", "label", "ax_identifier",
                    }
                ):
                    raise NativeInputDispatchUnknown("native_ui_action_receipt_invalid_dispatch_unknown")
                return ActionResult(
                    True, "Native UI action dispatched; independent verification is pending",
                    {
                        "dispatch_status": "dispatched_unverified",
                        "event_count": receipt.event_count,
                        "process_id": receipt.process_id,
                        "verification_target": dict(receipt.verification_target),
                    },
                )
            if action is ComputerUseAction.TYPE_TEXT:
                context = request.trusted_context
                native_input = self._current_native_input()
                native_dispatch = getattr(native_input, "type_text_for_operation", None)
                if not isinstance(context, OperationActionTrustedContext) or not callable(native_dispatch):
                    return self._not_dispatched("Trusted native text-input context is unavailable")
                locator = computer_request.parameters
                if not isinstance(locator, dict) or set(locator) != {
                    "observation_ref", "application_id", "window_id", "element_id"
                }:
                    return self._not_dispatched("Native text-input target locator is invalid")
                timeout_seconds = computer_request.timeout_seconds
                if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 15:
                    return self._not_dispatched("Native text-input timeout is invalid")
                try:
                    receipt = native_dispatch(
                        locator,
                        trusted_context=context,
                        timeout_seconds=timeout_seconds,
                    )
                except NativeInputDispatchUnknown:
                    raise
                except NativeInputError:
                    # Do not expose payload text, target labels, or helper output.
                    return self._not_dispatched("Native text-input rejected before dispatch")
                if (
                    getattr(receipt, "status", None) != "dispatched_unverified"
                    or type(getattr(receipt, "event_count", None)) is not int
                    or getattr(receipt, "event_count", 0) < 1
                    or type(getattr(receipt, "process_id", None)) is not int
                    or getattr(receipt, "process_id", 0) < 1
                    or not isinstance(getattr(receipt, "verification_target", None), Mapping)
                    or set(receipt.verification_target) != {
                        "observation_ref", "application_id", "window_id", "element_id",
                        "process_id", "process_instance_id", "role", "label", "ax_identifier",
                    }
                ):
                    raise NativeInputDispatchUnknown("native_text_input_receipt_invalid_dispatch_unknown")
                return ActionResult(
                    True,
                    "Native text-input dispatched; independent verification is pending",
                    {
                        "dispatch_status": "dispatched_unverified",
                        "event_count": receipt.event_count,
                        "process_id": receipt.process_id,
                        "verification_target": dict(receipt.verification_target),
                    },
                )
            result = self._engine.execute(computer_request)
        finally:
            ProcessManager.reset_request_id(request_token)
        return ActionResult(
            success=result.success,
            message=result.message,
            data=dict(result.data),
        )
