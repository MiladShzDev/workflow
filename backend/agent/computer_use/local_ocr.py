"""Bounded, consent-gated local OCR for Operation-owned Computer Use evidence.

The helper is read-only. It returns untrusted text and normalized image-space boxes;
it never creates Action targets or authorizes input.
"""
from __future__ import annotations

import json
import math
import platform
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.computer_use.visual_evidence_store import (
    VisualEvidenceStore,
    VisualEvidenceValidationError,
)
from agent.process_manager import ProcessManager

_MAX_OUTPUT_BYTES = 256 * 1024
_MAX_LINES = 256
_MAX_LINE_CHARS = 256
_MAX_TEXT_BYTES = 32_768
_SENSITIVE_LABEL = re.compile(
    r"(?:password|passcode|one[- ]?time|otp|verification(?:\s+code)?|"
    r"recovery|security|secret|token|api[ _-]?key|access[ _-]?key|"
    r"credential|رمز|گذرواژه|کد\s*تایید|کد\s*یکبار\s*مصرف|بازیابی)"
    r"\s*(?:[:：]|$)",
    re.IGNORECASE,
)
_SENSITIVE_VALUE = re.compile(
    r"^(?:\d{6,8}|(?:sk|ghp|github_pat|xox[baprs])-[-A-Za-z0-9_]{12,})$",
    re.IGNORECASE,
)


class LocalOCRError(RuntimeError):
    """Local OCR could not safely process the authorized evidence."""


@dataclass(frozen=True, slots=True)
class OCRTextLine:
    text: str
    confidence: float
    bounding_box: dict[str, float]


@dataclass(frozen=True, slots=True)
class LocalOCRResult:
    schema_version: int
    status: str
    source: str
    content_trust: str
    lines: tuple[OCRTextLine, ...]
    truncated: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "status": self.status,
            "source": self.source,
            "content_trust": self.content_trust,
            "text": "\n".join(line.text for line in self.lines),
            "lines": [
                {
                    "text": line.text,
                    "confidence": line.confidence,
                    "bounding_box": dict(line.bounding_box),
                }
                for line in self.lines
            ],
            "truncated": self.truncated,
            "media_bytes_included": False,
        }


def validate_local_ocr_consent(
    consent: Mapping[str, Any],
    *,
    operation_id: str,
    request_id: str,
    conversation_id: str,
    approved_proposal_digest: str,
    provider_id: str,
    model_id: str,
) -> None:
    """Require a distinct authenticated, one-shot consent for local OCR."""
    expected = {
        "granted": True,
        "source": "authenticated_desktop_decision",
        "operation_id": operation_id,
        "request_id": request_id,
        "conversation_id": conversation_id,
        "approved_proposal_digest": approved_proposal_digest,
        "provider_id": provider_id,
        "model_id": model_id,
        "destination": "local_ocr",
    }
    if not isinstance(consent, Mapping) or any(
        consent.get(key) != value for key, value in expected.items()
    ):
        raise LocalOCRError("local_ocr_consent_missing_or_mismatched")


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        raise LocalOCRError("local_ocr_line_text_invalid")
    cleaned = "".join(
        char for char in value[:_MAX_LINE_CHARS]
        if ord(char) >= 32 and not 127 <= ord(char) <= 159
    ).strip()
    return cleaned


def _normalize_result(raw: Any) -> LocalOCRResult:
    if (
        not isinstance(raw, dict)
        or set(raw) != {"schema_version", "status", "lines", "truncated"}
        or type(raw.get("schema_version")) is not int
        or raw["schema_version"] != 1
        or not isinstance(raw.get("status"), str)
        or raw.get("status") not in {"complete", "truncated"}
        or type(raw.get("truncated")) is not bool
        or (raw.get("status") == "truncated" and raw.get("truncated") is not True)
        or (raw.get("status") == "complete" and raw.get("truncated") is not False)
        or not isinstance(raw.get("lines"), list)
        or len(raw["lines"]) > _MAX_LINES
    ):
        raise LocalOCRError("local_ocr_result_shape_invalid")

    normalized: list[OCRTextLine] = []
    redact_next = False
    total_bytes = 0
    for item in raw["lines"]:
        if (
            not isinstance(item, dict)
            or set(item) != {"text", "confidence", "bounding_box"}
        ):
            raise LocalOCRError("local_ocr_line_shape_invalid")
        text = _clean_text(item["text"])
        confidence = item["confidence"]
        box = item["bounding_box"]
        if (
            isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not math.isfinite(float(confidence))
            or not 0 <= float(confidence) <= 1
            or not isinstance(box, dict)
            or set(box) != {"x", "y", "width", "height"}
            or any(
                isinstance(box[key], bool)
                or not isinstance(box[key], (int, float))
                or not math.isfinite(float(box[key]))
                for key in ("x", "y", "width", "height")
            )
        ):
            raise LocalOCRError("local_ocr_geometry_invalid")
        normalized_box = {key: float(box[key]) for key in ("x", "y", "width", "height")}
        if (
            not 0 <= normalized_box["x"] <= 1
            or not 0 <= normalized_box["y"] <= 1
            or not 0 < normalized_box["width"] <= 1
            or not 0 < normalized_box["height"] <= 1
            or normalized_box["x"] + normalized_box["width"] > 1.000001
            or normalized_box["y"] + normalized_box["height"] > 1.000001
        ):
            raise LocalOCRError("local_ocr_geometry_out_of_bounds")

        sensitive_label = bool(_SENSITIVE_LABEL.search(text))
        sensitive_value = bool(_SENSITIVE_VALUE.fullmatch(text))
        if sensitive_label or sensitive_value or redact_next:
            text = "[REDACTED]"
        redact_next = sensitive_label
        if not text:
            continue
        total_bytes += len(text.encode("utf-8")) + (1 if normalized else 0)
        if total_bytes > _MAX_TEXT_BYTES:
            raise LocalOCRError("local_ocr_text_budget_exceeded")
        normalized.append(OCRTextLine(text, float(confidence), normalized_box))

    return LocalOCRResult(
        schema_version=1,
        status=raw["status"],
        source="local_apple_vision",
        content_trust="untrusted_observation",
        lines=tuple(normalized),
        truncated=raw["truncated"],
    )


