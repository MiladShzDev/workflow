from __future__ import annotations

import json
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from agent.computer_use.macos_native_input import (
    MacOSNativeInputAdapter,
    NativeInputDispatchReceipt,
    NativeInputDispatchUnknown,
    NativeInputError,
)
from agent.computer_use.observation_snapshot_registry import (
    ObservationSnapshotRegistry,
    ObservationTargetBinding,
)
from agent.computer_use.operation_action_context import OperationActionTrustedContext
from agent.computer_use.operation_target_resolution import (
    OperationTargetResolver,
    SemanticOperationTarget,
    VisualOperationTarget,
)
from agent.computer_use.visual_evidence_store import VisualEvidenceStore
from agent.process_manager import ProcessManager, ProcessResult


def _semantic_target() -> SemanticOperationTarget:
    return SemanticOperationTarget(
        binding_ref="semantic-target:v1:" + "a" * 64,
        operation_id="o" * 32,
        operation_digest="d" * 64,
        approval_id="a" * 32,
        request_id="request-1",
        conversation_id="c" * 32,
        source_observation_ref="observation-ref",
        application_id="com.example.editor",
        window_id="Document",
        element_id="save-button",
        process_id=4321,
        process_instance_id="4321:1793872800000",
        observed_at=datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        role="AXButton",
        label="Save",
        ax_identifier="save-button",
        bounds={"x": 10.0, "y": 20.0, "width": 80.0, "height": 24.0},
    )


