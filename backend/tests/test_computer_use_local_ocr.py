from __future__ import annotations

import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from agent.computer_use.local_ocr import (
    LocalOCRError,
    LocalOCRService,
    _normalize_result,
    validate_local_ocr_consent,
)
from agent.process_manager import ProcessManager, ProcessResult


def _consent(**overrides):
    value = {
        "granted": True,
        "source": "authenticated_desktop_decision",
        "operation_id": "operation-1",
        "request_id": "request-1",
        "conversation_id": "c" * 32,
        "approved_proposal_digest": "a" * 64,
        "provider_id": "provider-1",
        "model_id": "model-1",
        "destination": "local_ocr",
    }
    value.update(overrides)
    return value


def _raw(lines=None):
    return {
        "schema_version": 1,
        "status": "complete",
        "truncated": False,
        "lines": lines if lines is not None else [{
            "text": "Settings",
            "confidence": 0.98,
            "bounding_box": {"x": 0.1, "y": 0.2, "width": 0.3, "height": 0.1},
        }],
    }


class LocalOCRContractTests(unittest.TestCase):
    def test_consent_is_bound_to_exact_operation_request_and_destination(self):
        validate_local_ocr_consent(
            _consent(),
            operation_id="operation-1",
            request_id="request-1",
            conversation_id="c" * 32,
            approved_proposal_digest="a" * 64,
            provider_id="provider-1",
            model_id="model-1",
        )
        for changed in (
            {"operation_id": "operation-2"},
            {"request_id": "request-2"},
            {"model_id": "model-2"},
            {"destination": "original_local_model"},
            {"granted": False},
        ):
            with self.subTest(changed=changed), self.assertRaises(LocalOCRError):
                validate_local_ocr_consent(
                    _consent(**changed),
                    operation_id="operation-1",
                    request_id="request-1",
                    conversation_id="c" * 32,
                    approved_proposal_digest="a" * 64,
                    provider_id="provider-1",
                    model_id="model-1",
                )

    def test_sensitive_labels_and_following_values_are_redacted(self):
        result = _normalize_result(_raw([
            {"text": "Password", "confidence": 0.9,
             "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1}},
            {"text": "secret-value", "confidence": 0.9,
             "bounding_box": {"x": 0.1, "y": 0.2, "width": 0.2, "height": 0.1}},
            {"text": "Continue", "confidence": 0.9,
             "bounding_box": {"x": 0.1, "y": 0.3, "width": 0.2, "height": 0.1}},
        ]))
        self.assertEqual([line.text for line in result.lines],
                         ["[REDACTED]", "[REDACTED]", "Continue"])
        self.assertEqual(result.content_trust, "untrusted_observation")

    def test_credential_like_values_are_redacted(self):
        result = _normalize_result(_raw([{
            "text": "ghp-abcdefghijklmnop",
            "confidence": 0.9,
            "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1},
        }]))
        self.assertEqual(result.lines[0].text, "[REDACTED]")

    def test_rejects_non_finite_confidence_and_out_of_bounds_geometry(self):
        for confidence, box in (
            (math.nan, {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1}),
            (0.9, {"x": 0.9, "y": 0.1, "width": 0.2, "height": 0.1}),
        ):
            with self.subTest(confidence=confidence, box=box), self.assertRaises(LocalOCRError):
                _normalize_result(_raw([{
                    "text": "hello", "confidence": confidence, "bounding_box": box,
                }]))

    def test_result_projection_never_contains_media_bytes(self):
        result = _normalize_result(_raw()).to_dict()
        self.assertFalse(result["media_bytes_included"])
        self.assertNotIn("image", result)
        self.assertNotIn("base64", json.dumps(result).lower())

    def test_text_budget_includes_joined_line_separators(self):
        line = {
            "text": "x" * 128,
            "confidence": 0.9,
            "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1},
        }
        with self.assertRaisesRegex(LocalOCRError, "text_budget_exceeded"):
            _normalize_result(_raw([line] * 256))

    def test_text_budget_counts_utf8_bytes_for_multibyte_observations(self):
        lines = [{
            "text": "😀" * 256,
            "confidence": 0.9,
            "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1},
        } for _ in range(128)]
        with self.assertRaisesRegex(LocalOCRError, "text_budget_exceeded"):
            _normalize_result(_raw(lines))

    def test_accepts_exact_32_kib_utf8_text_budget(self):
        lines = [{
            "text": "😀" * 256,
            "confidence": 0.9,
            "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1},
        } for _ in range(31)]
        lines.append({
            "text": ("😀" * 248) + "a",
            "confidence": 0.9,
            "bounding_box": {"x": 0.1, "y": 0.1, "width": 0.2, "height": 0.1},
        })
        result = _normalize_result(_raw(lines))
        self.assertEqual(len(result.to_dict()["text"].encode("utf-8")), 32_768)

    def test_rejects_more_than_bounded_line_count(self):
        with self.assertRaisesRegex(LocalOCRError, "result_shape_invalid"):
            _normalize_result(_raw([_raw()["lines"][0]] * 257))


class LocalOCRServiceTests(unittest.TestCase):
    def test_rejects_non_macos_before_launch(self):
        manager = Mock(spec=ProcessManager)
        service = LocalOCRService(manager)
        with (
            patch("agent.computer_use.local_ocr.platform.system", return_value="Linux"),
            self.assertRaisesRegex(LocalOCRError, "requires_macos"),
        ):
            service.recognize(
                b"invalid", consent=_consent(),
                operation_id="operation-1", request_id="request-1",
                conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                provider_id="provider-1", model_id="model-1",
            )
        manager.run.assert_not_called()

    def test_rejects_unconsented_request_before_helper_launch(self):
        manager = Mock(spec=ProcessManager)
        service = LocalOCRService(manager)
        with self.assertRaisesRegex(LocalOCRError, "consent_missing"):
            service.recognize(
                b"invalid", consent=_consent(granted=False),
                operation_id="operation-1", request_id="request-1",
                conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                provider_id="provider-1", model_id="model-1",
            )
        manager.run.assert_not_called()

    def test_rejects_invalid_operation_deadline_before_helper_launch(self):
        manager = Mock(spec=ProcessManager)
        service = LocalOCRService(manager)
        with (
            patch("agent.computer_use.local_ocr.platform.system", return_value="Darwin"),
            self.assertRaisesRegex(LocalOCRError, "deadline_invalid"),
        ):
            service.recognize(
                b"invalid", consent=_consent(),
                operation_id="operation-1", request_id="request-1",
                conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                provider_id="provider-1", model_id="model-1",
                deadline_epoch=float("nan"),
            )
        manager.run.assert_not_called()

    def test_managed_helper_failure_is_fail_closed(self):
        manager = Mock(spec=ProcessManager)
        manager.run.return_value = Mock(
            cancelled=False, timed_out=False, deadline_expired=False, success=False, stdout="", stderr="",
        )
        service = LocalOCRService(manager)
        with (
            patch("agent.computer_use.local_ocr.platform.system", return_value="Darwin"),
            patch("agent.computer_use.local_ocr.VisualEvidenceStore._validate_png",
                  return_value=(10, 10)),
            patch.object(Path, "is_symlink", return_value=False),
            TemporaryDirectory() as directory,
        ):
            service._helper_path = Path(directory) / "helper.swift"
            service._helper_path.write_text("// test helper", encoding="utf-8")
            with self.assertRaisesRegex(LocalOCRError, "runtime_failed"):
                service.recognize(
                    b"x" * 45, consent=_consent(),
                    operation_id="operation-1", request_id="request-1",
                    conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                    provider_id="provider-1", model_id="model-1",
                )
        manager.run.assert_called_once()

    def test_success_returns_typed_untrusted_text_and_cleans_temp_image(self):
        manager = Mock(spec=ProcessManager)
        manager.run.return_value = ProcessResult(
            success=True,
            message="Process completed successfully",
            stdout=json.dumps(_raw()),
            stderr="",
            return_code=0,
            process_started=True,
        )
        service = LocalOCRService(manager)
        with (
            patch("agent.computer_use.local_ocr.platform.system", return_value="Darwin"),
            patch("agent.computer_use.local_ocr.VisualEvidenceStore._validate_png",
                  return_value=(10, 10)),
            patch.object(Path, "is_symlink", return_value=False),
            TemporaryDirectory() as directory,
        ):
            service._helper_path = Path(directory) / "helper.swift"
            service._helper_path.write_text("// test helper", encoding="utf-8")
            result = service.recognize(
                b"x" * 45, consent=_consent(),
                operation_id="operation-1", request_id="request-1",
                conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                provider_id="provider-1", model_id="model-1",
            )
            helper_path, image_path = (
                Path(manager.run.call_args.args[1][0]),
                Path(manager.run.call_args.args[1][1]),
            )
            helper_cwd = Path(manager.run.call_args.args[2])
            self.assertTrue(helper_path.is_absolute())
            self.assertEqual(helper_cwd, image_path.parent)
            self.assertNotEqual(helper_cwd, Path.cwd())
            self.assertEqual(result.lines[0].text, "Settings")
            self.assertEqual(result.content_trust, "untrusted_observation")
            self.assertFalse(result.to_dict()["media_bytes_included"])
            self.assertFalse(image_path.exists())

    def test_rejects_truncated_managed_process_output(self):
        manager = Mock(spec=ProcessManager)
        manager.run.return_value = ProcessResult(
            success=True,
            message="Process completed successfully",
            stdout=json.dumps(_raw()),
            stderr="",
            return_code=0,
            process_started=True,
            output_truncated=True,
        )
        service = LocalOCRService(manager)
        with (
            patch("agent.computer_use.local_ocr.platform.system", return_value="Darwin"),
            patch("agent.computer_use.local_ocr.VisualEvidenceStore._validate_png",
                  return_value=(10, 10)),
            patch.object(Path, "is_symlink", return_value=False),
            TemporaryDirectory() as directory,
        ):
            service._helper_path = Path(directory) / "helper.swift"
            service._helper_path.write_text("// test helper", encoding="utf-8")
            with self.assertRaisesRegex(LocalOCRError, "runtime_failed"):
                service.recognize(
                    b"x" * 45, consent=_consent(),
                    operation_id="operation-1", request_id="request-1",
                    conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                    provider_id="provider-1", model_id="model-1",
                )

    def test_rejects_helper_timeout_and_cancellation(self):
        for field, code in (
            ("timed_out", "timed_out"),
            ("cancelled", "cancelled"),
            ("deadline_expired", "deadline_expired"),
        ):
            manager = Mock(spec=ProcessManager)
            manager.run.return_value = Mock(
                cancelled=field == "cancelled",
                timed_out=field == "timed_out",
                deadline_expired=field == "deadline_expired",
                success=False,
                stdout="",
                stderr="",
            )
            service = LocalOCRService(manager)
            with (
                self.subTest(field=field),
                patch("agent.computer_use.local_ocr.platform.system", return_value="Darwin"),
                patch("agent.computer_use.local_ocr.VisualEvidenceStore._validate_png",
                      return_value=(10, 10)),
                patch.object(Path, "is_symlink", return_value=False),
                self.assertRaisesRegex(LocalOCRError, code),
                TemporaryDirectory() as directory,
            ):
                service._helper_path = Path(directory) / "helper.swift"
                service._helper_path.write_text("// test helper", encoding="utf-8")
                service.recognize(
                    b"x" * 45, consent=_consent(),
                    operation_id="operation-1", request_id="request-1",
                    conversation_id="c" * 32, approved_proposal_digest="a" * 64,
                    provider_id="provider-1", model_id="model-1",
                )


if __name__ == "__main__":
    unittest.main()
