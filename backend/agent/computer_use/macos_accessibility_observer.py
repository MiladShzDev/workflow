"""Read-only, bounded macOS Accessibility text observation."""
from __future__ import annotations

import json
import re
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from agent.computer_use.text_contract import (
    ObservedUIElement,
    TextObservationResult,
    TextObservationStatus,
)
from agent.process_manager import ProcessManager


def _has_text_beyond_window_chrome(raw: dict[str, Any]) -> bool:
    """Return whether AX exposed text beyond a repeated window title.

    Electron can expose a native AXWindow/AXGroup shell while withholding its
    Chromium web-content tree. A successful AXChildren walk alone is therefore
    insufficient evidence of a useful UI-text observation.
    """
    window_title = raw.get("window_id")
    normalized_title = (
        " ".join(window_title.split()).casefold()
        if isinstance(window_title, str)
        else ""
    )

    def is_content(value: Any) -> bool:
        if not isinstance(value, str):
            return False
        normalized = " ".join(value.split()).casefold()
        return bool(normalized) and normalized != normalized_title

    text = raw.get("text")
    if isinstance(text, str) and any(is_content(line) for line in text.splitlines()):
        return True

    elements = raw.get("elements")
    if isinstance(elements, list):
        for element in elements:
            if not isinstance(element, dict):
                continue
            if is_content(element.get("label")) or is_content(element.get("value")):
                return True
    return False