class LocalOCRService:
    """Invoke the fixed Apple Vision helper through the managed process boundary."""

    def __init__(
        self,
        process_manager: ProcessManager,
        *,
        helper_path: str | Path | None = None,
        timeout_seconds: int = 20,
    ) -> None:
        if not isinstance(process_manager, ProcessManager):
            raise TypeError("A managed ProcessManager is required")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 30:
            raise ValueError("timeout_seconds must be between 1 and 30")
        self._process_manager = process_manager
        self._helper_path = (
            Path(helper_path) if helper_path is not None
            else Path(__file__).with_name("local_ocr_vision.swift")
        ).absolute()
        self._timeout_seconds = timeout_seconds

    def recognize(
        self,
        image: bytes,
        *,
        consent: Mapping[str, Any],
        operation_id: str,
        request_id: str,
        conversation_id: str,
        approved_proposal_digest: str,
        provider_id: str,
        model_id: str,
        deadline_epoch: float | None = None,
    ) -> LocalOCRResult:
        validate_local_ocr_consent(
            consent,
            operation_id=operation_id,
            request_id=request_id,
            conversation_id=conversation_id,
            approved_proposal_digest=approved_proposal_digest,
            provider_id=provider_id,
            model_id=model_id,
        )
        if platform.system() != "Darwin":
            raise LocalOCRError("local_ocr_requires_macos")
        if deadline_epoch is not None and (
            isinstance(deadline_epoch, bool)
            or not isinstance(deadline_epoch, (int, float))
            or not math.isfinite(float(deadline_epoch))
            or deadline_epoch <= 0
        ):
            raise LocalOCRError("local_ocr_deadline_invalid")
        if not isinstance(image, bytes) or not 33 <= len(image) <= VisualEvidenceStore.MAX_IMAGE_BYTES:
            raise LocalOCRError("local_ocr_image_size_invalid")
        try:
            width, height = VisualEvidenceStore._validate_png(image)
        except VisualEvidenceValidationError as exc:
            raise LocalOCRError("local_ocr_image_invalid") from exc
        if width * height > VisualEvidenceStore.MAX_PIXELS:
            raise LocalOCRError("local_ocr_pixel_budget_exceeded")
        helper = self._helper_path
        if helper.is_symlink() or not helper.is_file():
            raise LocalOCRError("local_ocr_helper_unavailable")

        try:
            with tempfile.TemporaryDirectory(prefix="myagent-cu-ocr-") as directory:
                image_path = Path(directory) / "evidence.png"
                image_path.write_bytes(image)
                image_path.chmod(0o600)
                managed = self._process_manager.run(
                    "/usr/bin/swift",
                    [str(helper), str(image_path)],
                    Path(directory),
                    self._timeout_seconds,
                    deadline_epoch=deadline_epoch,
                )
                if managed.cancelled:
                    raise LocalOCRError("local_ocr_cancelled")
                if managed.deadline_expired:
                    raise LocalOCRError("local_ocr_deadline_expired")
                if managed.timed_out:
                    raise LocalOCRError("local_ocr_timed_out")
                if not managed.success or managed.output_truncated:
                    raise LocalOCRError("local_ocr_runtime_failed")
                output = managed.stdout.encode("utf-8")
        except LocalOCRError:
            raise
        except (OSError, RuntimeError, ValueError, UnicodeEncodeError) as exc:
            raise LocalOCRError("local_ocr_runtime_failed") from exc

        if not output or len(output) > _MAX_OUTPUT_BYTES:
            raise LocalOCRError("local_ocr_output_size_invalid")
        try:
            raw = json.loads(output)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise LocalOCRError("local_ocr_output_invalid_json") from exc
        return _normalize_result(raw)
