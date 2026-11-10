"""Isolated local-only diagnostics for the read-only macOS AX inventory."""
from __future__ import annotations
import hashlib
import json
import platform
import secrets
import threading
import time
from datetime import datetime
from typing import Any
from agent.computer_use.macos_accessibility_observer import MacOSAccessibilityObserver
from agent.process_manager import ProcessManager


class RunningApplicationDiagnosticError(RuntimeError):
    """Stable diagnostic failure without exposing helper output or window titles."""
    def __init__(self, code: str, *, retry_after: int | None = None):
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after


class RunningApplicationDiagnosticService:
    """One-at-a-time, memory-only diagnostic; not a Computer Use Action."""
    TIMEOUT_SECONDS = 10
    COOLDOWN_SECONDS = 2.0
    MAX_RESPONSE_BYTES = 64 * 1024

    def __init__(self, process_manager: ProcessManager, observer: MacOSAccessibilityObserver | None = None) -> None:
        self._process_manager = process_manager
        self._observer = observer or MacOSAccessibilityObserver(process_manager)
        self._lock = threading.Lock()
        self._active = False
        self._last_started_at = 0.0
        self._active_request_id: str | None = None

    def discover(self) -> dict[str, Any]:
        if platform.system() != "Darwin":
            raise RunningApplicationDiagnosticError("unsupported_platform")
        now = time.monotonic()
        diagnostic_id = secrets.token_hex(16)
        request_id = "running-app-diagnostic:" + diagnostic_id
        with self._lock:
            if self._active:
                raise RunningApplicationDiagnosticError("diagnostic_busy", retry_after=2)
            elapsed = now - self._last_started_at
            if self._last_started_at and elapsed < self.COOLDOWN_SECONDS:
                raise RunningApplicationDiagnosticError("diagnostic_rate_limited", retry_after=max(1, int(self.COOLDOWN_SECONDS - elapsed + 0.999)))
            self._active = True
            self._last_started_at = now
            self._active_request_id = request_id
        token = ProcessManager.set_request_id(request_id)
        try:
            try:
                raw = self._observer.discover_running_applications(timeout_seconds=self.TIMEOUT_SECONDS)
            except Exception as exc:
                message = str(exc).lower()
                if "timed out" in message or "timeout" in message:
                    code = "diagnostic_timeout"
                elif "cancel" in message:
                    code = "diagnostic_cancelled"
                else:
                    code = "observer_unavailable_or_invalid"
                raise RunningApplicationDiagnosticError(code) from None
            return self._build_response(diagnostic_id, raw)
        finally:
            ProcessManager.reset_request_id(token)
            with self._lock:
                self._active = False
                self._active_request_id = None

    def cancel_active(self) -> bool:
        """Best-effort cancellation of the helper owned by the active diagnostic."""
        with self._lock:
            request_id = self._active_request_id
        if request_id is None:
            return False
        return self._process_manager.cancel(request_id) > 0

    @classmethod
    def _build_response(cls, diagnostic_id: str, raw: Any) -> dict[str, Any]:
        if (
            not isinstance(raw, dict)
            or set(raw) != {"schema_version", "status", "observed_at", "applications", "truncation_reasons"}
            or type(raw.get("schema_version")) is not int or raw["schema_version"] != 2
            or not isinstance(raw.get("status"), str)
            or raw["status"] not in {"complete", "truncated"}
            or not isinstance(raw.get("truncation_reasons"), list)
            or len(raw["truncation_reasons"]) > 6
            or any(not isinstance(reason, str) or reason not in {"time_budget_exhausted", "application_limit_reached", "window_limit_reached", "application_identity_unavailable", "accessibility_windows_unavailable", "response_size_limit"} for reason in raw["truncation_reasons"])
            or len(set(raw["truncation_reasons"])) != len(raw["truncation_reasons"])
            or (raw["status"] == "complete" and raw["truncation_reasons"])
            or (raw["status"] == "truncated" and not raw["truncation_reasons"])
            or not isinstance(raw.get("observed_at"), str) or len(raw["observed_at"]) > 64
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in raw["observed_at"])
            or not isinstance(raw.get("applications"), list) or len(raw["applications"]) > 100
        ):
            raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")
        try:
            observed_at = datetime.fromisoformat(raw["observed_at"].replace("Z", "+00:00"))
        except ValueError:
            raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid") from None
        if observed_at.tzinfo is None:
            raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")

        applications: list[dict[str, Any]] = []
        total_windows = 0
        for item in raw["applications"]:
            if (
                not isinstance(item, dict)
                or set(item) != {"application_id", "name", "windows", "accessibility_status"}
                or item.get("accessibility_status") not in {
                    "available", "no_windows", "hidden", "windows_unavailable", "identity_unavailable"
                }
                or (
                    item.get("accessibility_status") != "identity_unavailable"
                    and (not isinstance(item.get("application_id"), str) or not item["application_id"])
                )
                or (
                    item.get("application_id") is not None
                    and (
                        not isinstance(item["application_id"], str)
                        or not item["application_id"] or len(item["application_id"]) > 256
                        or "/" in item["application_id"] or "\\" in item["application_id"]
                        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in item["application_id"])
                    )
                )
                or not isinstance(item.get("name"), str) or not item["name"] or len(item["name"]) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in item.get("name", ""))
                or not isinstance(item.get("windows"), list)
                or (item.get("accessibility_status") != "available" and bool(item.get("windows")))
            ):
                raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")
            bundle_id, name = item["application_id"], item["name"]
            if (
                any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in name)
                or (
                    bundle_id is not None
                    and (
                        "/" in bundle_id or "\\" in bundle_id
                        or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in bundle_id)
                    )
                )
            ):
                raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")
            total_windows += len(item["windows"])
            titles = item["windows"]
            if total_windows > 100 or any(
                not isinstance(title, str) or not title or len(title) > 256
                or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in title)
                for title in titles
            ):
                raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")
            applications.append({
                "bundle_id": bundle_id,
                "name": name,
                "window_titles": list(titles),
                "accessibility_status": item["accessibility_status"],
            })

        payload: dict[str, Any] = {
            "schema_version": "myagent.running-application-diagnostic.v2",
            "diagnostic_id": diagnostic_id,
            "observed_at": observed_at.isoformat(),
            "status": raw["status"],
            "truncation_reasons": list(raw["truncation_reasons"]),
            "applications": applications,
            "counts": {"applications": len(applications), "window_titles": total_windows},
        }
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        if len(canonical) > cls.MAX_RESPONSE_BYTES:
            raise RunningApplicationDiagnosticError("observer_unavailable_or_invalid")
        payload["diagnostic_digest"] = {"algorithm": "sha256", "value": hashlib.sha256(canonical).hexdigest()}
        return payload
