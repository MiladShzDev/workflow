"""Trusted macOS Computer Use adapter."""

from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agent.computer_use.action_descriptor_catalogue import (
    DEFAULT_TARGET_BINDING_STRATEGIES,
)
from agent.computer_use.adapter import ComputerUseAdapter
from agent.computer_use.application_intent import (
    application_id_for_name,
    installed_application_name_is_ambiguous,
)
from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.data_envelope import COMPUTER_USE_TEXT_MIME_TYPES
from agent.computer_use.evidence import EvidenceCompleteness, EvidenceSourceKind
from agent.computer_use.input import (
    PointerKeyboardAdapter,
    PointerKeyboardBoundary,
    PointerKeyboardRequest,
)
from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.computer_use.macos_payload_transfer import MacOSPayloadTransfer
from agent.computer_use.models import ComputerUseAction, ComputerUseResult
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.operation_terminal_verification import (
    OPERATION_TERMINAL_CONDITION_PROPERTIES,
    OperationStateVerificationAttestation,
    OperationStateVerificationRequest,
)
from agent.computer_use.outcome_verification import (
    ActionOutcomeAttestation,
    ActionOutcomeVerificationRequest,
    semantic_target_verification_id,
)
from agent.computer_use.terminal import TerminalProcessBoundary, TerminalProcessRequest
from agent.process_manager import ProcessManager


def _parse_iso_datetime(value: str) -> datetime:
    """Parse ISO timestamps while preserving explicit UTC-Z semantics."""
    if not isinstance(value, str):
        raise TypeError("ISO timestamp must be text")
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    return datetime.fromisoformat(normalized)


class _MacOSOperationCancelled(RuntimeError):
    """Raised when ProcessManager confirms termination of an OS helper process."""