class MacOSAccessibilityObserver:
    """Extract bounded AX text from one uniquely identified application-focused window."""

    def __init__(self, process_manager: ProcessManager | None = None):
        self._process_manager = process_manager

    def revalidate_target(self, binding, *, timeout_seconds: int = 10) -> dict[str, Any] | None:
        """Re-observe the live focused window and require the exact process/AX target."""
        required = (
            "request_id", "application_id", "window_id", "element_id",
            "process_id", "process_instance_id", "ax_identifier", "role", "label",
        )
        if any(not hasattr(binding, name) for name in required):
            return None
        try:
            current = self.observe(
                application_id=binding.application_id,
                window_id=binding.window_id,
                timeout_seconds=timeout_seconds,
            )
        except (OSError, RuntimeError, TypeError, ValueError):
            return None
        if (
            current.get("status") != "complete"
            or current.get("application_id") != binding.application_id
            or current.get("window_id") != binding.window_id
            or current.get("process_id") != binding.process_id
            or current.get("process_instance_id") != binding.process_instance_id
        ):
            return None
        if binding.ax_identifier:
            matches = [
                item for item in current.get("elements", [])
                if isinstance(item, dict)
                and item.get("identity_stable") is True
                and item.get("ax_identifier") == binding.ax_identifier
                and item.get("element_id") == binding.element_id
                and item.get("role") == binding.role
                and item.get("label", "") == binding.label
            ]
        else:
            if (
                binding.role not in {"AXTextField", "AXTextArea"}
                or re.fullmatch(r"window\.0(?:\.\d+){1,32}", binding.element_id) is None
            ):
                return None
            matches = [
                item for item in current.get("elements", [])
                if isinstance(item, dict)
                and item.get("identity_stable") is False
                and not item.get("ax_identifier")
                and item.get("element_id") == binding.element_id
                and item.get("role") == binding.role
                and item.get("label", "") == binding.label
                and item.get("focused") is True
                and item.get("editable") is True
            ]
            equivalent_targets = [
                item for item in current.get("elements", [])
                if isinstance(item, dict)
                and item.get("role") == binding.role
                and item.get("label", "") == binding.label
                and item.get("focused") is True
                and item.get("editable") is True
            ]
            if len(equivalent_targets) != 1:
                return None
        return matches[0] if len(matches) == 1 else None

    def discover_running_applications(self, *, timeout_seconds: int = 15) -> dict[str, Any]:
        """Return a bounded, read-only inventory from macOS Accessibility APIs."""
        if platform.system() != "Darwin":
            raise RuntimeError("macOS Accessibility discovery is available only on macOS")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
            raise ValueError("Accessibility discovery timeout must be between 1 and 30 seconds")

        payload = json.dumps(
            {
                "scope": "running_applications",
                "timeout_seconds": timeout_seconds,
                "max_applications": 100,
                "max_windows": 100,
            },
            separators=(",", ":"),
        ).encode("utf-8")
        helper = Path(__file__).with_name("macos_accessibility_observer.swift")
        if helper.is_symlink() or not helper.is_file():
            raise RuntimeError("Trusted macOS Accessibility observer helper is unavailable")

        if self._process_manager is not None:
            managed = self._process_manager.run(
                "/usr/bin/swift", [str(helper)], Path.cwd(), timeout_seconds,
                input_data=payload,
            )
            if managed.cancelled:
                raise RuntimeError("macOS Accessibility discovery was cancelled")
            if managed.timed_out:
                raise RuntimeError("macOS Accessibility discovery timed out")
            if not managed.success:
                detail = (managed.stderr or managed.stdout).strip()
                raise RuntimeError(detail or "macOS Accessibility discovery failed")
            output = managed.stdout
        else:
            try:
                completed = subprocess.run(
                    ["/usr/bin/swift", str(helper)],
                    input=payload, check=False, capture_output=True,
                    timeout=timeout_seconds, shell=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("macOS Accessibility discovery timed out") from exc
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout).decode(
                    "utf-8", errors="replace"
                ).strip()
                raise RuntimeError(detail or "macOS Accessibility discovery failed")
            output = completed.stdout.decode("utf-8", errors="strict")

        try:
            raw = json.loads(output)
        except (TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("macOS Accessibility discovery returned invalid JSON") from exc
        try:
            encoded_result = json.dumps(
                raw, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError) as exc:
            raise RuntimeError("macOS Accessibility discovery returned non-JSON content") from exc
        if len(encoded_result) > 60 * 1024:
            raise RuntimeError("macOS Accessibility discovery exceeded the result byte bound")
        if (
            not isinstance(raw, dict)
            or set(raw) != {"schema_version", "status", "observed_at", "applications", "background_applications", "helper_processes", "truncation_reasons"}
            or raw.get("schema_version") != 3
            or not isinstance(raw.get("status"), str)
            or raw.get("status") not in {"complete", "truncated", "unavailable"}
            or not isinstance(raw.get("truncation_reasons"), list)
            or len(raw["truncation_reasons"]) > 7
            or any(not isinstance(reason, str) or reason not in {"time_budget_exhausted", "application_limit_reached", "window_limit_reached", "application_identity_unavailable", "accessibility_windows_unavailable", "response_size_limit", "process_category_limit_reached"} for reason in raw["truncation_reasons"])
            or len(set(raw["truncation_reasons"])) != len(raw["truncation_reasons"])
            or (raw["status"] == "complete" and raw["truncation_reasons"])
            or (raw["status"] == "truncated" and not raw["truncation_reasons"])
            or (raw["status"] == "unavailable" and raw["truncation_reasons"])
            or not isinstance(raw.get("observed_at"), str)
            or any(not isinstance(raw.get(key), list) or len(raw[key]) > 100 for key in ("applications", "background_applications", "helper_processes"))
        ):
            raise RuntimeError("macOS Accessibility discovery returned an invalid result shape")
        if raw["status"] == "unavailable":
            raise RuntimeError("macOS Accessibility trust is unavailable for the observer process")
        total_windows = 0
        for app in raw["applications"]:
            if (
                not isinstance(app, dict) or set(app) != {"application_id", "name", "windows", "accessibility_status"}
                or not isinstance(app.get("accessibility_status"), str)
                or app.get("accessibility_status") not in {"available", "no_windows", "hidden", "windows_unavailable", "identity_unavailable"}
                or (app.get("accessibility_status") != "identity_unavailable" and (not isinstance(app.get("application_id"), str) or not app["application_id"]))
                or (app.get("application_id") is not None and (
                    not isinstance(app["application_id"], str) or not app["application_id"] or len(app["application_id"]) > 256
                    or "/" in app["application_id"] or "\\" in app["application_id"]
                    or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in app["application_id"])))
                or not isinstance(app.get("name"), str) or not app["name"] or len(app["name"]) > 256
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in app["name"])
                or not isinstance(app.get("windows"), list)
                or (app.get("accessibility_status") != "available" and bool(app.get("windows")))
            ):
                raise RuntimeError("macOS Accessibility discovery returned invalid application metadata")
            total_windows += len(app["windows"])
            if total_windows > 100 or any(not isinstance(t, str) or not t or len(t) > 256 or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in t) for t in app["windows"]):
                raise RuntimeError("macOS Accessibility discovery exceeded its window-title bounds")
        for category in ("background_applications", "helper_processes"):
            for item in raw[category]:
                bundle_id = item.get("application_id") if isinstance(item, dict) else None
                if (not isinstance(item, dict) or set(item) != {"application_id", "name"}
                    or not isinstance(item.get("name"), str) or not item["name"] or len(item["name"]) > 256
                    or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in item["name"])
                    or (bundle_id is not None and (not isinstance(bundle_id, str) or not bundle_id or len(bundle_id) > 256 or "/" in bundle_id or "\\" in bundle_id or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in bundle_id)))):
                    raise RuntimeError("macOS Accessibility discovery returned invalid process metadata")
        return raw

    def capture_task_postcondition(
        self,
        *,
        request_id: str,
        application_id: str,
        condition: str,
        timeout_seconds: int = 15,
    ) -> dict[str, Any] | None:
        """Capture exact Task application state using the trusted AX helper."""
        if platform.system() != "Darwin":
            raise RuntimeError("macOS Accessibility verification is available only on macOS")
        if (
            self._process_manager is None
            or not isinstance(request_id, str)
            or not request_id
            or request_id != request_id.strip()
            or len(request_id) > 256
            or not isinstance(application_id, str)
            or not application_id
            or application_id != application_id.strip()
            or len(application_id) > 256
            or "/" in application_id
            or "\\" in application_id
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
            or not isinstance(condition, str)
            or condition not in {"application_running", "application_focused"}
            or type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= 30
        ):
            raise ValueError("Task postcondition observation request is invalid")

        payload = json.dumps(
            {
                "scope": "task_postcondition",
                "application_id": application_id,
                "condition": condition,
                "timeout_seconds": timeout_seconds,
            },
            separators=(",", ":"),
        ).encode("utf-8")
        helper = Path(__file__).with_name("macos_accessibility_observer.swift")
        if helper.is_symlink() or not helper.is_file():
            raise RuntimeError("Trusted macOS Accessibility observer helper is unavailable")

        request_token = ProcessManager.set_request_id(request_id)
        try:
            managed = self._process_manager.run(
                "/usr/bin/swift",
                [str(helper)],
                Path.cwd(),
                timeout_seconds,
                input_data=payload,
            )
        finally:
            ProcessManager.reset_request_id(request_token)
        if managed.cancelled:
            raise RuntimeError("Task postcondition Accessibility observation was cancelled")
        if managed.timed_out:
            raise RuntimeError("Task postcondition Accessibility observation timed out")
        if not managed.success:
            detail = (managed.stderr or managed.stdout).strip()
            raise RuntimeError(
                detail or "Task postcondition Accessibility observation failed"
            )
        try:
            raw = json.loads(managed.stdout)
        except (TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                "Task postcondition Accessibility helper returned invalid JSON"
            ) from exc
        required = {
            "schema_version", "status", "application_id", "condition", "observed",
            "pid", "process_instance_id", "observed_at", "source_adapter_id",
            "capability_id", "capability_operation",
        }
        if (
            not isinstance(raw, dict)
            or set(raw) != required
            or type(raw.get("schema_version")) is not int
            or raw.get("schema_version") != 1
            or raw.get("application_id") != application_id
            or raw.get("condition") != condition
            or raw.get("status") not in {"complete", "unavailable"}
            or raw.get("source_adapter_id") != "macos.accessibility"
            or raw.get("capability_id") != "ui.accessibility"
            or raw.get("capability_operation") != "verify_application_state"
        ):
            raise RuntimeError(
                "Task postcondition Accessibility helper returned an invalid result"
            )
        if raw["status"] == "unavailable":
            return None
        process_id = raw.get("pid")
        process_instance_id = raw.get("process_instance_id")
        observed_at = raw.get("observed_at")
        if (
            type(raw.get("observed")) is not bool
            or type(process_id) is not int
            or process_id <= 0
            or not isinstance(process_instance_id, str)
            or re.fullmatch(rf"{process_id}:[0-9]{{1,16}}", process_instance_id) is None
            or not isinstance(observed_at, str)
        ):
            raise RuntimeError(
                "Task postcondition Accessibility helper returned malformed evidence"
            )
        try:
            timestamp = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise RuntimeError(
                "Task postcondition Accessibility helper returned malformed timestamp"
            ) from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise RuntimeError(
                "Task postcondition Accessibility helper returned a naive timestamp"
            )
        return raw

    def observe(
        self,
        *,
        application_id: str,
        window_id: str | None = None,
        timeout_seconds: int = 15,
    ) -> dict[str, Any]:
        if platform.system() != "Darwin":
            raise RuntimeError("macOS Accessibility observation is available only on macOS")
        if (
            not isinstance(application_id, str)
            or not application_id
            or application_id != application_id.strip()
            or len(application_id) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in application_id)
        ):
            raise ValueError("A valid application bundle identifier is required")
        if window_id is not None and (
            not isinstance(window_id, str)
            or not window_id
            or window_id != window_id.strip()
            or len(window_id) > 256
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in window_id)
        ):
            raise ValueError("A valid window identifier is required")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
            raise ValueError("Accessibility observation timeout must be between 1 and 30 seconds")

        payload = json.dumps(
            {
                "application_id": application_id,
                "window_id": window_id,
                "timeout_seconds": timeout_seconds,
                "max_text_chars": 16_384,
                "max_elements": 256,
            },
            separators=(",", ":"),
        ).encode("utf-8")
        helper = Path(__file__).with_name("macos_accessibility_observer.swift")
        if helper.is_symlink() or not helper.is_file():
            raise RuntimeError("Trusted macOS Accessibility observer helper is unavailable")

        if self._process_manager is not None:
            managed = self._process_manager.run(
                "/usr/bin/swift",
                [str(helper)],
                Path.cwd(),
                timeout_seconds,
                input_data=payload,
            )
            if managed.cancelled:
                raise RuntimeError("macOS Accessibility observation was cancelled")
            if managed.timed_out:
                raise RuntimeError("macOS Accessibility observation timed out")
            if not managed.success:
                detail = (managed.stderr or managed.stdout).strip()
                raise RuntimeError(detail or "macOS Accessibility observer failed")
            output = managed.stdout
        else:
            try:
                completed = subprocess.run(
                    ["/usr/bin/swift", str(helper)],
                    input=payload,
                    check=False,
                    capture_output=True,
                    timeout=timeout_seconds,
                    shell=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("macOS Accessibility observation timed out") from exc
            if completed.returncode != 0:
                detail = (completed.stderr or completed.stdout).decode(
                    "utf-8", errors="replace"
                ).strip()
                raise RuntimeError(detail or "macOS Accessibility observer failed")
            output = completed.stdout.decode("utf-8", errors="strict")

        try:
            raw = json.loads(output)
        except (TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("macOS Accessibility observer returned invalid JSON") from exc
        if not isinstance(raw, dict) or set(raw) != {
            "schema_version", "status", "application_id", "window_id", "observed_at",
            "process_id", "process_instance_id", "text", "elements"
        } or raw.get("schema_version") != 1:
            raise RuntimeError("macOS Accessibility observer returned an invalid result shape")
        if raw["application_id"] != application_id:
            raise RuntimeError("macOS Accessibility observer returned a mismatched application identity")
        try:
            status = TextObservationStatus(raw["status"])
        except (TypeError, ValueError) as exc:
            raise RuntimeError("macOS Accessibility observer returned an invalid status") from exc
        if (
            status is TextObservationStatus.COMPLETE
            and not _has_text_beyond_window_chrome(raw)
        ):
            # Electron/Chromium apps may expose only native window chrome while
            # their web-content accessibility tree is unavailable. Do not
            # promote a title-only traversal to a complete UI-text observation.
            status = TextObservationStatus.UNSUPPORTED
            raw = dict(raw, text="", elements=[])
        observed_window = raw["window_id"]
        if status in {TextObservationStatus.COMPLETE, TextObservationStatus.TRUNCATED}:
            if not isinstance(observed_window, str) or not observed_window or observed_window != observed_window.strip():
                raise RuntimeError("macOS Accessibility observer did not identify a unique focused window")
            if window_id is not None and observed_window != window_id:
                raise RuntimeError("macOS Accessibility observer returned a mismatched focused window identity")
        elif window_id is not None and observed_window not in (None, window_id):
            raise RuntimeError("macOS Accessibility observer returned a mismatched focused window identity")
        try:
            if not isinstance(raw["elements"], list):
                raise ValueError("elements must be a list")
            elements = tuple(
                ObservedUIElement(
                    element_id=item["element_id"],
                    role=item["role"],
                    label=item.get("label", ""),
                    value=item.get("value", ""),
                    enabled=item.get("enabled"),
                    focused=item.get("focused"),
                    editable=item.get("editable"),
                    bounds=item.get("bounds"),
                    ax_identifier=item.get("ax_identifier"),
                    identity_stable=item.get("identity_stable", False),
                )
                for item in raw["elements"]
                if isinstance(item, dict)
            )
            if len(elements) != len(raw["elements"]):
                raise ValueError("element must be an object")
            result = TextObservationResult(
                status=status,
                application_id=raw["application_id"],
                window_id=raw["window_id"],
                observed_at=raw["observed_at"],
                text=raw["text"],
                elements=elements,
                process_id=raw.get("process_id"),
                process_instance_id=raw.get("process_instance_id"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError("macOS Accessibility observer returned invalid bounded content") from exc
        return result.to_model_payload()
