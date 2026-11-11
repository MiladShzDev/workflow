from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from agent.computer_use.macos_adapter import MacOSComputerAdapter
from agent.computer_use.models import ComputerUseAction
from agent.computer_use.operation_terminal_verification import (
    OperationStateVerificationRequest,
)
from agent.computer_use.outcome_verification import ActionOutcomeVerificationRequest


class _ProcessManager:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def run(self, executable, arguments, cwd, timeout):
        self.calls.append((executable, list(arguments), timeout))
        if not self.outcomes:
            raise AssertionError("unexpected extra process invocation")
        return self.outcomes.pop(0)


def _result(*, stdout="", success=True, cancelled=False, timed_out=False):
    return SimpleNamespace(
        stdout=stdout,
        stderr="ambiguous process" if not success else "",
        message="helper failed",
        success=success,
        cancelled=cancelled,
        timed_out=timed_out,
    )


def _operation_request(conditions=("application_running", "application_focused")):
    return OperationStateVerificationRequest(
        operation_id="a" * 32,
        operation_digest="b" * 64,
        request_id="request-2",
        conversation_id="conversation-2",
        operation_envelope={"scope": {"application_targets": ["Calculator"]}},
        success_conditions=conditions,
    )


def _action_request(action="focus_application", postcondition="application_focused"):
    return ActionOutcomeVerificationRequest(
        request_id="request-2",
        execution_id="c" * 32,
        action=action,
        target_kind="application",
        target_id="Calculator",
        postcondition_id=postcondition,
        dispatched_at=datetime.now(timezone.utc).isoformat(),
        parameters_sha256="d" * 64,
    )


class MacOSApplicationProcessBindingTests(unittest.TestCase):
    def test_focus_dispatch_requires_one_process_and_keeps_pid_stable(self):
        manager = _ProcessManager([
            _result(stdout="412\n"),
            _result(stdout="412|true\n"),
        ])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION,
                {"application": "Calculator"},
                30,
            )

        self.assertTrue(result.success)
        self.assertEqual(len(manager.calls), 2)
        dispatch_script = manager.calls[0][1][1]
        self.assertIn("every application process whose name is", dispatch_script)
        self.assertIn("(count of matchingProcesses) is not 1", dispatch_script)
        self.assertLess(
            dispatch_script.index("(count of matchingProcesses) is not 1"),
            dispatch_script.index("set frontmost of targetProcess to true"),
        )
        self.assertIn("unix id of targetProcess", dispatch_script)
        verification_script = manager.calls[1][1][1]
        self.assertIn("if targetPid is not 412", verification_script)

    def test_focus_dispatch_rejects_ambiguous_process_before_frontmost_mutation(self):
        manager = _ProcessManager([_result(success=False)])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION,
                {"application": "Calculator"},
                30,
            )

        self.assertFalse(result.success)
        self.assertEqual(len(manager.calls), 1)
        script = manager.calls[0][1][1]
        self.assertLess(
            script.index("(count of matchingProcesses) is not 1"),
            script.index("set frontmost of targetProcess to true"),
        )

    def test_action_verifier_fails_closed_for_ambiguous_process(self):
        manager = _ProcessManager([_result(success=False)])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter.capability_registry,
            "capture_evidence",
            wraps=adapter.capability_registry.capture_evidence,
        ) as capture:
            attestation = adapter.verify(_action_request())

        self.assertIsNone(attestation)
        capture.assert_not_called()
        self.assertEqual(len(manager.calls), 1)
        self.assertIn(
            "(count of matchingProcesses) is not 1",
            manager.calls[0][1][1],
        )

    def test_action_verifier_does_not_capture_evidence_on_timeout_or_cancellation(self):
        for outcome in (_result(timed_out=True), _result(cancelled=True)):
            with self.subTest(outcome=outcome):
                manager = _ProcessManager([outcome])
                adapter = MacOSComputerAdapter(process_manager=manager)
                with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
                    adapter.capability_registry,
                    "capture_evidence",
                    wraps=adapter.capability_registry.capture_evidence,
                ) as capture:
                    attestation = adapter.verify(_action_request())
                self.assertIsNone(attestation)
                capture.assert_not_called()

    def test_focus_postcondition_rejects_pid_change_after_dispatch(self):
        manager = _ProcessManager([
            _result(stdout="412\n"),
            _result(stdout="413|true\n"),
        ])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.FOCUS_APPLICATION,
                {"application": "Calculator"},
                30,
            )

        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "unknown")
        self.assertEqual(len(manager.calls), 2)

    def test_terminal_verification_rejects_process_change_between_conditions(self):
        manager = _ProcessManager([
            _result(stdout="412|true\n"),
            _result(stdout="413|true\n"),
        ])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"), patch.object(
            adapter.capability_registry,
            "capture_evidence",
            wraps=adapter.capability_registry.capture_evidence,
        ) as capture:
            attestation = adapter.verify_operation_state(_operation_request())

        self.assertIsNone(attestation)
        capture.assert_not_called()
        self.assertEqual(len(manager.calls), 2)
        self.assertTrue(all(
            "(count of matchingProcesses) is not 1" in call[1][1]
            for call in manager.calls
        ))

    def test_terminal_verification_rejects_malformed_or_ambiguous_result(self):
        for outcome in (_result(success=False), _result(stdout="not-a-pid|true\n")):
            with self.subTest(outcome=outcome):
                manager = _ProcessManager([outcome])
                adapter = MacOSComputerAdapter(process_manager=manager)
                with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
                    attestation = adapter.verify_operation_state(_operation_request(
                        conditions=("application_running",)
                    ))
                self.assertIsNone(attestation)
                self.assertEqual(len(manager.calls), 1)

    def test_legacy_close_verification_still_requires_zero_matching_processes(self):
        manager = _ProcessManager([
            _result(stdout=""),
            _result(stdout="0\n"),
        ])
        adapter = MacOSComputerAdapter(process_manager=manager)

        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.CLOSE_APPLICATION,
                {"application": "Calculator"},
                30,
            )

        self.assertTrue(result.success)
        verification_script = manager.calls[1][1][1]
        self.assertIn("return (count of matchingProcesses) as text", verification_script)

        still_running = _ProcessManager([
            _result(stdout=""),
            _result(stdout="1\n"),
        ])
        adapter = MacOSComputerAdapter(process_manager=still_running)
        with patch("agent.computer_use.macos_adapter.platform.system", return_value="Darwin"):
            result = adapter.execute(
                ComputerUseAction.CLOSE_APPLICATION,
                {"application": "Calculator"},
                30,
            )
        self.assertFalse(result.success)
        self.assertEqual(result.data["verification"]["status"], "mismatch")


if __name__ == "__main__":
    unittest.main()
