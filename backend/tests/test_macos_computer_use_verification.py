import unittest
from unittest.mock import Mock, patch

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry
from agent.computer_use.models import ComputerUseAction
from agent.process_manager import ProcessManager, ProcessResult


class MacOSPostActionVerificationTests(unittest.TestCase):
    def _manager(self, *results):
        manager = Mock()
        manager.run.side_effect = list(results)
        return manager

    def _ok(self, stdout=""):
        return ProcessResult(True, "Process completed successfully", stdout, "", 0)

    def test_launch_is_reported_verified_only_when_application_is_running(self):
        manager = self._manager(self._ok(), self._ok("412|true\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "verified")
        self.assertEqual(result.data["verification"]["property"], "running")
        self.assertEqual(manager.run.call_count, 2)

    def test_focus_requires_frontmost_state_confirmation(self):
        manager = self._manager(self._ok("412\n"), self._ok("412|false\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "mismatch")
        self.assertEqual(result.data["verification"]["property"], "frontmost")

    def test_close_requires_application_to_be_absent(self):
        manager = self._manager(self._ok(), self._ok("0\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.CLOSE_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "verified")
        self.assertEqual(result.data["verification"]["property"], "closed")

    def test_verification_failure_is_not_reported_as_success(self):
        manager = self._manager(self._ok(), ProcessResult(
            False, "permission denied", "", "permission denied", 1
        ))
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.LAUNCH_APPLICATION, {"application": "Calculator"}, 5
            )

        self.assertFalse(result.success)
        self.assertIn("could not establish", result.message)

    def test_pointer_action_reports_helper_completion_not_visual_verification(self):
        manager = self._manager(self._ok("4321\n"))
        adapter = MacOSComputerAdapter(process_manager=manager)
        parameters = {
            "x": 10,
            "y": 20,
            "target_application": "TextEdit",
            "observation_ref": "o" * 43,
            "application_id": "com.apple.TextEdit",
            "window_id": "Document",
            "element_id": "button-1",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
        }

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.ProcessManager.current_request_id",
            return_value="request-1",
        ), patch.object(adapter, "revalidate_observation_target", return_value=True):
            result = adapter.execute(ComputerUseAction.CLICK, parameters, 5)

        self.assertTrue(result.success)
        self.assertEqual(result.data["verification"]["status"], "helper_completed")
        self.assertIn("not asserted", result.data["verification"]["claim"])
        self.assertEqual(result.data["verification"]["target_application"], "TextEdit")
        self.assertEqual(result.data["verification"]["target_pid"], 4321)

    def test_cancel_reports_only_confirmed_managed_termination(self):
        manager = Mock()
        manager.cancel.return_value = 1
        adapter = MacOSComputerAdapter(process_manager=manager)

        self.assertTrue(adapter.cancel("request-1"))
        manager.cancel.assert_called_once_with("request-1")

        manager.cancel.return_value = 0
        self.assertFalse(adapter.cancel("request-2"))


    def test_action_executor_carries_exact_request_id_into_managed_os_process(self):
        import sys
        import threading
        import time
        from pathlib import Path
        from types import SimpleNamespace

        from agent.actions.computer_use import ComputerUseActionExecutor
        from agent.computer_use.models import ComputerUseResult
        from agent.process_manager import ProcessManager

        manager = ProcessManager(max_concurrent=1)
        started = threading.Event()
        results = []

        class Engine:
            def execute(self, _request):
                started.set()
                managed = manager.run(
                    sys.executable, ["-c", "import time; time.sleep(30)"],
                    Path.cwd(), 30
                )
                return ComputerUseResult(
                    managed.success, managed.message, {}, cancelled=managed.cancelled
                )

        executor = ComputerUseActionExecutor(Engine())
        request = SimpleNamespace(
            request_id="computer-use-cancel-test",
            parameters={
                "action": "click",
                "parameters": {"x": 1, "y": 1, "target_application": "TextEdit"},
                "timeout_seconds": 30,
            },
        )
        worker = threading.Thread(target=lambda: results.append(executor.execute(request)))
        worker.start()
        self.assertTrue(started.wait(timeout=2))

        deadline = time.monotonic() + 3
        while manager.active_count() == 0 and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(manager.active_count(), 1)
        self.assertEqual(manager.cancel("computer-use-cancel-test"), 1)
        worker.join(timeout=3)

        self.assertFalse(worker.is_alive())
        self.assertEqual(len(results), 1)
        self.assertFalse(results[0].success)
        manager.shutdown if hasattr(manager, "shutdown") else None


class MacOSApplicationStateVerifierTests(unittest.TestCase):
    def test_type_text_verifier_reads_exact_fresh_ax_value_and_stores_hash_only_evidence(self):
        import hashlib
        import json
        from datetime import datetime, timezone
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest, ActionOutcomeVerificationService,
            ActionOutcomeVerificationStatus, semantic_target_verification_id,
        )
        registry = ObservationSnapshotRegistry(token_factory=lambda: "o" * 43)
        observation_ref = registry.register(
            request_id="request-1",
            observation={
                "schema_version": 1, "status": "complete",
                "application_id": "com.example.editor", "window_id": "Document",
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "process_id": 4321, "process_instance_id": "4321:1793872800000",
                "elements": [{
                    "element_id": "notes-field", "ax_identifier": "notes-field",
                    "identity_stable": True, "role": "AXTextField", "label": "Notes",
                    "value": "before", "enabled": True, "focused": True, "editable": True,
                    "bounds": None,
                }],
            },
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        locator = {
            "observation_ref": observation_ref, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "notes-field", "process_id": 4321,
            "process_instance_id": "4321:1793872800000", "role": "AXTextField",
            "label": "Notes", "ax_identifier": "notes-field",
        }
        expected = "approved text"
        encoded = expected.encode("utf-8")
        request = ActionOutcomeVerificationRequest(
            request_id="request-1", execution_id="action-1", action="type_text",
            target_kind="semantic_element", target_id=semantic_target_verification_id(locator),
            postcondition_id="target_contains_approved_text",
            dispatched_at="2026-11-07T10:00:00+00:00", parameters_sha256="a" * 64,
            target_locator=locator, expected_value_sha256=hashlib.sha256(encoded).hexdigest(),
            expected_value_byte_length=len(encoded),
        )
        observed = {
            "status": "complete", "application_id": locator["application_id"],
            "window_id": locator["window_id"], "process_id": locator["process_id"],
            "process_instance_id": locator["process_instance_id"],
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "elements": [{
                "element_id": "notes-field", "ax_identifier": "notes-field",
                "identity_stable": True, "role": "AXTextField", "label": "Notes",
                "value": expected, "editable": True, "focused": True,
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
        ) as readback:
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.VERIFIED)
        readback.assert_called_once_with(
            application_id=locator["application_id"], window_id=locator["window_id"], timeout_seconds=15
        )
        evidence = adapter.capability_registry.read_evidence(
            request_id="request-1", content_ref=result.attestation.evidence_ref
        )
        self.assertTrue(json.loads(evidence)["matched"])
        self.assertNotIn(expected.encode("utf-8"), evidence)

    def test_type_text_verifier_does_not_claim_success_when_value_preexisted(self):
        import hashlib
        from datetime import datetime, timezone
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest, ActionOutcomeVerificationService,
            ActionOutcomeVerificationStatus, semantic_target_verification_id,
        )
        registry = ObservationSnapshotRegistry(token_factory=lambda: "o" * 43)
        observation_ref = registry.register(
            request_id="request-1",
            observation={
                "schema_version": 1, "status": "complete",
                "application_id": "com.example.editor", "window_id": "Document",
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "process_id": 4321, "process_instance_id": "4321:1793872800000",
                "elements": [{
                    "element_id": "notes-field", "ax_identifier": "notes-field",
                    "identity_stable": True, "role": "AXTextField", "label": "Notes",
                    "value": "already there", "enabled": True, "focused": True,
                    "editable": True, "bounds": None,
                }],
            },
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        locator = {
            "observation_ref": observation_ref, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "notes-field", "process_id": 4321,
            "process_instance_id": "4321:1793872800000", "role": "AXTextField",
            "label": "Notes", "ax_identifier": "notes-field",
        }
        expected = "already there"
        encoded = expected.encode("utf-8")
        request = ActionOutcomeVerificationRequest(
            request_id="request-1", execution_id="action-1", action="type_text",
            target_kind="semantic_element", target_id=semantic_target_verification_id(locator),
            postcondition_id="target_contains_approved_text",
            dispatched_at="2026-11-07T10:00:00+00:00", parameters_sha256="c" * 64,
            target_locator=locator, expected_value_sha256=hashlib.sha256(encoded).hexdigest(),
            expected_value_byte_length=len(encoded),
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe"
        ) as readback:
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.UNVERIFIED)
        readback.assert_not_called()

    def test_type_text_verifier_fails_closed_for_changed_process_or_truncated_observation(self):
        import hashlib
        from datetime import datetime, timezone
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest, ActionOutcomeVerificationService,
            ActionOutcomeVerificationStatus, semantic_target_verification_id,
        )
        registry = ObservationSnapshotRegistry(token_factory=lambda: "o" * 43)
        observation_ref = registry.register(
            request_id="request-1",
            observation={
                "schema_version": 1, "status": "complete",
                "application_id": "com.example.editor", "window_id": "Document",
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "process_id": 4321, "process_instance_id": "4321:1793872800000",
                "elements": [{
                    "element_id": "notes-field", "ax_identifier": "notes-field",
                    "identity_stable": True, "role": "AXTextField", "label": "Notes",
                    "value": "before", "enabled": True, "focused": True, "editable": True,
                    "bounds": None,
                }],
            },
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        locator = {
            "observation_ref": observation_ref, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "notes-field", "process_id": 4321,
            "process_instance_id": "4321:1793872800000", "role": "AXTextField",
            "label": "Notes", "ax_identifier": "notes-field",
        }
        expected = "approved"
        encoded = expected.encode("utf-8")
        request = ActionOutcomeVerificationRequest(
            request_id="request-1", execution_id="action-1", action="type_text",
            target_kind="semantic_element", target_id=semantic_target_verification_id(locator),
            postcondition_id="target_contains_approved_text",
            dispatched_at="2026-11-07T10:00:00+00:00", parameters_sha256="b" * 64,
            target_locator=locator, expected_value_sha256=hashlib.sha256(encoded).hexdigest(),
            expected_value_byte_length=len(encoded),
        )
        for observed in (
            {"status": "complete", "application_id": locator["application_id"],
             "window_id": locator["window_id"], "process_id": 9999,
             "process_instance_id": locator["process_instance_id"], "elements": []},
            {"status": "truncated", "application_id": locator["application_id"],
             "window_id": locator["window_id"], "process_id": locator["process_id"],
             "process_instance_id": locator["process_instance_id"], "elements": []},
        ):
            with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
                "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
            ):
                result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
            self.assertEqual(result.status, ActionOutcomeVerificationStatus.UNVERIFIED)

    def test_operation_action_verifier_captures_registered_fresh_evidence(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch
        from types import SimpleNamespace
        from agent.computer_use.macos_adapter import MacOSComputerAdapter
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest,
            ActionOutcomeVerificationService,
            ActionOutcomeVerificationStatus,
        )

        class ProcessManager:
            def run(self, executable, arguments, cwd, timeout):
                return SimpleNamespace(
                    cancelled=False, timed_out=False, success=True, stdout="412|true\n"
                )

        adapter = MacOSComputerAdapter(process_manager=ProcessManager())
        dispatched_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        request = ActionOutcomeVerificationRequest(
            request_id="request-1",
            execution_id="a" * 32,
            action="launch_application",
            target_kind="application",
            target_id="Visual Studio Code",
            postcondition_id="application_running",
            dispatched_at=dispatched_at,
            parameters_sha256="b" * 64,
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            service = ActionOutcomeVerificationService(
                adapter,
                adapter.capability_registry,
                clock=lambda: datetime.now(timezone.utc),
            )
            result = service.verify(request)

        self.assertEqual(result.status, ActionOutcomeVerificationStatus.VERIFIED)
        self.assertEqual(result.result_code, "action_outcome_verified")
        self.assertEqual(
            adapter.capability_registry.resolve(
                "ui.accessibility",
                operation="verify_application_state",
                target_kind="application",
                read_only=True,
            ).adapter,
            adapter,
        )

    def test_operation_action_verifier_returns_failed_for_confirmed_postcondition_miss(self):
        from datetime import datetime, timedelta, timezone
        from unittest.mock import patch
        from types import SimpleNamespace
        from agent.computer_use.macos_adapter import MacOSComputerAdapter
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest,
            ActionOutcomeVerificationService,
            ActionOutcomeVerificationStatus,
        )

        class ProcessManager:
            def run(self, executable, arguments, cwd, timeout):
                return SimpleNamespace(
                    cancelled=False, timed_out=False, success=True, stdout="412|false\n"
                )

        adapter = MacOSComputerAdapter(process_manager=ProcessManager())
        request = ActionOutcomeVerificationRequest(
            request_id="request-1",
            execution_id="c" * 32,
            action="focus_application",
            target_kind="application",
            target_id="Visual Studio Code",
            postcondition_id="application_focused",
            dispatched_at=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
            parameters_sha256="d" * 64,
        )
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = ActionOutcomeVerificationService(
                adapter,
                adapter.capability_registry,
                clock=lambda: datetime.now(timezone.utc),
            ).verify(request)

        self.assertEqual(result.status, ActionOutcomeVerificationStatus.FAILED)
        self.assertEqual(result.result_code, "action_postcondition_not_met")



    def _semantic_action_fixture(self, *, action, postcondition, role, value, focused):
        from datetime import datetime, timedelta, timezone
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationRequest, semantic_target_verification_id,
        )
        registry = ObservationSnapshotRegistry(token_factory=lambda: "o" * 43)
        now = datetime.now(timezone.utc)
        observation_ref = registry.register(
            request_id="request-1",
            observation={
                "schema_version": 1, "status": "complete",
                "application_id": "com.example.editor", "window_id": "Document",
                "observed_at": (now - timedelta(seconds=2)).isoformat(),
                "process_id": 4321, "process_instance_id": "4321:1793872800000",
                "elements": [{
                    "element_id": "target-control", "ax_identifier": "target-control",
                    "identity_stable": True, "role": role, "label": "Target control",
                    "value": value, "enabled": True, "focused": focused,
                    "editable": False, "bounds": None,
                }],
            },
        )
        locator = {
            "observation_ref": observation_ref, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "target-control", "process_id": 4321,
            "process_instance_id": "4321:1793872800000", "role": role,
            "label": "Target control", "ax_identifier": "target-control",
        }
        request = ActionOutcomeVerificationRequest(
            request_id="request-1", execution_id="action-1", action=action,
            target_kind="semantic_element",
            target_id=semantic_target_verification_id(locator),
            postcondition_id=postcondition,
            dispatched_at=(now - timedelta(seconds=1)).isoformat(),
            parameters_sha256="a" * 64, target_locator=locator,
        )
        return registry, locator, request, now

    def test_click_verifier_requires_checkbox_state_to_change(self):
        import json
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationService, ActionOutcomeVerificationStatus,
        )
        registry, locator, request, now = self._semantic_action_fixture(
            action="click", postcondition="checkbox_state_toggled",
            role="AXCheckBox", value="false", focused=False,
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        observed = {
            "status": "complete", "application_id": locator["application_id"],
            "window_id": locator["window_id"], "process_id": locator["process_id"],
            "process_instance_id": locator["process_instance_id"],
            "observed_at": now.isoformat(),
            "elements": [{
                "element_id": locator["element_id"], "ax_identifier": locator["ax_identifier"],
                "identity_stable": True, "role": "AXCheckBox", "label": locator["label"],
                "value": "true", "enabled": True, "focused": False,
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
        ):
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.VERIFIED)
        evidence = adapter.capability_registry.read_evidence(
            request_id="request-1", content_ref=result.attestation.evidence_ref
        )
        payload = json.loads(evidence)
        self.assertTrue(payload["matched"])
        self.assertEqual(payload["baseline_value"], "false")
        self.assertEqual(payload["observed_value"], "true")
        self.assertNotIn(locator["label"].encode("utf-8"), evidence)

    def test_click_verifier_reports_failed_when_checkbox_state_did_not_change(self):
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationService, ActionOutcomeVerificationStatus,
        )
        registry, locator, request, now = self._semantic_action_fixture(
            action="click", postcondition="checkbox_state_toggled",
            role="AXCheckBox", value="false", focused=False,
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        observed = {
            "status": "complete", "application_id": locator["application_id"],
            "window_id": locator["window_id"], "process_id": locator["process_id"],
            "process_instance_id": locator["process_instance_id"],
            "observed_at": now.isoformat(),
            "elements": [{
                "element_id": locator["element_id"], "ax_identifier": locator["ax_identifier"],
                "identity_stable": True, "role": "AXCheckBox", "label": locator["label"],
                "value": "false", "enabled": True, "focused": False,
            }],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
        ):
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.FAILED)

    def test_tab_verifier_requires_focus_to_move_to_a_different_stable_control(self):
        import json
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationService, ActionOutcomeVerificationStatus,
        )
        registry, locator, request, now = self._semantic_action_fixture(
            action="press_key", postcondition="focus_moved_to_other_control",
            role="AXButton", value="", focused=True,
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        observed = {
            "status": "complete", "application_id": locator["application_id"],
            "window_id": locator["window_id"], "process_id": locator["process_id"],
            "process_instance_id": locator["process_instance_id"],
            "observed_at": now.isoformat(),
            "elements": [
                {
                    "element_id": locator["element_id"], "ax_identifier": locator["ax_identifier"],
                    "identity_stable": True, "role": "AXButton", "label": locator["label"],
                    "value": "", "enabled": True, "focused": False,
                },
                {
                    "element_id": "next-control", "ax_identifier": "next-control",
                    "identity_stable": True, "role": "AXTextField", "label": "Next",
                    "value": "", "enabled": True, "focused": True,
                },
            ],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
        ):
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.VERIFIED)
        evidence = adapter.capability_registry.read_evidence(
            request_id="request-1", content_ref=result.attestation.evidence_ref
        )
        payload = json.loads(evidence)
        self.assertNotEqual(
            payload["baseline_focus_target_sha256"],
            payload["observed_focus_target_sha256"],
        )

    def test_tab_verifier_is_unverified_when_focus_is_ambiguous(self):
        from agent.computer_use.outcome_verification import (
            ActionOutcomeVerificationService, ActionOutcomeVerificationStatus,
        )
        registry, locator, request, now = self._semantic_action_fixture(
            action="press_key", postcondition="focus_moved_to_other_control",
            role="AXButton", value="", focused=True,
        )
        adapter = MacOSComputerAdapter(process_manager=Mock(), observation_registry=registry)
        focused = {
            "element_id": "next-control", "ax_identifier": "next-control",
            "identity_stable": True, "role": "AXTextField", "label": "Next",
            "value": "", "enabled": True, "focused": True,
        }
        observed = {
            "status": "complete", "application_id": locator["application_id"],
            "window_id": locator["window_id"], "process_id": locator["process_id"],
            "process_instance_id": locator["process_instance_id"],
            "observed_at": now.isoformat(),
            "elements": [focused, dict(focused, element_id="other", ax_identifier="other")],
        }
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch(
            "agent.computer_use.macos_adapter.MacOSAccessibilityObserver.observe", return_value=observed
        ):
            result = ActionOutcomeVerificationService(adapter, adapter.capability_registry).verify(request)
        self.assertEqual(result.status, ActionOutcomeVerificationStatus.UNVERIFIED)


if __name__ == "__main__":
    unittest.main()