class MacOSPointerKeyboardAdapter(PointerKeyboardAdapter):
    """Trusted macOS implementation of bounded pointer/keyboard input."""

    def __init__(self, process_manager: ProcessManager | None = None):
        self._process_manager = process_manager

    def execute(self, request: PointerKeyboardRequest, timeout_seconds: int) -> int:
        target_application = request.parameters.get("target_application")
        if (
            not isinstance(target_application, str)
            or not target_application
            or target_application != target_application.strip()
            or len(target_application) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in target_application)
        ):
            raise ValueError("A valid target application process name is required")

        if request.operation in {"click", "type_text"}:
            expected_pid = request.parameters.get("expected_pid")
            if type(expected_pid) is not int or expected_pid <= 0:
                raise ValueError("A positive approved target process PID is required")
        else:
            expected_pid = None

        if request.operation == "type_text":
            return self._send_unicode_text(
                request.parameters["text"],
                target_application,
                timeout_seconds,
                expected_pid=expected_pid,
                expected_process_instance_id=request.parameters.get("expected_process_instance_id"),
                expected_window_id=request.parameters.get("expected_window_id"),
                expected_element_id=request.parameters.get("expected_element_id"),
                expected_role=request.parameters.get("expected_role"),
                expected_label=request.parameters.get("expected_label"),
                expected_ax_identifier=request.parameters.get("expected_ax_identifier"),
            )

        escaped_target = self._escape_applescript(target_application)
        if request.operation == "click":
            x, y = request.parameters["x"], request.parameters["y"]
            input_statement = f"tell targetProcess to click at {{{x}, {y}}}"
        else:
            key = request.parameters["key"].lower()
            input_statement = f"tell targetProcess to key code {self._key_code(key)}"

        script_lines = [
            'tell application "System Events"',
            f' set matchingProcesses to every application process whose name is "{escaped_target}"',
            ' if (count of matchingProcesses) is not 1 then error "Target application process is missing or ambiguous"',
            ' set targetProcess to item 1 of matchingProcesses',
            ' if frontmost of targetProcess is not true then error "Target application is not frontmost"',
            ' set targetPid to unix id of targetProcess',
        ]
        if expected_pid is not None:
            script_lines.append(f' if targetPid is not {expected_pid} then error "Target application process identity changed before input"')
        if input_statement is not None:
            script_lines.append(f" {input_statement}")
        script_lines.extend([
            ' if (unix id of targetProcess) is not targetPid then error "Target application process identity changed"',
            ' return targetPid',
            'end tell',
        ])
        script = "\n".join(script_lines)

        if self._process_manager is not None:
            managed = self._process_manager.run(
                "osascript",
                ["-e", script],
                Path.cwd(),
                timeout_seconds,
            )
            if managed.cancelled:
                raise _MacOSOperationCancelled("macOS pointer/keyboard operation was terminated")
            if not managed.success:
                detail = (managed.stderr or managed.stdout).strip()
                raise RuntimeError(
                    detail or managed.message
                    or "macOS pointer/keyboard operation failed; Accessibility permission may be required"
                )
            output = managed.stdout
        else:
            completed = subprocess.run(
                ["osascript", "-e", script],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                shell=False,
            )
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout).strip()
                raise RuntimeError(
                    detail
                    or "macOS pointer/keyboard operation failed; Accessibility permission may be required"
                )
            output = completed.stdout

        try:
            target_pid = int((output or "").strip())
        except (TypeError, ValueError) as exc:
            raise RuntimeError("macOS input helper did not confirm the target process identity") from exc
        if target_pid <= 0:
            raise RuntimeError("macOS input helper returned an invalid target process identity")
        return target_pid

    def _send_unicode_text(
        self,
        text: str,
        target_application: str,
        timeout_seconds: int,
        *,
        expected_pid: int,
        expected_process_instance_id: str,
        expected_window_id: str,
        expected_element_id: str,
        expected_role: str,
        expected_label: str,
        expected_ax_identifier: str,
    ) -> int:
        try:
            text_bytes = text.encode("utf-8", errors="strict")
            expected_units = len(text.encode("utf-16-le", errors="strict")) // 2
            payload = json.dumps(
                {
                    "target_application": target_application,
                    "text": text,
                    "expected_process_id": expected_pid,
                    "expected_process_instance_id": expected_process_instance_id,
                    "expected_window_id": expected_window_id,
                    "expected_element_id": expected_element_id,
                    "expected_role": expected_role,
                    "expected_label": expected_label,
                    "expected_ax_identifier": expected_ax_identifier,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        except (AttributeError, UnicodeEncodeError, TypeError, ValueError) as exc:
            raise ValueError("Text must contain valid Unicode scalar values") from exc
        if (
            not text_bytes
            or len(text_bytes) > 16_384
            or expected_units > 8_192
            or len(payload) > 32_768
        ):
            raise ValueError("Unicode text payload is outside the supported size limit")

        helper = Path(__file__).with_name("macos_unicode_input.swift")
        if helper.is_symlink() or not helper.is_file():
            raise RuntimeError("Trusted macOS Unicode input helper is unavailable")

        arguments = [str(helper)]
        if self._process_manager is not None:
            managed = self._process_manager.run(
                "/usr/bin/swift",
                arguments,
                Path.cwd(),
                timeout_seconds,
                input_data=payload,
            )
            if managed.cancelled:
                raise _MacOSOperationCancelled(
                    "macOS Unicode text operation was terminated"
                )
            if not managed.success:
                detail = (managed.stderr or managed.stdout).strip()
                raise RuntimeError(
                    detail or managed.message
                    or "macOS Unicode text helper failed"
                )
            output = managed.stdout
        else:
            completed = subprocess.run(
                ["/usr/bin/swift", *arguments],
                input=payload,
                check=False,
                capture_output=True,
                timeout=timeout_seconds,
                shell=False,
            )
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout).decode(
                    "utf-8", errors="replace"
                ).strip()
                raise RuntimeError(detail or "macOS Unicode text helper failed")
            output = completed.stdout.decode("utf-8", errors="replace")

        if not isinstance(output, str):
            raise TypeError("macOS Unicode text helper returned invalid output")
        try:
            raw_pid, raw_units = output.strip().split(":", 1)
            target_pid = int(raw_pid)
            confirmed_units = int(raw_units)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                "macOS Unicode text helper did not confirm target and payload length"
            ) from exc
        if target_pid <= 0 or confirmed_units != expected_units:
            raise RuntimeError(
                "macOS Unicode text helper did not confirm target and payload length"
            )
        return target_pid

    @staticmethod
    def _key_code(key: str) -> int:
        return {
            "return": 36, "enter": 36, "tab": 48, "escape": 53, "esc": 53,
            "space": 49, "delete": 51, "backspace": 51, "up": 126,
            "down": 125, "left": 123, "right": 124, "home": 115,
            "end": 119, "pageup": 116, "pagedown": 121,
        }[key]

    @staticmethod
    def _escape_applescript(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')


class MacOSComputerAdapter(ComputerUseAdapter):
    _SENSITIVE_TEXT_TARGET_MARKER = re.compile(r"password|passcode|passwd|pin|otp|verification code|api key|access token|secret|credential|recovery|private key|credit card|cvv|cvc|iban|bank account|رمز عبور|گذرواژه|رمز یکبار مصرف|کد تایید|کد تأیید|توکن|کلید خصوصی|اطلاعات بانکی|شماره کارت", re.IGNORECASE)

    """Trusted adapter for bounded macOS application, screen and input operations."""

    _SUPPORTED = frozenset(
        {
            ComputerUseAction.LAUNCH_APPLICATION,
            ComputerUseAction.FOCUS_APPLICATION,
            ComputerUseAction.CLOSE_APPLICATION,
            ComputerUseAction.OBSERVE_UI_TEXT,
            ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS,
            ComputerUseAction.CLICK,
            ComputerUseAction.TYPE_TEXT,
            ComputerUseAction.PRESS_KEY,
            ComputerUseAction.RUN_PROCESS,
            ComputerUseAction.IMPORT_PAYLOAD,
        }
    )

    def __init__(self, process_manager=None, workspace_manager=None, payload_transfer: MacOSPayloadTransfer | None = None, observation_registry: ObservationSnapshotRegistry | None = None):
        self._process_manager = process_manager
        self._payload_transfer = payload_transfer
        self._observation_registry = observation_registry or ObservationSnapshotRegistry()
        self._terminal_boundary = None
        if process_manager is not None and workspace_manager is not None:
            self._terminal_boundary = TerminalProcessBoundary(process_manager, workspace_manager)
        self._capability_registry = TrustedCapabilityRegistry((self,))

    def cancel(self, request_id: str) -> bool:
        self._observation_registry.clear_request(request_id)
        self._capability_registry.clear_request(request_id)
        if self._process_manager is None:
            return False
        return self._process_manager.cancel(request_id) > 0

    @property
    def adapter_id(self) -> str:
        return "macos.accessibility"

    @property
    def operation_capabilities(self) -> tuple[str, ...]:
        # Dispatch authority is distinct from the read-only evidence capability.
        return ("ui.application.control",)

    @property
    def operation_risk_classes(self) -> tuple[str, ...]:
        return ("low",)

    @property
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        return (CapabilityDescriptor(
            capability_id="ui.accessibility",
            operations=("observe_ui_text", "verify_application_state", "verify_text_value", "verify_ui_action_postcondition", "discover_running_applications"),
            target_kinds=("application", "desktop", "semantic_element"),
            access_mode=CapabilityAccessMode.READ_ONLY,
        ),)

    def verify(self, request: ActionOutcomeVerificationRequest) -> ActionOutcomeAttestation | None:
        """Capture fresh, request-bound read-only application-state evidence.

        This verifier is independent from the dispatch result. It re-queries
        System Events after dispatch and stores the exact bounded bytes in the
        trusted capability registry before returning an attestation.
        """
        if isinstance(request, ActionOutcomeVerificationRequest) and request.action == "type_text":
            return self._verify_type_text_value(request)
        if isinstance(request, ActionOutcomeVerificationRequest) and request.action in {"click", "press_key"}:
            return self._verify_semantic_ui_action(request)
        if (
            not isinstance(request, ActionOutcomeVerificationRequest)
            or request.target_kind != "application"
            or request.action not in {"launch_application", "focus_application"}
            or self._process_manager is None
            or platform.system() != "Darwin"
        ):
            return None
        expected = {
            "launch_application": ("running", "true"),
            "focus_application": ("frontmost", "true"),
        }.get(request.action)
        if expected is None or request.postcondition_id != {
            "launch_application": "application_running",
            "focus_application": "application_focused",
        }.get(request.action):
            return None
        application = request.target_id
        state_property = "frontmost" if request.action == "focus_application" else "running"
        observed = self._read_unique_application_process_state(
            application,
            state_property=state_property,
            timeout_seconds=15,
            request_id=request.request_id,
        )
        if observed is None:
            return None
        _, matched_state = observed
        actual = "true" if matched_state else "false"
        observed_at = datetime.now(UTC).isoformat()
        evidence_payload = {
            "schema_version": 1,
            "request_id": request.request_id,
            "action": request.action,
            "application": application,
            "property": expected[0],
            "expected": expected[1],
            "actual": actual[:32],
            "observed_at": observed_at,
        }
        try:
            content = json.dumps(
                evidence_payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
            envelope = self._capability_registry.capture_evidence(
                self,
                capability_id="ui.accessibility",
                operation="verify_application_state",
                request_id=request.request_id,
                source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                target_kind="application",
                target_id="application-state:v1:" + hashlib.sha256(
                    application.encode("utf-8")
                ).hexdigest(),
                locator=f"{request.action}:{expected[0]}",
                observed_at=observed_at,
                content=content,
                content_type="application/json",
                completeness=EvidenceCompleteness.COMPLETE,
            )
        except (OSError, TypeError, ValueError):
            return None
        return ActionOutcomeAttestation(
            request_id=request.request_id,
            execution_id=request.execution_id,
            action=request.action,
            target_kind="application",
            target_id=application,
            parameters_sha256=request.parameters_sha256,
            source_adapter_id=self.adapter_id,
            capability_id="ui.accessibility",
            operation="verify_application_state",
            evidence_ref=envelope.content_ref,
            evidence_sha256=envelope.content_sha256,
            observed_at=observed_at,
            completeness="complete",
            trust_class="local_source_untrusted_content",
            postcondition_id=request.postcondition_id,
            postcondition_matched=actual == expected[1],
        )

    def _verify_type_text_value(
        self, request: ActionOutcomeVerificationRequest
    ) -> ActionOutcomeAttestation | None:
        """Freshly re-read one exact AX text target; persist only hashes and lengths."""
        locator = request.target_locator
        if (
            not isinstance(locator, Mapping)
            or request.target_kind != "semantic_element"
            or request.postcondition_id != "target_contains_approved_text"
            or request.expected_value_sha256 is None
            or request.expected_value_byte_length is None
            or self._process_manager is None
            or platform.system() != "Darwin"
            or request.target_id != semantic_target_verification_id(locator)
        ):
            return None
        if (
            self._SENSITIVE_TEXT_TARGET_MARKER.search(locator["label"])
            or self._SENSITIVE_TEXT_TARGET_MARKER.search(locator["ax_identifier"] or "")
        ):
            return None
        baseline_binding = self._observation_registry.bind_target(
            locator["observation_ref"],
            request_id=request.request_id,
            application_id=locator["application_id"],
            window_id=locator["window_id"],
            element_id=locator["element_id"],
            allow_index_path_fallback=True,
        )
        if (
            baseline_binding is None
            or baseline_binding.process_id != locator["process_id"]
            or baseline_binding.process_instance_id != locator["process_instance_id"]
            or baseline_binding.role != locator["role"]
            or baseline_binding.label != locator["label"]
            or baseline_binding.ax_identifier != locator["ax_identifier"]
        ):
            return None
        baseline = self._observation_registry.get(
            locator["observation_ref"],
            request_id=request.request_id,
            application_id=locator["application_id"],
            window_id=locator["window_id"],
        )
        if (
            baseline is None
            or baseline.status != "complete"
            or baseline.process_id != locator["process_id"]
            or baseline.process_instance_id != locator["process_instance_id"]
        ):
            return None
        baseline_matches = [
            item for item in baseline.elements
            if item.element_id == locator["element_id"]
            and item.role == locator["role"]
            and item.label == locator["label"]
            and (
                (locator["ax_identifier"] and item.identity_stable and item.ax_identifier == locator["ax_identifier"])
                or (
                    not locator["ax_identifier"] and not item.identity_stable
                    and item.focused is True and item.editable is True
                )
            )
        ]
        if len(baseline_matches) != 1 or not isinstance(baseline_matches[0].value, str):
            return None
        baseline_bytes = baseline_matches[0].value.encode("utf-8", errors="strict")
        baseline_digest = hashlib.sha256(baseline_bytes).hexdigest()
        # If the approved value was already present before dispatch, no effect
        # can be attributed to this Action; do not claim success.
        if (
            baseline_digest == request.expected_value_sha256
            and len(baseline_bytes) == request.expected_value_byte_length
        ):
            return None

        request_token = ProcessManager.set_request_id(request.request_id)
        try:
            observed = MacOSAccessibilityObserver(self._process_manager).observe(
                application_id=locator["application_id"],
                window_id=locator["window_id"],
                timeout_seconds=15,
            )
        except Exception:  # noqa: BLE001 - external observer failures must fail closed.
            return None
        finally:
            ProcessManager.reset_request_id(request_token)
        if (
            not isinstance(observed, dict)
            or observed.get("status") != "complete"
            or observed.get("application_id") != locator["application_id"]
            or observed.get("window_id") != locator["window_id"]
            or observed.get("process_id") != locator["process_id"]
            or observed.get("process_instance_id") != locator["process_instance_id"]
            or not isinstance(observed.get("observed_at"), str)
            or not isinstance(observed.get("elements"), list)
        ):
            return None
        if locator["ax_identifier"]:
            matches = [
                item for item in observed["elements"]
                if isinstance(item, dict) and item.get("identity_stable") is True
                and item.get("ax_identifier") == locator["ax_identifier"]
                and item.get("element_id") == locator["element_id"]
                and item.get("role") == locator["role"]
                and item.get("label") == locator["label"]
                and item.get("editable") is True
            ]
        else:
            matches = [
                item for item in observed["elements"]
                if isinstance(item, dict) and item.get("identity_stable") is False
                and item.get("element_id") == locator["element_id"]
                and item.get("role") == locator["role"]
                and item.get("label") == locator["label"]
                and item.get("editable") is True and item.get("focused") is True
            ]
        if len(matches) != 1:
            return None
        element = matches[0]
        value = element.get("value")
        if (
            element.get("role") not in {"AXTextField", "AXTextArea"}
            or element.get("editable") is not True
            or not isinstance(value, str) or not value
        ):
            return None
        try:
            value_bytes = value.encode("utf-8", errors="strict")
        except UnicodeEncodeError:
            return None
        observed_digest = hashlib.sha256(value_bytes).hexdigest()
        matched = (
            len(value_bytes) == request.expected_value_byte_length
            and observed_digest == request.expected_value_sha256
        )
        observed_at = observed["observed_at"]
        evidence_payload = {
            "schema_version": 1, "request_id": request.request_id,
            "execution_id": request.execution_id, "target_id": request.target_id,
            "expected_value_sha256": request.expected_value_sha256,
            "observed_value_sha256": observed_digest,
            "expected_value_byte_length": request.expected_value_byte_length,
            "observed_value_byte_length": len(value_bytes),
            "baseline_value_sha256": baseline_digest,
            "baseline_value_byte_length": len(baseline_bytes),
            "matched": matched, "observed_at": observed_at,
        }
        try:
            content = json.dumps(
                evidence_payload, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
            envelope = self._capability_registry.capture_evidence(
                self, capability_id="ui.accessibility", operation="verify_text_value",
                request_id=request.request_id, source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                target_kind="semantic_element", target_id=request.target_id,
                locator="semantic-ax-value-readback:v1", observed_at=observed_at,
                content=content, content_type="application/json",
                completeness=EvidenceCompleteness.COMPLETE,
            )
        except (OSError, TypeError, ValueError):
            return None
        return ActionOutcomeAttestation(
            request_id=request.request_id, execution_id=request.execution_id,
            action=request.action, target_kind=request.target_kind, target_id=request.target_id,
            parameters_sha256=request.parameters_sha256, source_adapter_id=self.adapter_id,
            capability_id="ui.accessibility", operation="verify_text_value",
            evidence_ref=envelope.content_ref, evidence_sha256=envelope.content_sha256,
            observed_at=observed_at, completeness="complete",
            trust_class="local_source_untrusted_content", postcondition_id=request.postcondition_id,
            postcondition_matched=matched,
        )

    def _verify_semantic_ui_action(
        self, request: ActionOutcomeVerificationRequest
    ) -> ActionOutcomeAttestation | None:
        """Verify only a checkbox toggle or a Tab focus transition from fresh AX evidence."""
        locator = request.target_locator
        expected_postcondition = {
            "click": "checkbox_state_toggled",
            "press_key": "focus_moved_to_other_control",
        }.get(request.action)
        if (
            not isinstance(locator, Mapping)
            or request.target_kind != "semantic_element"
            or request.postcondition_id != expected_postcondition
            or self._process_manager is None
            or platform.system() != "Darwin"
            or request.target_id != semantic_target_verification_id(locator)
        ):
            return None

        baseline_binding = self._observation_registry.bind_target(
            locator["observation_ref"],
            request_id=request.request_id,
            application_id=locator["application_id"],
            window_id=locator["window_id"],
            element_id=locator["element_id"],
        )
        baseline = self._observation_registry.get(
            locator["observation_ref"],
            request_id=request.request_id,
            application_id=locator["application_id"],
            window_id=locator["window_id"],
        )
        if (
            baseline_binding is None
            or baseline is None
            or baseline.status != "complete"
            or baseline.process_id != locator["process_id"]
            or baseline.process_instance_id != locator["process_instance_id"]
            or baseline_binding.process_id != locator["process_id"]
            or baseline_binding.process_instance_id != locator["process_instance_id"]
            or baseline_binding.role != locator["role"]
            or baseline_binding.label != locator["label"]
            or baseline_binding.ax_identifier != locator["ax_identifier"]
            or not baseline_binding.ax_identifier
        ):
            return None
        baseline_matches = [
            item for item in baseline.elements
            if item.element_id == locator["element_id"]
            and item.role == locator["role"]
            and item.label == locator["label"]
            and item.identity_stable is True
            and item.ax_identifier == locator["ax_identifier"]
        ]
        if len(baseline_matches) != 1:
            return None
        baseline_element = baseline_matches[0]

        try:
            dispatched_at = _parse_iso_datetime(request.dispatched_at)
            baseline_at = _parse_iso_datetime(baseline.observed_at)
            if (
                dispatched_at.tzinfo is None or baseline_at.tzinfo is None
                or baseline_at > dispatched_at
                or (dispatched_at - baseline_at).total_seconds() > 30
            ):
                return None
        except (TypeError, ValueError):
            return None

        if request.action == "click":
            if (
                locator["role"] != "AXCheckBox"
                or baseline_element.enabled is not True
                or baseline_element.value not in {"true", "false"}
            ):
                return None
        elif baseline_element.focused is not True or baseline_element.enabled is not True:
            return None

        request_token = ProcessManager.set_request_id(request.request_id)
        try:
            observed = MacOSAccessibilityObserver(self._process_manager).observe(
                application_id=locator["application_id"],
                window_id=locator["window_id"],
                timeout_seconds=15,
            )
        except Exception:  # noqa: BLE001 - external observer failures must fail closed.
            return None
        finally:
            ProcessManager.reset_request_id(request_token)

        if (
            not isinstance(observed, dict)
            or observed.get("status") != "complete"
            or observed.get("application_id") != locator["application_id"]
            or observed.get("window_id") != locator["window_id"]
            or observed.get("process_id") != locator["process_id"]
            or observed.get("process_instance_id") != locator["process_instance_id"]
            or not isinstance(observed.get("observed_at"), str)
            or not isinstance(observed.get("elements"), list)
        ):
            return None
        try:
            observed_at = _parse_iso_datetime(observed["observed_at"])
            if observed_at <= dispatched_at:
                return None
        except (TypeError, ValueError):
            return None

        baseline_focus_digest = None
        observed_focus_digest = None
        baseline_value = None
        observed_value = None
        if request.action == "click":
            matches = [
                item for item in observed["elements"]
                if isinstance(item, dict)
                and item.get("identity_stable") is True
                and item.get("ax_identifier") == locator["ax_identifier"]
                and item.get("element_id") == locator["element_id"]
                and item.get("role") == "AXCheckBox"
                and item.get("label") == locator["label"]
                and item.get("enabled") is True
            ]
            if len(matches) != 1:
                return None
            observed_value = matches[0].get("value")
            if observed_value not in {"true", "false"}:
                return None
            baseline_value = baseline_element.value
            matched = observed_value != baseline_value
        else:
            focused = [
                item for item in observed["elements"]
                if isinstance(item, dict) and item.get("focused") is True
            ]
            if (
                len(focused) != 1
                or focused[0].get("identity_stable") is not True
                or not isinstance(focused[0].get("ax_identifier"), str)
                or not focused[0].get("ax_identifier")
                or not isinstance(focused[0].get("element_id"), str)
                or not focused[0].get("element_id")
                or not isinstance(focused[0].get("role"), str)
                or focused[0].get("role") in {"", "unknown"}
                or focused[0].get("enabled") is not True
            ):
                return None

            def identity_digest(item):
                identity = {
                    "application_id": locator["application_id"],
                    "window_id": locator["window_id"],
                    "ax_identifier": item.get("ax_identifier"),
                }
                return hashlib.sha256(json.dumps(
                    identity, sort_keys=True, separators=(",", ":"), allow_nan=False
                ).encode("utf-8")).hexdigest()

            baseline_focus_digest = identity_digest({
                "ax_identifier": locator["ax_identifier"],
            })
            observed_focus_digest = identity_digest(focused[0])
            matched = observed_focus_digest != baseline_focus_digest

        evidence_payload = {
            "schema_version": 1,
            "request_id": request.request_id,
            "execution_id": request.execution_id,
            "target_id": request.target_id,
            "action": request.action,
            "postcondition_id": request.postcondition_id,
            "baseline_value": baseline_value,
            "observed_value": observed_value,
            "baseline_focus_target_sha256": baseline_focus_digest,
            "observed_focus_target_sha256": observed_focus_digest,
            "matched": matched,
            "observed_at": observed["observed_at"],
        }
        try:
            content = json.dumps(
                evidence_payload, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
            envelope = self._capability_registry.capture_evidence(
                self,
                capability_id="ui.accessibility",
                operation="verify_ui_action_postcondition",
                request_id=request.request_id,
                source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                target_kind="semantic_element",
                target_id=request.target_id,
                locator=f"{request.action}-postcondition:v1",
                observed_at=observed["observed_at"],
                content=content,
                content_type="application/json",
                completeness=EvidenceCompleteness.COMPLETE,
            )
        except (OSError, TypeError, ValueError):
            return None
        return ActionOutcomeAttestation(
            request_id=request.request_id,
            execution_id=request.execution_id,
            action=request.action,
            target_kind=request.target_kind,
            target_id=request.target_id,
            parameters_sha256=request.parameters_sha256,
            source_adapter_id=self.adapter_id,
            capability_id="ui.accessibility",
            operation="verify_ui_action_postcondition",
            evidence_ref=envelope.content_ref,
            evidence_sha256=envelope.content_sha256,
            observed_at=observed["observed_at"],
            completeness="complete",
            trust_class="local_source_untrusted_content",
            postcondition_id=request.postcondition_id,
            postcondition_matched=matched,
        )

    def verify_operation_state(
        self, request: OperationStateVerificationRequest
    ) -> OperationStateVerificationAttestation | None:
        """Independently re-query the complete approved application condition set."""
        if (
            not isinstance(request, OperationStateVerificationRequest)
            or self._process_manager is None
            or platform.system() != "Darwin"
        ):
            return None
        scope = request.operation_envelope.get("scope")
        applications = scope.get("application_targets") if isinstance(scope, dict) else None
        if not isinstance(applications, list) or len(applications) != 1:
            return None
        application = applications[0]
        if (
            not isinstance(application, str) or not application
            or application != application.strip()
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application)
        ):
            return None
        allowed_conditions = OPERATION_TERMINAL_CONDITION_PROPERTIES
        if (
            not request.success_conditions
            or len(request.success_conditions) > 8
            or len(set(request.success_conditions)) != len(request.success_conditions)
            or any(condition not in allowed_conditions for condition in request.success_conditions)
        ):
            return None

        observed_values: dict[str, str] = {}
        observed_process_id: int | None = None
        for condition in request.success_conditions:
            observed = self._read_unique_application_process_state(
                application,
                state_property=allowed_conditions[condition],
                timeout_seconds=15,
                request_id=request.request_id,
            )
            if observed is None:
                return None
            process_id, matched_state = observed
            if observed_process_id is not None and process_id != observed_process_id:
                return None
            observed_process_id = process_id
            observed_values[condition] = "true" if matched_state else "false"

        observed_at = datetime.now(timezone.utc).isoformat()
        matched = tuple(
            condition for condition in request.success_conditions
            if observed_values[condition] == "true"
        )
        failed = tuple(
            condition for condition in request.success_conditions
            if observed_values[condition] != "true"
        )
        target_id = "application-state:v1:" + hashlib.sha256(
            application.encode("utf-8")
        ).hexdigest()
        evidence_payload = {
            "schema_version": 1,
            "operation_id": request.operation_id,
            "operation_digest": request.operation_digest,
            "request_id": request.request_id,
            "conversation_id": request.conversation_id,
            "application": application,
            "conditions": [
                {
                    "condition": condition,
                    "expected": "true",
                    "actual": observed_values[condition],
                }
                for condition in request.success_conditions
            ],
            "observed_at": observed_at,
        }
        try:
            content = json.dumps(
                evidence_payload,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
            envelope = self._capability_registry.capture_evidence(
                self,
                capability_id="ui.accessibility",
                operation="verify_application_state",
                request_id=request.request_id,
                source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                target_kind="application",
                target_id=target_id,
                locator="operation-terminal-state:v1",
                observed_at=observed_at,
                content=content,
                content_type="application/json",
                completeness=EvidenceCompleteness.COMPLETE,
            )
        except (OSError, TypeError, ValueError):
            return None
        return OperationStateVerificationAttestation(
            operation_id=request.operation_id,
            operation_digest=request.operation_digest,
            request_id=request.request_id,
            conversation_id=request.conversation_id,
            verifier_id="macos.operation_state.v1",
            source_adapter_id=self.adapter_id,
            capability_id="ui.accessibility",
            capability_operation="verify_application_state",
            target_kind="application",
            target_id=target_id,
            evidence_ref=envelope.content_ref,
            evidence_sha256=envelope.content_sha256,
            observed_at=observed_at,
            completeness="complete",
            trust_class="local_source_untrusted_content",
            success_conditions=request.success_conditions,
            matched_conditions=matched,
            failed_conditions=failed,
        )

    @property
    def capability_registry(self) -> TrustedCapabilityRegistry:
        return self._capability_registry

    @property
    def platform(self) -> str:
        return "macos"

    def supports(self, action: ComputerUseAction) -> bool:
        if platform.system() != "Darwin":
            return False
        if action is ComputerUseAction.IMPORT_PAYLOAD:
            return self._payload_transfer is not None
        return action in self._SUPPORTED

    def revalidate_observation_target(
        self, request_id: str, action, parameters: dict[str, Any], timeout_seconds: int
    ) -> bool:
        """Fail closed unless the approved element still exists in the same live UI scope."""
        if (
            not isinstance(request_id, str) or not request_id
            or not isinstance(parameters, dict)
        ):
            return False
        binding = self._observation_registry.bind_target(
            parameters.get("observation_ref"),
            request_id=request_id,
            application_id=parameters.get("application_id"),
            window_id=parameters.get("window_id"),
            element_id=parameters.get("element_id"),
            allow_index_path_fallback=action is ComputerUseAction.TYPE_TEXT,
        )
        if binding is None:
            return False
        if (
            type(parameters.get("process_id")) is not int
            or parameters.get("process_id") != binding.process_id
            or not isinstance(parameters.get("process_instance_id"), str)
            or parameters.get("process_instance_id") != binding.process_instance_id
        ):
            return False
        if action not in {ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT}:
            return False
        request_token = ProcessManager.set_request_id(request_id)
        try:
            try:
                fresh_element = MacOSAccessibilityObserver(self._process_manager).revalidate_target(
                    binding,
                    timeout_seconds=min(max(timeout_seconds, 1), 30),
                )
            except (OSError, RuntimeError, TypeError, ValueError):
                return False
        finally:
            ProcessManager.reset_request_id(request_token)
        if not isinstance(fresh_element, dict):
            return False
        if action is ComputerUseAction.CLICK:
            bounds = fresh_element.get("bounds")
            x, y = parameters.get("x"), parameters.get("y")
            if (
                fresh_element.get("enabled") is not True
                or not isinstance(bounds, dict)
                or isinstance(x, bool) or not isinstance(x, (int, float))
                or isinstance(y, bool) or not isinstance(y, (int, float))
                or type(x) is not int
                or type(y) is not int
                or x != round(bounds.get("x", float("inf")) + bounds.get("width", 0) / 2)
                or y != round(bounds.get("y", float("inf")) + bounds.get("height", 0) / 2)
            ):
                return False
        elif (
            fresh_element.get("focused") is not True
            or fresh_element.get("editable") is not True
            or fresh_element.get("role") not in {"AXTextField", "AXTextArea"}
        ):
            return False
        return True

    def validate_proposal_request(self, request) -> str | None:
        parameters = request.parameters
        if not isinstance(parameters, dict):
            return "Computer-use parameters must be an object"
        if request.action is ComputerUseAction.CLICK:  # noqa: SIM102 - keep the action-specific validation block explicit.
            if (
                set(parameters) == {"target"}
                and DEFAULT_TARGET_BINDING_STRATEGIES.validate(
                    "semantic_action_target_v1", parameters.get("target")
                )
            ):
                return None
        if request.action is ComputerUseAction.PRESS_KEY:
            if (
                set(parameters) == {"target", "key"}
                and parameters.get("key") == "tab"
                and DEFAULT_TARGET_BINDING_STRATEGIES.validate(
                    "semantic_action_target_v1", parameters.get("target")
                )
            ):
                return None
            if set(parameters) == {"target", "key"}:
                return "Only the bounded Tab semantic action is supported"
        if request.action is ComputerUseAction.TYPE_TEXT and DEFAULT_TARGET_BINDING_STRATEGIES.validate(
            "semantic_action_target_v1", parameters
        ):
            return None
        if request.action in {ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT, ComputerUseAction.PRESS_KEY}:
            operation = {
                ComputerUseAction.CLICK: "click",
                ComputerUseAction.TYPE_TEXT: "type_text",
                ComputerUseAction.PRESS_KEY: "press_key",
            }[request.action]
            binding_fields = {
                "observation_ref", "application_id", "window_id", "element_id",
                "process_id", "process_instance_id",
            }
            input_fields = (
                {"x", "y", "target_application"} if operation == "click"
                else {"text", "target_application"} if operation == "type_text"
                else {"key", "target_application"}
            )
            expected = input_fields | binding_fields if operation in {"click", "type_text"} else input_fields
            if set(parameters) != expected:
                return "Computer-use parameters contain unexpected or missing fields"
            try:
                PointerKeyboardBoundary._validate_target_application(parameters)
            except (TypeError, ValueError) as exc:
                return str(exc)
            try:
                input_parameters = {key: parameters[key] for key in input_fields}
                if operation in {"click", "type_text"}:
                    input_parameters["expected_pid"] = parameters["process_id"]
                if operation == "type_text":
                    input_parameters.update({
                        "expected_process_instance_id": parameters["process_instance_id"],
                        "expected_window_id": parameters["window_id"],
                        "expected_element_id": parameters["element_id"],
                        "expected_role": "AXTextArea",
                        "expected_label": "",
                        # Structural validation only; execution derives the
                        # actual AXIdentifier/path kind from the trusted registry binding.
                        "expected_ax_identifier": parameters.get("element_id"),
                    })
                PointerKeyboardBoundary.validate_request(
                    PointerKeyboardRequest(operation, input_parameters), request.timeout_seconds
                )
            except (TypeError, ValueError) as exc:
                return str(exc)
            return None
        if request.action in {ComputerUseAction.LAUNCH_APPLICATION, ComputerUseAction.FOCUS_APPLICATION, ComputerUseAction.CLOSE_APPLICATION}:
            application = parameters.get("application")
            if set(parameters) != {"application"} or not isinstance(application, str) or not application.strip() or len(application) > 256 or any(ord(char) < 32 for char in application):
                return "A valid application name is required"
            return None
        if request.action is ComputerUseAction.READ_SCREEN:
            return "Image-valued READ_SCREEN is retired; use OBSERVE_UI_TEXT"
        if request.action is ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS:
            if parameters:
                return "Running-application discovery does not accept model-selected targets"
            if request.timeout_seconds > 30:
                return "Running-application discovery timeout must not exceed 30 seconds"
            return None
        if request.action is ComputerUseAction.OBSERVE_UI_TEXT:
            expected = {"application_id"}
            if set(parameters) not in (expected, expected | {"window_id"}):
                return "Text observation parameters contain unexpected or missing fields"
            application_id = parameters.get("application_id")
            window_id = parameters.get("window_id")
            if not isinstance(application_id, str) or not application_id or application_id != application_id.strip() or len(application_id) > 256 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id):
                return "A valid application bundle identifier is required"
            if window_id is not None and (not isinstance(window_id, str) or not window_id or window_id != window_id.strip() or len(window_id) > 256 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in window_id)):
                return "A valid window identifier is required"
            return None
        if request.action is ComputerUseAction.IMPORT_PAYLOAD:
            expected = {"payload_ref", "sha256", "media_type", "target_application", "payload_source"}
            if set(parameters) != expected:
                return "Payload import parameters contain unexpected or missing fields"
            if self._payload_transfer is None:
                return "Trusted macOS payload transfer is not configured"
            if not isinstance(parameters.get("payload_ref"), str) or not parameters["payload_ref"]:
                return "A valid opaque payload reference is required"
            if (
                not isinstance(parameters.get("sha256"), str)
                or len(parameters["sha256"]) != 64
                or any(char not in "0123456789abcdef" for char in parameters["sha256"])
            ):
                return "A valid approved payload digest is required"
            if not isinstance(parameters.get("media_type"), str) or not isinstance(parameters.get("target_application"), str):
                return "Approved payload MIME and target application are required"
            if parameters["media_type"] not in COMPUTER_USE_TEXT_MIME_TYPES:
                return "Payload MIME type is not supported by text-only Computer Use"
            if (
                not isinstance(parameters.get("payload_source"), str)
                or not parameters["payload_source"].strip()
                or len(parameters["payload_source"]) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in parameters["payload_source"])
            ):
                return "A trusted payload source identity is required"
            return None
        return "Computer-use proposal action is not supported"

    def _expected_text_target_parameters(
        self, request_id: str, parameters: dict[str, Any]
    ) -> dict[str, Any]:
        binding = self._observation_registry.bind_target(
            parameters.get("observation_ref"),
            request_id=request_id,
            application_id=parameters.get("application_id"),
            window_id=parameters.get("window_id"),
            element_id=parameters.get("element_id"),
            allow_index_path_fallback=True,
        )
        if binding is None:
            raise ValueError("UI text target is not uniquely bound to the request observation")
        return {
            "expected_window_id": parameters["window_id"],
            "expected_element_id": parameters["element_id"],
            "expected_role": binding.role,
            "expected_label": binding.label,
            "expected_ax_identifier": binding.ax_identifier or "",
        }

    def execute(
        self,
        action: ComputerUseAction,
        parameters: dict[str, Any],
        timeout_seconds: int,
    ) -> ComputerUseResult:
        if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool):
            return ComputerUseResult(False, "Invalid macOS computer-use timeout")
        if timeout_seconds < 1 or timeout_seconds > 120:
            return ComputerUseResult(False, "macOS computer-use timeout is outside the allowed range")
        if not isinstance(parameters, dict):
            return ComputerUseResult(False, "Computer-use parameters must be a dictionary")
        if platform.system() != "Darwin":
            return ComputerUseResult(False, "macOS adapter used on a non-macOS host")
        if action not in self._SUPPORTED:
            return ComputerUseResult(False, "macOS action is not implemented")

        if action is ComputerUseAction.OBSERVE_RUNNING_APPLICATIONS:
            if parameters:
                return ComputerUseResult(False, "Running-application discovery does not accept model-selected targets")
            if timeout_seconds > 30:
                return ComputerUseResult(False, "Running-application discovery timeout must not exceed 30 seconds")
            request_id = ProcessManager.current_request_id()
            if not isinstance(request_id, str) or not request_id:
                return ComputerUseResult(False, "Owning request identity is unavailable; discovery evidence was not registered")
            try:
                raw_discovery = MacOSAccessibilityObserver(self._process_manager).discover_running_applications(
                    timeout_seconds=timeout_seconds,
                )
                # Keep the product Action contract stable and separate from the
                # richer local diagnostic: no per-app diagnostics or process IDs
                # cross the Product Evidence / Provider boundary.
                discovery = {
                    "schema_version": 1,
                    "status": raw_discovery["status"],
                    "observed_at": raw_discovery["observed_at"],
                    "applications": [
                        {
                            "application_id": app["application_id"],
                            "name": app["name"],
                            "windows": app["windows"],
                        }
                        for app in raw_discovery["applications"]
                        if isinstance(app, dict)
                        and isinstance(app.get("application_id"), str)
                        and app["application_id"]
                        and app.get("accessibility_status") != "identity_unavailable"
                    ],
                }
                evidence_bytes = json.dumps(
                    discovery, ensure_ascii=False, separators=(",", ":")
                ).encode("utf-8")
                envelope = self._capability_registry.capture_evidence(
                    self,
                    capability_id="ui.accessibility",
                    operation="discover_running_applications",
                    request_id=request_id,
                    source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                    target_kind="desktop",
                    target_id="running-applications:v1",
                    locator="running-applications:v1",
                    observed_at=discovery["observed_at"],
                    content=evidence_bytes,
                    content_type="application/json",
                    completeness=(
                        EvidenceCompleteness.COMPLETE
                        if discovery["status"] == "complete"
                        else EvidenceCompleteness.TRUNCATED
                    ),
                )
                discovery["evidence"] = envelope.to_dict()
                return ComputerUseResult(
                    True, "macOS running-application Accessibility discovery completed",
                    discovery,
                )
            except (OSError, RuntimeError, TypeError, ValueError) as exc:
                return ComputerUseResult(False, str(exc))

        if action is ComputerUseAction.OBSERVE_UI_TEXT:
            expected = {"application_id"}
            if set(parameters) not in (expected, expected | {"window_id"}):
                return ComputerUseResult(
                    False,
                    "Text observation parameters contain unexpected or missing fields",
                )
            try:
                observation = MacOSAccessibilityObserver(self._process_manager).observe(
                    application_id=parameters["application_id"],
                    window_id=parameters.get("window_id"),
                    timeout_seconds=timeout_seconds,
                )
                if observation.get("status") in {"complete", "truncated"}:
                    request_id = ProcessManager.current_request_id()
                    if not isinstance(request_id, str) or not request_id:
                        return ComputerUseResult(False, "Owning request identity is unavailable; observation snapshot was not registered")
                    observation_ref = self._observation_registry.register(
                        request_id=request_id,
                        observation=observation,
                    )
                    observation["observation_ref"] = observation_ref
                    evidence_bytes = json.dumps(
                        observation, ensure_ascii=False, separators=(",", ":")
                    ).encode("utf-8")
                    envelope = self._capability_registry.capture_evidence(
                        self, capability_id="ui.accessibility",
                        operation="observe_ui_text", request_id=request_id,
                        source_kind=EvidenceSourceKind.MACOS_ACCESSIBILITY,
                        target_kind="application", target_id=observation["application_id"],
                        locator=f"focused-window:{observation['window_id']}",
                        observed_at=observation["observed_at"], content=evidence_bytes,
                        content_type="application/json",
                        completeness=(EvidenceCompleteness.COMPLETE if observation["status"] == "complete" else EvidenceCompleteness.TRUNCATED),
                    )
                    observation["evidence"] = envelope.to_dict()
                return ComputerUseResult(True, "macOS UI text observation completed", observation)
            except (OSError, RuntimeError, TypeError, ValueError) as exc:
                return ComputerUseResult(False, str(exc))

        if action is ComputerUseAction.IMPORT_PAYLOAD:
            if self._payload_transfer is None:
                return ComputerUseResult(False, "Trusted macOS payload transfer is not configured")
            request_id = ProcessManager.current_request_id()
            if not isinstance(request_id, str) or not request_id:
                return ComputerUseResult(False, "Owning request identity is unavailable")
            result = self._payload_transfer.open_approved_payload(
                payload_ref=parameters.get("payload_ref"),
                request_id=request_id,
                expected_sha256=parameters.get("sha256"),
                expected_media_type=parameters.get("media_type"),
                expected_source=parameters.get("payload_source"),
                target_application=parameters.get("target_application"),
                timeout_seconds=timeout_seconds,
            )
            # A successful `open` dispatch is not proof that the target
            # application accepted or imported the content. Keep the canonical
            # execution result conservative so the use case records UNKNOWN.
            return ComputerUseResult(
                False,
                result.message,
                {"transfer_ref": result.transfer_ref, "status": result.status},
            )

        if action is ComputerUseAction.RUN_PROCESS:
            if self._terminal_boundary is None:
                return ComputerUseResult(False, "Terminal/process boundary is not configured")
            request = TerminalProcessRequest(
                executable=parameters.get("executable"),
                arguments=parameters.get("arguments", []),
                cwd=parameters.get("cwd", "."),
                timeout_seconds=timeout_seconds,
            )
            result = self._terminal_boundary.execute(request)
            return ComputerUseResult(
                result.success,
                result.message,
                {
                    "executable": request.executable,
                    "arguments": list(request.arguments),
                    "cwd": request.cwd,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "return_code": result.return_code,
                    "timed_out": result.timed_out,
                    "cancelled": result.cancelled,
                },
                cancelled=result.cancelled,
            )

        if action in {ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT}:
            request_id = ProcessManager.current_request_id()
            if not self.revalidate_observation_target(
                request_id, action, parameters, timeout_seconds
            ):
                return ComputerUseResult(
                    False,
                    "UI target is stale, ambiguous, or no longer matches the approved observation",
                    {"verification": {"status": "target_revalidation_failed"}},
                )

        if action in {
            ComputerUseAction.CLICK,
            ComputerUseAction.TYPE_TEXT,
            ComputerUseAction.PRESS_KEY,
        }:
            operation = {
                ComputerUseAction.CLICK: "click",
                ComputerUseAction.TYPE_TEXT: "type_text",
                ComputerUseAction.PRESS_KEY: "press_key",
            }[action]
            try:
                target_pid = PointerKeyboardBoundary(
                    MacOSPointerKeyboardAdapter(self._process_manager)
                ).execute(
                    PointerKeyboardRequest(
                        operation,
                        {
                            key: value for key, value in parameters.items()
                            if key in (
                                {"x", "y", "target_application"} if operation == "click"
                                else {"text", "target_application"} if operation == "type_text"
                                else {"key", "target_application"}
                            )
                        } | (
                            {"expected_pid": parameters["process_id"]}
                            if operation in {"click", "type_text"} else {}
                        ) | (
                            {
                                "expected_process_instance_id": parameters["process_instance_id"],
                                **self._expected_text_target_parameters(request_id, parameters),
                            }
                            if operation == "type_text" else {}
                        ),
                    ),
                    timeout_seconds,
                )
            except _MacOSOperationCancelled as exc:
                return ComputerUseResult(False, str(exc), cancelled=True)
            except (OSError, RuntimeError, TypeError, ValueError, subprocess.TimeoutExpired) as exc:
                return ComputerUseResult(False, str(exc))
            if not isinstance(target_pid, int) or isinstance(target_pid, bool) or target_pid <= 0:
                return ComputerUseResult(False, "macOS input helper did not confirm the target process identity")
            if (
                action in {ComputerUseAction.CLICK, ComputerUseAction.TYPE_TEXT}
                and target_pid != parameters["process_id"]
            ):
                return ComputerUseResult(
                    False,
                    "Target process identity changed between Accessibility revalidation and input dispatch",
                    {"verification": {"status": "target_process_changed"}},
                )
            verification_method = (
                "system_events_frontmost_check_coregraphics_unicode_event"
                if action is ComputerUseAction.TYPE_TEXT
                else "osascript_target_process_frontmost_check"
            )
            if action is ComputerUseAction.TYPE_TEXT:
                return ComputerUseResult(
                    False,
                    "macOS Unicode input was dispatched to the focused editable element, but text insertion is unverified; submit a separate OBSERVE_UI_TEXT proposal to inspect the result",
                    {"verification": {
                        "status": "dispatch_unverified",
                        "method": verification_method,
                        "target_application": parameters["target_application"],
                        "target_pid": target_pid,
                        "claim": "the helper confirmed a focused editable element and posted Unicode events; document content was not read back",
                    }},
                )
            return ComputerUseResult(
                True,
                "macOS input helper completed for the selected application; UI effect was not independently observed",
                {"verification": {
                    "status": "helper_completed",
                    "method": verification_method,
                    "target_application": parameters["target_application"],
                    "target_pid": target_pid,
                    "claim": "the selected process was uniquely resolved and frontmost before input; resulting UI effect is not asserted",
                }},
            )

        application = parameters.get("application")
        if (
            not isinstance(application, str)
            or not application.strip()
            or len(application) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application)
        ):
            return ComputerUseResult(False, "A valid application name is required")
        application = application.strip()
        verification_application = application
        verification_identity_property = "name"
        if (
            action is ComputerUseAction.LAUNCH_APPLICATION
            and installed_application_name_is_ambiguous(application)
        ):
            return ComputerUseResult(
                False,
                "Application name matches multiple installed applications",
            )
        try:
            if action is ComputerUseAction.LAUNCH_APPLICATION:
                application_bundle_id = application_id_for_name(application)
                if application_bundle_id is not None:
                    command = ["open", "-b", application_bundle_id]
                    verification_application = application_bundle_id
                    verification_identity_property = "bundle identifier"
                else:
                    command = ["open", "-a", application]
            elif action is ComputerUseAction.FOCUS_APPLICATION:
                command = [
                    "osascript",
                    "-e",
                    self._focus_application_script(application),
                ]
            else:
                script = f'tell application "{self._escape_applescript(application)}" to quit'
                command = ["osascript", "-e", script]
            if self._process_manager is not None:
                managed = self._process_manager.run(
                    command[0],
                    command[1:],
                    Path.cwd(),
                    timeout_seconds,
                )
                if managed.cancelled:
                    return ComputerUseResult(
                        False,
                        "macOS application operation was terminated",
                        cancelled=True,
                    )
                if managed.timed_out:
                    return ComputerUseResult(False, "macOS application operation timed out")
                if not managed.success:
                    detail = (managed.stderr or managed.stdout).strip()
                    return ComputerUseResult(
                        False,
                        detail or managed.message or "macOS application operation failed",
                    )
                expected_pid = None
                if action is ComputerUseAction.FOCUS_APPLICATION:
                    expected_pid = self._parse_application_process_id(managed.stdout)
                    if expected_pid is None:
                        return ComputerUseResult(
                            False,
                            "macOS focus dispatch did not confirm a stable application process identity",
                            {"verification": {"status": "unknown", "method": "unique_system_events_process"}},
                        )
                return self._verify_application_state(
                    action,
                    verification_application,
                    timeout_seconds,
                    expected_pid=expected_pid,
                    identity_property=verification_identity_property,
                )

            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                shell=False,
            )
        except subprocess.TimeoutExpired:
            return ComputerUseResult(False, "macOS application operation timed out")
        except OSError as exc:
            return ComputerUseResult(False, f"macOS application operation failed: {exc}")
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            return ComputerUseResult(False, detail or "macOS application operation failed")
        if action is ComputerUseAction.FOCUS_APPLICATION:
            dispatch_pid = self._parse_application_process_id(completed.stdout)
            if dispatch_pid is None:
                return ComputerUseResult(
                    False,
                    "macOS focus dispatch did not confirm a stable application process identity",
                    {"verification": {"status": "unknown", "method": "unique_system_events_process"}},
                )
        else:
            dispatch_pid = None
        if self._process_manager is None:
            return ComputerUseResult(
                True,
                "macOS application helper completed; post-action state was not independently verified",
                {"verification": {"status": "unavailable", "method": "no_managed_process_boundary"}},
            )
        return self._verify_application_state(
            action,
            verification_application,
            timeout_seconds,
            expected_pid=dispatch_pid,
            identity_property=verification_identity_property,
        )

    def _verify_application_state(
        self,
        action,
        application: str,
        timeout_seconds: int,
        *,
        expected_pid: int | None = None,
        identity_property: str = "name",
    ) -> ComputerUseResult:
        if action is ComputerUseAction.CLOSE_APPLICATION:
            observed = self._read_unique_application_process_state(
                application,
                state_property="running",
                timeout_seconds=timeout_seconds,
                require_absent=True,
            )
            expected = "false"
            property_name = "closed"
        else:
            state_property = (
                "frontmost" if action is ComputerUseAction.FOCUS_APPLICATION else "running"
            )
            observed = self._read_unique_application_process_state(
                application,
                state_property=state_property,
                timeout_seconds=timeout_seconds,
                expected_pid=expected_pid,
                identity_property=identity_property,
            )
            expected = "true"
            property_name = state_property
        if observed is None:
            return ComputerUseResult(
                False,
                "macOS post-action verification could not establish a unique application process",
                {"verification": {"status": "unknown", "method": "unique_system_events_process"}},
            )
        _, matched_state = observed
        actual = "true" if matched_state else "false"
        verified = actual == expected
        return ComputerUseResult(
            verified,
            "macOS application state verified" if verified else "macOS application state did not match the requested outcome",
            {"verification": {
                "status": "verified" if verified else "mismatch",
                "method": "unique_system_events_process",
                "source_adapter_id": "macos.accessibility",
                "action": action.value,
                "application": application,
                "request_id": ProcessManager.current_request_id(),
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "property": property_name,
                "expected": expected,
                "actual": actual,
            }},
        )

    @staticmethod
    def _focus_application_script(application: str) -> str:
        escaped = MacOSComputerAdapter._escape_applescript(application)
        identity_property = "name"
        return "\n".join((
            'tell application "System Events"',
            f' set matchingProcesses to every application process whose {identity_property} is "{escaped}"',
            ' if (count of matchingProcesses) is not 1 then error "Target application process is missing or ambiguous"',
            ' set targetProcess to item 1 of matchingProcesses',
            ' set targetPid to unix id of targetProcess',
            ' if targetPid is 0 then error "Target application process identity is invalid"',
            ' set frontmost of targetProcess to true',
            ' if (unix id of targetProcess) is not targetPid then error "Target application process identity changed during focus"',
            ' return targetPid as text',
            'end tell',
        ))

    def capture_task_postcondition(
        self,
        *,
        request_id: str,
        application_id: str,
        condition: str,
    ) -> dict[str, Any] | None:
        """Capture one fresh Task postcondition through the trusted local adapter."""
        if (
            platform.system() != "Darwin"
            or self._process_manager is None
            or not isinstance(request_id, str)
            or not request_id
            or request_id != request_id.strip()
            or len(request_id) > 256
            or not isinstance(condition, str)
            or condition not in {"application_running", "application_focused"}
        ):
            return None
        try:
            observation = MacOSAccessibilityObserver(self._process_manager).capture_task_postcondition(
                request_id=request_id,
                application_id=application_id,
                condition=condition,
                timeout_seconds=15,
            )
        except Exception:  # noqa: BLE001 - external observer failures must fail closed.
            # The native observer is an external process boundary; fail closed.
            return None
        if not isinstance(observation, dict):
            return None
        required = {
            "schema_version", "status", "application_id", "condition", "observed",
            "pid", "process_instance_id", "observed_at", "source_adapter_id",
            "capability_id", "capability_operation",
        }
        if (
            set(observation) != required
            or type(observation.get("schema_version")) is not int
            or observation.get("schema_version") != 1
            or observation.get("status") != "complete"
            or observation.get("application_id") != application_id
            or observation.get("condition") != condition
            or type(observation.get("observed")) is not bool
            or type(observation.get("pid")) is not int
            or observation["pid"] <= 0
            or not isinstance(observation.get("process_instance_id"), str)
            or re.fullmatch(
                rf"{observation['pid']}:[0-9]{{1,16}}",
                observation["process_instance_id"],
            ) is None
            or observation.get("source_adapter_id") != "macos.accessibility"
            or observation.get("capability_id") != "ui.accessibility"
            or observation.get("capability_operation") != "verify_application_state"
            or not isinstance(observation.get("observed_at"), str)
        ):
            return None
        return {
            "schema_version": observation["schema_version"],
            "application_id": application_id,
            "condition": condition,
            "observed": observation["observed"],
            "pid": observation["pid"],
            "process_instance_id": observation["process_instance_id"],
            "observed_at": observation["observed_at"],
            "source_adapter_id": observation["source_adapter_id"],
            "capability_id": observation["capability_id"],
            "capability_operation": observation["capability_operation"],
        }

    def _read_unique_application_process_state(
        self,
        application: str,
        *,
        state_property: str,
        timeout_seconds: int,
        expected_pid: int | None = None,
        request_id: str | None = None,
        require_absent: bool = False,
        identity_property: str = "name",
    ) -> tuple[int, bool] | None:
        if (
            self._process_manager is None
            or not isinstance(application, str)
            or not application
            or application != application.strip()
            or len(application) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application)
            or state_property not in {"running", "frontmost"}
            or identity_property not in {"name", "bundle identifier"}
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= 120
            or (expected_pid is not None and (type(expected_pid) is not int or expected_pid <= 0))
        ):
            return None
        escaped = self._escape_applescript(application)
        if require_absent:
            script = "\n".join((
                'tell application "System Events"',
                f' set matchingProcesses to every application process whose {identity_property} is "{escaped}"',
                ' return (count of matchingProcesses) as text',
                'end tell',
            ))
        else:
            observed_expression = (
                "true" if state_property == "running" else "(frontmost of targetProcess) as text"
            )
            lines = [
                'tell application "System Events"',
                f' set matchingProcesses to every application process whose {identity_property} is "{escaped}"',
                ' if (count of matchingProcesses) is not 1 then error "Target application process is missing or ambiguous"',
                ' set targetProcess to item 1 of matchingProcesses',
                ' set targetPid to unix id of targetProcess',
                ' if targetPid is 0 then error "Target application process identity is invalid"',
            ]
            if expected_pid is not None:
                lines.append(
                    f' if targetPid is not {expected_pid} then error "Target application process identity changed"'
                )
            lines.extend((
                f' set observedValue to {observed_expression}',
                ' if (unix id of targetProcess) is not targetPid then error "Target application process identity changed during verification"',
                ' return (targetPid as text) & "|" & (observedValue as text)',
                'end tell',
            ))
            script = "\n".join(lines)
        active_request_id = request_id or ProcessManager.current_request_id()
        token = ProcessManager.set_request_id(active_request_id) if active_request_id else None
        try:
            try:
                checked = self._process_manager.run(
                    "osascript", ["-e", script], Path.cwd(), timeout_seconds
                )
            except (OSError, RuntimeError, TypeError, ValueError, subprocess.TimeoutExpired):
                return None
        finally:
            if active_request_id:
                ProcessManager.reset_request_id(token)
        if checked.cancelled or checked.timed_out or not checked.success:
            return None
        output = (checked.stdout or "").strip()
        if require_absent:
            try:
                count = int(output)
            except (TypeError, ValueError):
                return None
            if count < 0:
                return None
            return (0, count > 0)
        parts = output.split("|")
        if len(parts) != 2 or parts[1].lower() not in {"true", "false"}:
            return None
        try:
            process_id = int(parts[0])
        except (TypeError, ValueError):
            return None
        if process_id <= 0 or (expected_pid is not None and process_id != expected_pid):
            return None
        return process_id, parts[1].lower() == "true"

    @staticmethod
    def _parse_application_process_id(value: str | None) -> int | None:
        try:
            process_id = int((value or "").strip())
        except (TypeError, ValueError):
            return None
        return process_id if process_id > 0 else None

    @staticmethod
    def _escape_applescript(value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')