def _visual_target() -> VisualOperationTarget:
    return VisualOperationTarget(
        binding_ref="visual-target:v1:" + "b" * 64,
        operation_id="o" * 32,
        operation_digest="d" * 64,
        approval_id="a" * 32,
        request_id="request-1",
        conversation_id="c" * 32,
        evidence_ref="visual-ref",
        evidence_sha256="e" * 64,
        application_id="com.example.editor",
        window_id=42,
        image_width=100,
        image_height=80,
        window_frame={"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
        x_pixel=50,
        y_pixel=40,
        observed_at=datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        expires_at=datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        observation_ref="observation-ref",
        ax_window_id="Document",
        process_id=4321,
        process_instance_id="4321:1793872800000",
        ax_observed_at=datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        coordinate_space_version="macos-cg-global-top-left.v1",
        display_origin={"x": 10.0, "y": 20.0},
        backing_scale_x=0.125,
        backing_scale_y=80 / 600,
        normalized_x=0.505,
        normalized_y=40.5 / 80,
    )


def _approved_visual_selector() -> dict:
    target = _visual_target()
    return {
        "kind": "visual_point",
        "application_id": target.application_id,
        "window_id": target.window_id,
        "ax_window_id": target.ax_window_id,
        "image_width": target.image_width,
        "image_height": target.image_height,
        "window_frame": dict(target.window_frame),
        "x_pixel": target.x_pixel,
        "y_pixel": target.y_pixel,
        "role": "AXCheckBox",
        "label": "Enable feature",
        "identifier": "consent-checkbox",
    }


def _binding() -> ObservationTargetBinding:
    return ObservationTargetBinding(
        request_id="request-1",
        observation_ref="observation-ref",
        application_id="com.example.editor",
        window_id="Document",
        element_id="save-button",
        process_id=4321,
        process_instance_id="4321:1793872800000",
        observed_at=datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
        role="AXButton",
        label="Save",
        ax_identifier="save-button",
        enabled=True,
        focused=False,
        editable=False,
        bounds={"x": 10.0, "y": 20.0, "width": 80.0, "height": 24.0},
        value="false",
    )


class MacOSNativeInputAdapterTests(unittest.TestCase):
    def setUp(self):
        self.resolver = OperationTargetResolver(
            ObservationSnapshotRegistry(), VisualEvidenceStore()
        )
        self.process_manager = ProcessManager()
        self.adapter = MacOSNativeInputAdapter(
            target_resolver=self.resolver,
            process_manager=self.process_manager,
        )
        self.operation = {
            "operation_id": "o" * 32,
            "created_at": datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
            "envelope": {"scope": {"deadline_seconds": 60}},
        }
        self.request_state = {"request_id": "request-1"}
        self.conversation_id = "c" * 32
        self.success_output = json.dumps({
            "status": "dispatched_unverified",
            "code": "mouse_click_posted",
            "process_id": 4321,
            "event_count": 2,
        })

    def _operation_action_context(self, action_type, parameters):
        operation_id = "o" * 32
        action_id = "a" * 32
        locator = parameters.get("target") if isinstance(parameters, dict) else None
        if isinstance(locator, dict) and "evidence_ref" in locator:
            plan_target = {
                "kind": "visual_point",
                "application_id": locator["application_id"],
                "window_id": locator["window_id"],
                "ax_window_id": locator["ax_window_id"],
                "image_width": locator["image_width"],
                "image_height": locator["image_height"],
                "window_frame": locator["window_frame"],
                "x_pixel": locator["x_pixel"],
                "y_pixel": locator["y_pixel"],
                "role": "AXCheckBox",
                "label": "Enable feature",
                "identifier": "consent-checkbox",
            }
        else:
            plan_target = {
                "kind": "semantic_element",
                "role": "AXButton",
                "label": "Save",
                "identifier": "save-button",
            }
        operation = {
            "status": "executing",
            "operation_id": operation_id,
            "request_id": "request-1",
            "conversation_id": "c" * 32,
            "created_at": datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
            "envelope": {
                "scope": {
                    "application_targets": ["com.example.editor"],
                    "deadline_seconds": 60,
                },
                "action_plan": [{
                    "action_type": action_type,
                    "target": plan_target,
                }],
            },
            "action_ledger": [{
                "action_id": action_id, "action_type": action_type,
                "sequence": 1, "status": "admitted", "parameters": parameters,
            }],
        }
        state = {
            "request_id": "request-1",
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": operation_id,
            "computer_use_operation_action_id": action_id,
            "computer_use_execution_admitted": True,
        }
        return OperationActionTrustedContext(
            operation_id=operation_id, action_id=action_id,
            request_id="request-1", conversation_id="c" * 32,
            operation_record=operation, request_state=state,
        )

    def test_click_for_operation_resolves_exact_admitted_semantic_target(self):
        locator = {
            "observation_ref": "o" * 43, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "save-button",
        }
        context = self._operation_action_context("CLICK", {"target": locator})
        target = _semantic_target()
        receipt = NativeInputDispatchReceipt(
            "dispatched_unverified", 4321, 2,
            verification_target=self.adapter._semantic_verification_target(target),
        )
        with patch.object(self.resolver, "resolve_semantic_target", return_value=target) as resolve, \
             patch.object(self.adapter, "click_semantic", return_value=receipt) as dispatch:
            result = self.adapter.click_for_operation(locator, trusted_context=context, timeout_seconds=7)
        self.assertIs(result, receipt)
        resolve.assert_called_once_with(
            operation_record=context.operation_record,
            request_state=context.request_state,
            conversation_id=context.conversation_id,
            observation_ref=locator["observation_ref"],
            application_id=locator["application_id"],
            window_id=locator["window_id"],
            element_id=locator["element_id"],
        )
        dispatch.assert_called_once_with(
            target, operation_record=context.operation_record,
            request_state=context.request_state, conversation_id=context.conversation_id,
            timeout_seconds=7,
        )

    def test_visual_click_for_operation_requires_exact_admitted_visual_target(self):
        locator = {
            "evidence_ref": "visual-ref", "observation_ref": "observation-ref",
            "application_id": "com.example.editor", "window_id": 42,
            "ax_window_id": "Document", "image_width": 100, "image_height": 80,
            "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            "x_pixel": 50, "y_pixel": 40,
        }
        context = self._operation_action_context("CLICK", {"target": locator})
        target = _visual_target()
        receipt = NativeInputDispatchReceipt(
            "dispatched_unverified", 4321, 2,
            verification_target={
                "observation_ref": "observation-ref",
                "application_id": "com.example.editor", "window_id": "Document",
                "element_id": "consent-checkbox", "process_id": 4321,
                "process_instance_id": "4321:1793872800000", "role": "AXCheckBox",
                "label": "Enable feature", "ax_identifier": "consent-checkbox",
            },
        )
        with patch.object(self.resolver, "resolve_visual_target", return_value=target) as resolve, \
             patch.object(self.adapter, "click_visual", return_value=receipt) as dispatch:
            result = self.adapter.click_visual_for_operation(
                locator, trusted_context=context, timeout_seconds=6,
            )
        self.assertIs(result, receipt)
        resolve.assert_called_once_with(
            operation_record=context.operation_record,
            request_state=context.request_state,
            conversation_id=context.conversation_id,
            evidence_ref="visual-ref", application_id="com.example.editor",
            window_id=42, x_pixel=50, y_pixel=40,
            observation_ref="observation-ref", ax_window_id="Document",
        )
        dispatch.assert_called_once_with(
            target, operation_record=context.operation_record,
            request_state=context.request_state,
            conversation_id=context.conversation_id, timeout_seconds=6,
            expected_ax_target=_approved_visual_selector(),
        )

    def test_visual_click_for_operation_rejects_unadmitted_locator_before_resolution(self):
        locator = {
            "evidence_ref": "visual-ref", "observation_ref": "observation-ref",
            "application_id": "com.example.editor", "window_id": 42,
            "ax_window_id": "Document", "image_width": 100, "image_height": 80,
            "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            "x_pixel": 50, "y_pixel": 40,
        }
        context = self._operation_action_context("CLICK", {"target": {**locator, "x_pixel": 51}})
        with patch.object(self.resolver, "resolve_visual_target") as resolve:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "trusted_operation_action_not_admitted"):
                self.adapter.click_visual_for_operation(locator, trusted_context=context)
        resolve.assert_not_called()

    def test_press_key_for_operation_accepts_only_tab(self):
        locator = {
            "observation_ref": "o" * 43, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "save-button",
        }
        context = self._operation_action_context("PRESS_KEY", {"target": locator, "key": "tab"})
        target = _semantic_target()
        receipt = NativeInputDispatchReceipt(
            "dispatched_unverified", 4321, 2,
            verification_target=self.adapter._semantic_verification_target(target),
        )
        with patch.object(self.resolver, "resolve_semantic_target", return_value=target), \
             patch.object(self.adapter, "press_key_semantic", return_value=receipt) as dispatch:
            result = self.adapter.press_key_for_operation(
                locator, "tab", trusted_context=context, timeout_seconds=8,
            )
            with self.assertRaisesRegex(NativeInputError, "key_not_allowed"):
                self.adapter.press_key_for_operation(
                    locator, "enter", trusted_context=context, timeout_seconds=8,
                )
        self.assertIs(result, receipt)
        dispatch.assert_called_once_with(
            target, "tab", operation_record=context.operation_record,
            request_state=context.request_state, conversation_id=context.conversation_id,
            timeout_seconds=8,
        )

    def test_operation_native_input_rejects_ledger_target_mismatch_before_resolution(self):
        locator = {
            "observation_ref": "o" * 43, "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "save-button",
        }
        wrong = {**locator, "element_id": "different"}
        context = self._operation_action_context("CLICK", {"target": wrong})
        with patch.object(self.resolver, "resolve_semantic_target") as resolve:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "trusted_operation_action_not_admitted"):
                self.adapter.click_for_operation(locator, trusted_context=context)
        resolve.assert_not_called()

    def _managed_success(self, stdout: str | None = None):
        return ProcessResult(
            True, "completed", stdout if stdout is not None else self.success_output,
            "", 0,
        )

    def _allow_semantic(self, *, result: bool = True, binding=None):
        def revalidate(target, **kwargs):
            if not result:
                return False
            return kwargs["live_revalidator"](binding or replace(
                _binding(), role="AXCheckBox", label="Enable feature"
            )) is True
        return patch.object(
            self.resolver, "revalidate_semantic_target", side_effect=revalidate
        )

    def _allow_visual(self, *, result: bool = True):
        def revalidate(target, **kwargs):
            if not result:
                return False
            return kwargs["live_window_revalidator"](
                target.application_id, target.window_id
            ) is True
        return patch.object(
            self.resolver, "revalidate_visual_target", side_effect=revalidate
        )

    def test_semantic_click_dispatches_from_revalidated_ax_binding(self):
        checkbox_target = replace(_semantic_target(), role="AXCheckBox", label="Enable feature")
        checkbox_binding = replace(
            _binding(), role="AXCheckBox", label="Enable feature", value="false"
        )
        with (
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success()) as run,
            self._allow_semantic(binding=checkbox_binding),
        ):
            receipt = self.adapter.click_semantic(
                checkbox_target,
                operation_record=self.operation,
                request_state=self.request_state,
                conversation_id=self.conversation_id,
            )
        self.assertEqual(receipt.status, "dispatched_unverified")
        self.assertEqual(receipt.process_id, 4321)
        self.assertEqual(receipt.event_count, 2)
        self.assertEqual(dict(receipt.verification_target), {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "ax_identifier": "save-button",
        })
        with self.assertRaises(TypeError):
            receipt.verification_target["label"] = "Provider supplied label"
        kwargs = run.call_args.kwargs
        payload = json.loads(kwargs["input_data"])
        self.assertEqual(payload["mode"], "semantic_click")
        self.assertEqual(payload["ax_identifier"], "save-button")
        self.assertEqual(payload["expected_value"], "false")
        self.assertEqual(
            payload["operation_deadline_epoch"],
            self.adapter._operation_deadline_epoch(self.operation),
        )
        self.assertEqual(kwargs["deadline_epoch"], payload["operation_deadline_epoch"])
        self.assertNotIn("text", payload)
        self.assertEqual(run.call_args.args[:2][0], "/usr/bin/swift")

    def test_semantic_type_text_dispatches_exact_bounded_unicode_to_focused_safe_field(self):
        binding = replace(_binding(), element_id="notes-field", role="AXTextField", label="Notes",
                          ax_identifier="notes-field", focused=True, editable=True)
        self.adapter._approved_text_resolver = lambda **kwargs: "سلام 🌱"
        with (
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(
                self.success_output.replace("mouse_click_posted", "unicode_text_posted")
            )) as run,
            patch.object(self.resolver, "revalidate_semantic_target",
                         side_effect=lambda target, **kwargs: kwargs["live_revalidator"](binding)),
        ):
            receipt = self.adapter.type_text_semantic(
                _semantic_target(), "سلام 🌱", operation_record=self.operation,
                request_state=self.request_state, conversation_id=self.conversation_id,
            )
        self.assertEqual(receipt.status, "dispatched_unverified")
        payload = json.loads(run.call_args.kwargs["input_data"])
        self.assertEqual(payload["mode"], "semantic_type_text")
        self.assertEqual(payload["text"], "سلام 🌱")
        self.assertEqual(receipt.event_count, 2)

    def _trusted_type_text_context(self):
        operation = {
            "operation_id": "o" * 32,
            "approval_id": "a" * 32,
            "operation_digest": "d" * 64,
            "request_id": "request-1",
            "conversation_id": "c" * 32,
            "status": "executing",
            "created_at": datetime.now(timezone.utc).isoformat(),  # noqa: UP017 — retain Python 3.10 compatibility.
            "envelope": {"scope": {
                "application_targets": ["com.example.editor"],
                "deadline_seconds": 60,
            }},
            "action_ledger": [{
                "action_id": "x" * 32, "action_type": "TYPE_TEXT", "status": "admitted",
            }],
        }
        state = {
            "request_id": "request-1",
            "status": "awaiting_computer_use",
            "computer_use_enabled": True,
            "computer_use_operation_id": "o" * 32,
            "computer_use_operation_action_id": "x" * 32,
            "computer_use_execution_admitted": True,
        }
        return OperationActionTrustedContext(
            operation_id="o" * 32,
            action_id="x" * 32,
            request_id="request-1",
            conversation_id="c" * 32,
            operation_record=operation,
            request_state=state,
            approved_text="exact approved text",
        )

    def test_operation_type_text_resolves_ax_target_and_uses_only_trusted_context_text(self):
        context = self._trusted_type_text_context()
        locator = {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "notes-field",
        }
        expected = NativeInputDispatchReceipt("dispatched_unverified", 4321, 2)
        with (
            patch.object(self.resolver, "resolve_semantic_target", return_value=_semantic_target()) as resolve,
            patch.object(self.adapter, "type_text_semantic", return_value=expected) as dispatch,
        ):
            result = self.adapter.type_text_for_operation(locator, trusted_context=context)
        self.assertEqual(
            (result.status, result.process_id, result.event_count),
            ("dispatched_unverified", 4321, 2),
        )
        self.assertEqual(dict(result.verification_target), {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXButton",
            "label": "Save",
            "ax_identifier": "save-button",
        })
        resolve.assert_called_once()
        self.assertEqual(resolve.call_args.kwargs["observation_ref"], "observation-ref")
        dispatch.assert_called_once()
        dispatched_target, dispatched_text = dispatch.call_args.args
        self.assertEqual(dispatched_text, "exact approved text")
        self.assertEqual(dispatched_target.source_observation_ref, "observation-ref")
        self.assertEqual(dispatched_target.application_id, "com.example.editor")
        self.assertEqual(dispatched_target.window_id, "Document")
        self.assertEqual(dispatched_target.element_id, "save-button")
        self.assertEqual(dispatch.call_args.kwargs, {
            "operation_record": context.operation_record,
            "request_state": context.request_state,
            "conversation_id": context.conversation_id,
            "timeout_seconds": 10,
        })

    def test_operation_type_text_rejects_provider_text_or_extra_target_fields(self):
        context = self._trusted_type_text_context()
        locator = {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "notes-field",
            "text": "provider supplied alternative",
        }
        with patch.object(self.resolver, "resolve_semantic_target") as resolve:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "semantic_target_locator_invalid"):
                self.adapter.type_text_for_operation(locator, trusted_context=context)
        resolve.assert_not_called()

    def test_operation_type_text_rejects_unadmitted_or_out_of_scope_context(self):
        context = self._trusted_type_text_context()
        context.request_state["computer_use_execution_admitted"] = False
        locator = {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "notes-field",
        }
        with patch.object(self.resolver, "resolve_semantic_target") as resolve:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "trusted_operation_context_invalid"):
                self.adapter.type_text_for_operation(locator, trusted_context=context)
        resolve.assert_not_called()

    def test_semantic_type_text_fails_closed_without_approved_operation_binding(self):
        with self.assertRaisesRegex(NativeInputError, "approved_operation_text_binding_missing"):
            self.adapter.type_text_semantic(
                _semantic_target(), "ordinary text", operation_record=self.operation,
                request_state=self.request_state, conversation_id=self.conversation_id,
            )

    def test_semantic_type_text_rejects_text_mismatching_approved_operation_binding(self):
        self.adapter._approved_text_resolver = lambda **kwargs: "approved text"
        binding = replace(
            _binding(), role="AXTextField", label="Notes",
            focused=True, editable=True,
        )
        with (
            patch.object(
                self.resolver, "revalidate_semantic_target",
                side_effect=lambda target, **kwargs: kwargs["live_revalidator"](binding),
            ),
            self.assertRaisesRegex(
                NativeInputError, "text_does_not_match_approved_operation_binding"
            ),
        ):
            self.adapter.type_text_semantic(
                _semantic_target(), "different text", operation_record=self.operation,
                request_state=self.request_state, conversation_id=self.conversation_id,
            )

    def test_semantic_type_text_rejects_sensitive_content_before_dispatch(self):
        for text in ("my password", "API key", "رمز عبور"):
            with self.subTest(text=text), patch.object(self.process_manager, "run") as run:
                with self.assertRaisesRegex(NativeInputError, "text_input_rejected_by_safety_policy"):
                    self.adapter.type_text_semantic(
                        _semantic_target(), text, operation_record=self.operation,
                        request_state=self.request_state, conversation_id=self.conversation_id,
                    )
                run.assert_not_called()

    def test_semantic_type_text_rejects_oversized_and_control_input(self):
        for text in ("x" * 21, "line\nbreak"):
            with self.subTest(text=text), patch.object(self.process_manager, "run") as run:
                with self.assertRaises(NativeInputError):
                    self.adapter.type_text_semantic(
                        _semantic_target(), text, operation_record=self.operation,
                        request_state=self.request_state, conversation_id=self.conversation_id,
                    )
                run.assert_not_called()

    def test_semantic_type_text_rejects_secure_or_sensitive_target(self):
        for role, label in (("AXSecureTextField", "Notes"), ("AXTextField", "Password")):
            binding = replace(_binding(), role=role, label=label, focused=True, editable=True)
            with self.subTest(role=role, label=label):  # noqa: SIM117
                with (
                    patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
                    patch.object(self.process_manager, "run") as run,
                    patch.object(self.resolver, "revalidate_semantic_target",
                                  side_effect=lambda target, binding=binding, **kwargs: kwargs["live_revalidator"](binding)),
                ):
                    with self.assertRaisesRegex(NativeInputError, "text_target_is_sensitive_or_ambiguous"):
                        self.adapter.type_text_semantic(
                            _semantic_target(), "ordinary text", operation_record=self.operation,
                            request_state=self.request_state, conversation_id=self.conversation_id,
                        )
                    run.assert_not_called()

    def test_visual_click_uses_exact_evidence_and_unique_ax_target(self):
        ax_target = {
            "ax_identifier": "consent-checkbox", "role": "AXCheckBox",
            "label": "Enable feature", "value": "false", "ax_window_id": "Document",
        }
        verification_target = {
            "observation_ref": "observation-ref", "application_id": "com.example.editor",
            "window_id": "Document", "element_id": "consent-checkbox",
            "process_id": 4321, "process_instance_id": "4321:1793872800000",
            "role": "AXCheckBox", "label": "Enable feature",
            "ax_identifier": "consent-checkbox",
        }
        output = json.dumps({
            "status": "dispatched_unverified", "code": "mouse_click_posted",
            "process_id": 4321, "event_count": 2, "ax_target": ax_target,
        })
        with (
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(output)) as run,
            patch.object(self.resolver, "bind_visual_click_target", return_value=verification_target) as bind,
            self._allow_visual(),
        ):
            receipt = self.adapter.click_visual(
                _visual_target(), operation_record=self.operation,
                request_state=self.request_state, conversation_id=self.conversation_id,
                expected_ax_target=_approved_visual_selector(),
            )
        self.assertEqual(receipt.event_count, 2)
        self.assertEqual(dict(receipt.verification_target), verification_target)
        bind.assert_called_once()
        payload = json.loads(run.call_args.kwargs["input_data"])
        self.assertEqual(payload, {
            "mode": "visual_click", "application_id": "com.example.editor",
            "window_id": 42, "image_width": 100, "image_height": 80,
            "window_frame": {"x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0},
            "coordinate_space_version": "macos-cg-global-top-left.v1",
            "display_origin": {"x": 10.0, "y": 20.0},
            "backing_scale_x": 0.125, "backing_scale_y": 80 / 600,
            "normalized_x": 0.505, "normalized_y": 40.5 / 80,
            "x_pixel": 50, "y_pixel": 40, "ax_window_id": "Document",
            "process_id": 4321, "process_instance_id": "4321:1793872800000",
            "expected_ax_identifier": "consent-checkbox",
            "expected_ax_label": "Enable feature",
            "expected_ax_role": "AXCheckBox",
            "operation_deadline_epoch": self.adapter._operation_deadline_epoch(self.operation),
        })

    def test_visual_click_without_ax_snapshot_binding_is_rejected_before_helper(self):
        target = replace(
            _visual_target(), observation_ref=None, ax_window_id=None,
            process_id=None, process_instance_id=None, ax_observed_at=None,
        )
        selector = _approved_visual_selector()
        selector["ax_window_id"] = None
        with patch.object(self.process_manager, "run") as run:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "visual_click_requires_unique_ax_mapping"):
                self.adapter.click_visual(
                    target, operation_record=self.operation,
                    request_state=self.request_state, conversation_id=self.conversation_id,
                    expected_ax_target=selector,
                )
        run.assert_not_called()

    def test_visual_click_rejection_without_ax_receipt_remains_definite_no_dispatch(self):
        rejected = json.dumps({
            "status": "rejected", "code": "visual_target_ax_mapping_failed",
            "process_id": 0, "event_count": 0,
        })
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(rejected)) as run,
            self._allow_visual(),
        ):
            with self.assertRaisesRegex(NativeInputError, "visual_target_ax_mapping_failed"):
                self.adapter.click_visual(
                    _visual_target(), operation_record=self.operation,
                    request_state=self.request_state, conversation_id=self.conversation_id,
                    expected_ax_target=_approved_visual_selector(),
                )
        run.assert_called_once()

    def test_visual_click_missing_ax_mapping_after_dispatch_is_unknown(self):
        malformed_success = json.dumps({
            "status": "dispatched_unverified", "code": "mouse_click_posted",
            "process_id": 4321, "event_count": 2,
        })
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(malformed_success)),
            self._allow_visual(),
        ):
            with self.assertRaisesRegex(
                NativeInputDispatchUnknown, "native_input_helper_output_invalid_dispatch_unknown"
            ):
                self.adapter.click_visual(
                    _visual_target(), operation_record=self.operation,
                    request_state=self.request_state, conversation_id=self.conversation_id,
                    expected_ax_target=_approved_visual_selector(),
                )

    def test_semantic_key_uses_only_allowlisted_single_key(self):
        output = self.success_output.replace("mouse_click_posted", "key_pair_posted")
        focused_binding = replace(_binding(), focused=True)
        with (
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(output)) as run,
            self._allow_semantic(binding=focused_binding),
        ):
            receipt = self.adapter.press_key_semantic(
                _semantic_target(), "tab",
                operation_record=self.operation,
                request_state=self.request_state,
                conversation_id=self.conversation_id,
            )
        self.assertEqual(receipt.event_count, 2)
        self.assertEqual(dict(receipt.verification_target), {
            "observation_ref": "observation-ref",
            "application_id": "com.example.editor",
            "window_id": "Document",
            "element_id": "save-button",
            "process_id": 4321,
            "process_instance_id": "4321:1793872800000",
            "role": "AXButton",
            "label": "Save",
            "ax_identifier": "save-button",
        })
        payload = json.loads(run.call_args.kwargs["input_data"])
        self.assertEqual(payload["mode"], "semantic_key")
        self.assertEqual(payload["key"], "tab")

    def test_semantic_click_rejects_non_checkbox_before_native_dispatch(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(binding=_binding()),
        ):
            with self.assertRaisesRegex(NativeInputError, "semantic_target_revalidation_failed"):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_semantic_tab_rejects_unfocused_target_before_native_dispatch(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(binding=replace(_binding(), focused=False)),
        ):
            with self.assertRaisesRegex(NativeInputError, "semantic_target_revalidation_failed"):
                self.adapter.press_key_semantic(
                    _semantic_target(), "tab",
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_semantic_input_rejects_non_tab_keys(self):
        with patch.object(self.process_manager, "run") as run:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "key_not_allowed"):
                self.adapter.press_key_semantic(
                    _semantic_target(), "return",
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_destructive_or_unknown_key_is_rejected_before_revalidation(self):
        with patch.object(self.process_manager, "run") as run:  # noqa: SIM117
            with self.assertRaisesRegex(NativeInputError, "key_not_allowed"):
                self.adapter.press_key_semantic(
                    _semantic_target(), "return",
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_failed_semantic_revalidation_never_starts_helper(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(result=False),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "semantic_target_revalidation_failed"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_helper_rejection_is_not_reported_as_dispatch(self):
        rejected = json.dumps({
            "status": "rejected", "code": "post_event_permission_required",
            "process_id": 0, "event_count": 0,
        })
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(rejected)),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "post_event_permission_required"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_malformed_helper_output_fails_closed(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success("{}")),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputDispatchUnknown, "native_input_helper_output_invalid_dispatch_unknown"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_successful_helper_with_non_string_stdout_is_dispatch_unknown(self):
        completed_without_receipt = ProcessResult(
            True, "completed", None, "", 0
        )
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(
                self.process_manager, "run", return_value=completed_without_receipt
            ),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputDispatchUnknown,
                "native_input_helper_output_invalid_dispatch_unknown",
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_process_cancellation_is_not_reported_as_dispatch(self):
        cancelled = ProcessResult(
            False, "cancelled", "", "", -15,
            cancelled=True, process_started=True,
        )
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=cancelled),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "native_input_cancelled_dispatch_unknown"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_process_cancellation_before_helper_start_is_definite_no_dispatch(self):
        cancelled = ProcessResult(
            False, "cancelled", "", "", None, cancelled=True,
        )
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=cancelled),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "native_input_cancelled_before_dispatch"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_expired_operation_deadline_rejects_before_helper_start(self):
        expired_operation = dict(self.operation)
        expired_operation["created_at"] = (
            datetime.now(timezone.utc) - timedelta(seconds=61)  # noqa: UP017 — retain Python 3.10 compatibility.
        ).isoformat()
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(binding=replace(
                _binding(), role="AXCheckBox", label="Enable feature", value="false"
            )),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "operation_deadline_expired_before_dispatch"
            ):
                self.adapter.click_semantic(
                    replace(_semantic_target(), role="AXCheckBox", label="Enable feature"),
                    operation_record=expired_operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_non_macos_platform_is_rejected(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Linux"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "native_input_requires_macos"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )
        run.assert_not_called()

    def test_timeout_and_request_identity_are_bounded(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputError, "native_input_timeout_invalid"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                    timeout_seconds=16,
                )
        run.assert_not_called()

    def test_visual_revalidation_failure_never_starts_helper(self):
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run") as run,
            self._allow_visual(result=False),
        ):
            with self.assertRaisesRegex(NativeInputError, "visual_target_revalidation_failed"):
                self.adapter.click_visual(
                    _visual_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                    expected_ax_target=_approved_visual_selector(),
                )
        run.assert_not_called()

    def test_helper_timeout_is_reported_as_dispatch_unknown(self):
        timed_out = ProcessResult(
            False, "timed out", "", "", -9, timed_out=True
        )
        with (  # noqa: SIM117
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=timed_out),
            self._allow_semantic(),
        ):
            with self.assertRaisesRegex(
                NativeInputDispatchUnknown, "native_input_timed_out_dispatch_unknown"
            ):
                self.adapter.click_semantic(
                    _semantic_target(),
                    operation_record=self.operation,
                    request_state=self.request_state,
                    conversation_id=self.conversation_id,
                )

    def test_visual_click_dispatches_to_resolved_process(self):
        source = Path(__file__).parents[1] / "agent" / "computer_use" / "macos_native_input.swift"
        content = source.read_text(encoding="utf-8")
        self.assertIn('guard postClick(point, to: pid, deadlineEpoch: deadlineEpoch)', content)
        self.assertNotIn('guard postClick(point) ', content)

    def test_visual_click_dispatch_payload_contains_capture_time_frame(self):
        native_target = {
            "ax_identifier": "checkbox-id",
            "role": "AXCheckBox",
            "label": "Enable feature",
            "value": "false",
            "ax_window_id": "Document",
        }
        output = json.dumps({
            "status": "dispatched_unverified",
            "code": "mouse_click_posted",
            "process_id": 4321,
            "event_count": 2,
            "ax_target": native_target,
        })
        with (
            patch("agent.computer_use.macos_native_input.platform.system", return_value="Darwin"),
            patch.object(self.process_manager, "run", return_value=self._managed_success(output)) as run,
            self._allow_visual(),
            patch.object(self.resolver, "bind_visual_click_target", return_value={"element_id": "checkbox-id"}),
        ):
            receipt = self.adapter.click_visual(
                _visual_target(),
                operation_record=self.operation,
                request_state=self.request_state,
                conversation_id=self.conversation_id,
                expected_ax_target=_approved_visual_selector(),
            )
        self.assertEqual(receipt.status, "dispatched_unverified")
        payload = json.loads(run.call_args.kwargs["input_data"])
        self.assertEqual(payload["window_frame"], {
            "x": 10.0, "y": 20.0, "width": 800.0, "height": 600.0,
        })
        self.assertEqual(payload["coordinate_space_version"], "macos-cg-global-top-left.v1")
        self.assertEqual(payload["display_origin"], {"x": 10.0, "y": 20.0})
        self.assertAlmostEqual(payload["backing_scale_x"], 0.125)
        self.assertAlmostEqual(payload["backing_scale_y"], 80 / 600)
        self.assertAlmostEqual(payload["normalized_x"], 0.505)
        self.assertAlmostEqual(payload["normalized_y"], 40.5 / 80)

    def test_helper_source_does_not_reintroduce_legacy_text_or_apple_script(self):
        source = Path(__file__).parents[1] / "agent" / "computer_use" / "macos_native_input.swift"
        content = source.read_text(encoding="utf-8")
        self.assertNotIn("NSAppleScript", content)
        self.assertNotIn("osascript", content)
        self.assertIn("semantic_type_text", content)
        self.assertIn("keyboardSetUnicodeString", content)
        self.assertIn('guard role == "AXCheckBox"', content)
        self.assertIn("AXUIElementCopyElementAtPosition", content)
        self.assertIn("kAXFocusedWindowAttribute", content)
        self.assertIn("visualCheckboxAXTarget", content)
        self.assertIn('object["window_frame"]', content)
        self.assertIn("macos-cg-global-top-left.v1", content)
        self.assertIn('object["display_origin"]', content)
        self.assertIn('object["backing_scale_x"]', content)
        self.assertIn('object["normalized_x"]', content)
        self.assertIn("captureFrame", content)
        self.assertIn("approximatelyEqual(", content)
        self.assertIn("identifierCount == 1", content)
        self.assertIn('object["expected_value"]', content)
        self.assertIn("kAXValueAttribute", content)
        self.assertIn('let keyCodes: [String: CGKeyCode] = ["tab": 48]', content)
        self.assertIn("CGEvent", content)
        self.assertIn("operation_deadline_epoch", content)
        self.assertIn("Date().timeIntervalSince1970 < deadlineEpoch", content)


if __name__ == "__main__":
    unittest.main()
