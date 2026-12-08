import hashlib
import json
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from agent.computer_use.running_application_diagnostic_service import (
    RunningApplicationDiagnosticError,
    RunningApplicationDiagnosticService,
)
from agent.process_manager import ProcessManager
from api import computer_use_diagnostics as diagnostic_api
from api import local_client_auth


class _FakeObserver:
    def __init__(self, result=None, error=None):
        self.result = result or {"schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [], "observed_at": "2026-11-10T10:00:00Z", "applications": [{"application_id": "com.apple.TextEdit", "name": "TextEdit", "windows": ["Notes"], "accessibility_status": "available"}]}
        self.error = error
        self.calls = []
    def discover_running_applications(self, *, timeout_seconds):
        self.calls.append((timeout_seconds, ProcessManager.current_request_id()))
        if self.error:
            raise self.error
        return self.result


class RunningApplicationDiagnosticServiceTests(unittest.TestCase):
    def setUp(self):
        self.process_manager = ProcessManager()
        self.observer = _FakeObserver()
        self.service = RunningApplicationDiagnosticService(self.process_manager, self.observer)

    def test_fixed_timeout_request_identity_bounded_text_and_digest(self):
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            result = self.service.discover()
        self.assertEqual(self.observer.calls[0][0], 10)
        self.assertTrue(self.observer.calls[0][1].startswith("running-app-diagnostic:"))
        self.assertEqual(result["applications"][0]["bundle_id"], "com.apple.TextEdit")
        self.assertEqual(result["applications"][0]["accessibility_status"], "available")
        self.assertEqual(result["counts"], {"applications": 1, "background_applications": 0, "helper_processes": 0, "window_titles": 1})
        self.assertEqual(result["truncation_reasons"], [])
        self.assertNotIn("process_id", json.dumps(result))
        canonical = json.dumps({k: v for k, v in result.items() if k != "diagnostic_digest"}, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(result["diagnostic_digest"]["value"], hashlib.sha256(canonical).hexdigest())
        self.assertIsNone(ProcessManager.current_request_id())

    def test_truncation_reasons_are_exposed_and_digest_bound(self):
        self.observer.result = {
            "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "truncated",
            "observed_at": "2026-11-10T10:00:00Z", "applications": [],
            "truncation_reasons": ["accessibility_windows_unavailable", "time_budget_exhausted"],
        }
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            result = self.service.discover()
        self.assertEqual(result["truncation_reasons"], [
            "accessibility_windows_unavailable", "time_budget_exhausted"
        ])
        canonical = json.dumps(
            {k: v for k, v in result.items() if k != "diagnostic_digest"},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(result["diagnostic_digest"]["value"], hashlib.sha256(canonical).hexdigest())

    def test_per_application_accessibility_statuses_are_returned_and_digest_bound(self):
        self.observer.result = {
            "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "truncated",
            "observed_at": "2026-11-10T10:00:00Z",
            "applications": [
                {"application_id": "com.example.Blocked", "name": "Blocked App", "windows": [], "accessibility_status": "windows_unavailable"},
                {"application_id": None, "name": "Unidentified App", "windows": [], "accessibility_status": "identity_unavailable"},
                {"application_id": "com.example.Hidden", "name": "Hidden App", "windows": [], "accessibility_status": "hidden"},
                {"application_id": "com.example.NoWindows", "name": "No Windows", "windows": [], "accessibility_status": "no_windows"},
            ],
            "truncation_reasons": ["accessibility_windows_unavailable", "application_identity_unavailable"],
        }
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            result = self.service.discover()
        self.assertEqual(
            [app["accessibility_status"] for app in result["applications"]],
            ["windows_unavailable", "identity_unavailable", "hidden", "no_windows"],
        )
        self.assertIsNone(result["applications"][1]["bundle_id"])
        canonical = json.dumps(
            {k: v for k, v in result.items() if k != "diagnostic_digest"},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        self.assertEqual(result["diagnostic_digest"]["value"], hashlib.sha256(canonical).hexdigest())

    def test_process_categories_are_separate_and_do_not_affect_application_counts(self):
        self.observer.result = {
            "schema_version": 3, "status": "complete", "observed_at": "2026-11-10T10:00:00Z",
            "applications": [{"application_id": "com.example.Editor", "name": "Editor", "windows": ["Draft"], "accessibility_status": "available"}],
            "background_applications": [{"application_id": "com.example.Menu", "name": "Menu Agent"}],
            "helper_processes": [{"application_id": "com.apple.WebKit.GPU", "name": "X-VPN Graphics and Media"}],
            "truncation_reasons": [],
        }
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            result = self.service.discover()
        self.assertEqual(result["counts"], {"applications": 1, "background_applications": 1, "helper_processes": 1, "window_titles": 1})
        self.assertEqual(result["helper_processes"][0]["bundle_id"], "com.apple.WebKit.GPU")
        self.assertEqual(result["status"], "complete")

    def test_invalid_per_application_status_fails_closed(self):
        self.observer.result = {
            "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete",
            "observed_at": "2026-11-10T10:00:00Z",
            "applications": [{
                "application_id": "com.example.App", "name": "App", "windows": [],
                "accessibility_status": "unknown",
            }],
            "truncation_reasons": [],
        }
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "observer_unavailable_or_invalid")

    def test_truncated_result_without_reason_fails_closed(self):
        self.observer.result = {
            "schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "truncated",
            "observed_at": "2026-11-10T10:00:00Z", "applications": [],
            "truncation_reasons": [],
        }
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "observer_unavailable_or_invalid")

    def test_non_macos_fails_before_observer_invocation(self):
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Linux"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "unsupported_platform")
        self.assertEqual(self.observer.calls, [])

    def test_invalid_helper_shape_fails_closed(self):
        self.observer.result = {"schema_version":   3,
                "background_applications": [], "helper_processes": [], "status": "complete", "truncation_reasons": [], "observed_at": "2026-11-10T10:00:00Z", "applications": [{"application_id": "x", "name": "X", "windows": ["ok", 3], "accessibility_status": "available"}]}
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "observer_unavailable_or_invalid")

    def test_helper_error_does_not_disclose_raw_output(self):
        self.observer.error = RuntimeError("private window title SECRET")
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "observer_unavailable_or_invalid")
        self.assertNotIn("SECRET", str(raised.exception))

    def test_timeout_maps_to_stable_error_code(self):
        self.observer.error = RuntimeError("Accessibility discovery timed out")
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "diagnostic_timeout")

    def test_cancel_active_targets_only_the_generated_diagnostic_request(self):
        import threading

        started = threading.Event()
        cancelled = threading.Event()
        captured = {}

        class CancellingProcessManager:
            def cancel(self, request_id):
                captured["request_id"] = request_id
                cancelled.set()
                return 1

        class BlockingObserver:
            def discover_running_applications(self, *, timeout_seconds):
                captured["context_id"] = ProcessManager.current_request_id()
                started.set()
                cancelled.wait(timeout=2)
                raise RuntimeError("macOS Accessibility discovery was cancelled")

        service = RunningApplicationDiagnosticService(
            CancellingProcessManager(), BlockingObserver()
        )
        result = {}

        def run():
            try:
                service.discover()
            except RunningApplicationDiagnosticError as exc:
                result["code"] = exc.code

        with patch(
            "agent.computer_use.running_application_diagnostic_service.platform.system",
            return_value="Darwin",
        ):
            worker = threading.Thread(target=run)
            worker.start()
            self.assertTrue(started.wait(timeout=2))
            self.assertTrue(service.cancel_active())
            worker.join(timeout=2)

        self.assertFalse(worker.is_alive())
        self.assertEqual(result["code"], "diagnostic_cancelled")
        self.assertEqual(captured["request_id"], captured["context_id"])
        self.assertTrue(captured["request_id"].startswith("running-app-diagnostic:"))

    def test_cooldown_rejects_immediate_repeat(self):
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            self.service.discover()
            with self.assertRaises(RunningApplicationDiagnosticError) as raised:
                self.service.discover()
        self.assertEqual(raised.exception.code, "diagnostic_rate_limited")
        self.assertEqual(len(self.observer.calls), 1)


class RunningApplicationDiagnosticApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(diagnostic_api.router)
        self.token = "a" * 64
        self.auth_patch = patch.object(local_client_auth, "_LOCAL_CLIENT_TOKEN", self.token)
        self.auth_patch.start()
        self.addCleanup(self.auth_patch.stop)
        self.client = TestClient(self.app, headers={"Authorization": "Bearer " + self.token})
        self.unauthenticated = TestClient(self.app)
        self.observer = _FakeObserver()
        self.service = RunningApplicationDiagnosticService(ProcessManager(), self.observer)
        self.service_patch = patch.object(diagnostic_api, "diagnostic_service", self.service)
        self.service_patch.start()
        self.addCleanup(self.service_patch.stop)

    def test_installed_application_refresh_is_authenticated_and_scheduled(self):
        with patch.object(
            diagnostic_api,
            "_refresh_installed_application_catalog",
            new_callable=AsyncMock,
        ):
            response = self.client.post(
                "/api/v1/computer-use/diagnostics/installed-applications/refresh",
                content=b"{}",
            )
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.json(), {"success": True, "status": "scheduled"})

    def test_installed_application_refresh_rejects_nonempty_body(self):
        response = self.client.post(
            "/api/v1/computer-use/diagnostics/installed-applications/refresh",
            content=b'{"path":"/Applications"}',
        )
        self.assertEqual(response.status_code, 422)

    def test_authenticated_request_returns_no_store_diagnostic(self):
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            response = self.client.post("/api/v1/computer-use/diagnostics/running-applications", content=b"{}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertTrue(response.json()["success"])

    def test_route_rejects_missing_bearer(self):
        response = self.unauthenticated.post("/api/v1/computer-use/diagnostics/running-applications")
        self.assertEqual(response.status_code, 401)

    def test_route_rejects_target_timeout_pid_and_helper_parameters(self):
        for body in ({"application_id": "com.apple.TextEdit"}, {"timeout_seconds": 1}, {"pid": 10}, {"helper_path": "/tmp/helper"}):
            response = self.client.post("/api/v1/computer-use/diagnostics/running-applications", json=body)
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.observer.calls, [])

    def test_route_accepts_no_body_and_rejects_nonempty_body(self):
        with patch("agent.computer_use.running_application_diagnostic_service.platform.system", return_value="Darwin"):
            response = self.client.post("/api/v1/computer-use/diagnostics/running-applications")
        self.assertEqual(response.status_code, 200)
        invalid = self.client.post("/api/v1/computer-use/diagnostics/running-applications", content=b"null")
        self.assertEqual(invalid.status_code, 422)
