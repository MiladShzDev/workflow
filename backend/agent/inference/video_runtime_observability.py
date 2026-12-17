"""Bounded, privacy-preserving event contract for video Runtime observability."""

from __future__ import annotations

import json
import math
import re
import threading
import uuid
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from types import MappingProxyType
from typing import Protocol

_EVENT_NAMES = frozenset(
    {
        "driver_dispatched",
        "driver_progress",
        "driver_completed",
        "driver_failed",
        "driver_cancelled",
        "driver_output_finalized",
        "driver_model_resolved",
        "driver_runtime_resolved",
        "driver_readiness_resolved",
        "driver_output_inspected",
        "video_asset_published",
        "video_asset_publication_rolled_back",
        "video_asset_publication_failed",
    }
)
_OUTCOMES = frozenset({"started", "progress", "succeeded", "failed", "cancelled"})
_COMPONENTS = frozenset({"execution_registry", "scheduler", "driver", "asset_manager"})
_DRIVER_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}")
_ATTRIBUTE_KEYS = frozenset(
    {
        "duration_ms",
        "timeout_seconds",
        "artifact_count",
        "output_bytes",
        "frame_count",
        "width",
        "height",
        "fps",
        "resource_profile",
        "queue_wait_ms",
        "queue_depth",
        "planned_backend",
        "actual_backend_status",
        "device_selection_status",
        "execution_mode",
        "failure_code",
        "progress_percent",
        "progress_stage",
        "resolution_status",
        "readiness_status",
        "inspection_level",
        "frame_decode_status",
        "decoded_frame_count",
    }
)
_PROGRESS_STAGES = frozenset(
    {
        "queued",
        "execution_started",
        "loading_model",
        "loading_components",
        "sampling",
        "denoising",
        "decoding",
        "encoding",
        "output_transcoding",
        "inspecting_output",
        "registering_asset",
        "completed",
        "failed",
        "cancelled",
        "other",
    }
)


@dataclass(frozen=True, slots=True)
class VideoRuntimeEvent:
    """Immutable lifecycle event; prompts, paths and media are excluded."""

    event_id: str
    occurred_at: str
    request_id: str
    runtime_id: str
    model_id: str
    component: str
    event_name: str
    outcome: str
    reason_code: str | None = None
    duration_ms: float | None = None
    attributes: Mapping[str, str | int | float | bool | None] | None = None
    driver_id: str | None = None

    def __post_init__(self) -> None:
        tokens = (
            self.event_id,
            self.occurred_at,
            self.request_id,
            self.runtime_id,
            self.model_id,
            self.component,
            self.event_name,
            self.outcome,
        )
        if any(
            not isinstance(value, str) or not value or len(value) > 256
            for value in tokens
        ):
            raise ValueError("video_observability_identity_invalid")
        if self.driver_id is not None and (
            not isinstance(self.driver_id, str)
            or not _DRIVER_ID.fullmatch(self.driver_id)
        ):
            raise ValueError("video_observability_driver_id_invalid")
        if self.component not in _COMPONENTS or self.event_name not in _EVENT_NAMES:
            raise ValueError("video_observability_event_invalid")
        if self.outcome not in _OUTCOMES:
            raise ValueError("video_observability_outcome_invalid")
        if self.reason_code is not None and (
            not isinstance(self.reason_code, str)
            or not self.reason_code.isascii()
            or len(self.reason_code) > 128
            or not self.reason_code.replace("_", "").isalnum()
        ):
            raise ValueError("video_observability_reason_invalid")
        if self.duration_ms is not None and (
            isinstance(self.duration_ms, bool)
            or not isinstance(self.duration_ms, (int, float))
            or not math.isfinite(float(self.duration_ms))
            or self.duration_ms < 0
        ):
            raise ValueError("video_observability_duration_invalid")
        attributes = dict(self.attributes or {})
        if len(attributes) > 16 or any(
            key not in _ATTRIBUTE_KEYS
            or type(value) not in (str, int, float, bool, type(None))
            or (isinstance(value, str) and len(value) > 256)
            or (isinstance(value, float) and not math.isfinite(value))
            for key, value in attributes.items()
        ):
            raise ValueError("video_observability_attributes_invalid")
        encoded = json.dumps(
            attributes, allow_nan=False, separators=(",", ":"), sort_keys=True
        ).encode()
        if len(encoded) > 4096:
            raise ValueError("video_observability_attributes_too_large")
        if self.event_name == "driver_dispatched" and (
            self.component != "execution_registry"
            or self.outcome != "started"
            or self.reason_code is not None
            or self.driver_id is None
            or set(attributes)
            != {"timeout_seconds", "artifact_count", "execution_mode"}
            or type(attributes.get("timeout_seconds")) is not int
            or not 1 <= attributes["timeout_seconds"] <= 6 * 60 * 60
            or type(attributes.get("artifact_count")) is not int
            or attributes["artifact_count"] < 1
            or not isinstance(attributes.get("execution_mode"), str)
            or not attributes["execution_mode"]
        ):
            raise ValueError("video_observability_dispatch_invalid")
        if self.event_name == "driver_completed" and (
            self.component != "execution_registry"
            or self.outcome != "succeeded"
            or self.reason_code is not None
            or self.driver_id is None
            or self.duration_ms is None
            or set(attributes)
            != {"output_bytes", "frame_count", "width", "height", "fps"}
            or type(attributes.get("output_bytes")) is not int
            or attributes["output_bytes"] < 16
            or type(attributes.get("frame_count")) is not int
            or attributes["frame_count"] < 1
            or type(attributes.get("width")) is not int
            or attributes["width"] < 1
            or type(attributes.get("height")) is not int
            or attributes["height"] < 1
            or type(attributes.get("fps")) not in (int, float)
            or not math.isfinite(float(attributes["fps"]))
            or not 0 < attributes["fps"] <= 240
        ):
            raise ValueError("video_observability_completion_invalid")
        if self.event_name == "driver_failed" and (
            self.component != "execution_registry"
            or self.outcome != "failed"
            or self.reason_code is None
            or self.duration_ms is None
            or bool(attributes)
        ):
            raise ValueError("video_observability_failure_invalid")
        if self.event_name == "driver_cancelled" and (
            self.component != "execution_registry"
            or self.outcome != "cancelled"
            or self.reason_code is not None
            or self.driver_id is None
            or self.duration_ms is None
            or bool(attributes)
        ):
            raise ValueError("video_observability_cancellation_invalid")
        if self.event_name == "driver_progress" and (
            self.component != "driver"
            or self.outcome != "progress"
            or self.driver_id is None
            or self.reason_code is not None
            or self.duration_ms is not None
            or set(attributes) != {"progress_percent", "progress_stage"}
            or type(attributes.get("progress_percent")) is not int
            or not 0 <= attributes["progress_percent"] <= 100
            or not isinstance(attributes.get("progress_stage"), str)
            or attributes["progress_stage"] not in _PROGRESS_STAGES
        ):
            raise ValueError("video_observability_progress_invalid")
        if self.event_name in {"driver_model_resolved", "driver_runtime_resolved"} and (
            self.component != "driver"
            or self.outcome != "succeeded"
            or self.driver_id is None
            or self.duration_ms is None
            or set(attributes) != {"resolution_status"}
            or attributes.get("resolution_status") not in {"ready", "blocked"}
            or (
                attributes["resolution_status"] == "ready"
                and self.reason_code is not None
            )
            or (
                attributes["resolution_status"] == "blocked"
                and self.reason_code is None
            )
        ):
            raise ValueError("video_observability_resolution_invalid")
        if self.event_name == "driver_readiness_resolved" and (
            self.component != "driver"
            or self.driver_id is None
            or self.duration_ms is None
            or set(attributes) != {"readiness_status"}
            or attributes.get("readiness_status") not in {"ready", "blocked"}
            or (
                attributes["readiness_status"] == "ready"
                and (self.outcome != "succeeded" or self.reason_code is not None)
            )
            or (
                attributes["readiness_status"] == "blocked"
                and (
                    self.outcome not in {"succeeded", "failed"}
                    or self.reason_code is None
                )
            )
        ):
            raise ValueError("video_observability_readiness_invalid")
        if self.event_name == "driver_output_inspected" and (
            self.component != "driver"
            or self.outcome != "succeeded"
            or self.driver_id is None
            or self.reason_code is not None
            or self.duration_ms is not None
            or attributes.get("inspection_level")
            not in {"decoded_frames", "container_and_timing"}
            or attributes.get("frame_decode_status")
            not in {"complete", "unavailable_no_approved_video_decoder"}
            or (
                attributes["inspection_level"] == "decoded_frames"
                and (
                    set(attributes)
                    != {
                        "inspection_level",
                        "frame_decode_status",
                        "decoded_frame_count",
                    }
                    or attributes["frame_decode_status"] != "complete"
                    or type(attributes.get("decoded_frame_count")) is not int
                    or attributes["decoded_frame_count"] < 1
                )
            )
            or (
                attributes["inspection_level"] == "container_and_timing"
                and (
                    set(attributes) != {"inspection_level", "frame_decode_status"}
                    or attributes["frame_decode_status"]
                    != "unavailable_no_approved_video_decoder"
                )
            )
        ):
            raise ValueError("video_observability_inspection_invalid")
        if self.event_name in {
            "video_asset_published",
            "video_asset_publication_rolled_back",
            "video_asset_publication_failed",
        } and (
            self.component != "asset_manager"
            or self.driver_id is None
            or set(attributes) != {"output_bytes"}
            or type(attributes.get("output_bytes")) is not int
            or attributes["output_bytes"] < 16
            or (
                self.event_name == "video_asset_published"
                and (self.outcome != "succeeded" or self.reason_code is not None)
            )
            or (
                self.event_name == "video_asset_publication_rolled_back"
                and (
                    self.outcome not in {"cancelled", "failed"}
                    or self.reason_code is None
                )
            )
            or (
                self.event_name == "video_asset_publication_failed"
                and (self.outcome != "failed" or self.reason_code is None)
            )
        ):
            raise ValueError(
                "video_observability_asset_failure_invalid"
                if self.event_name == "video_asset_publication_failed"
                else "video_observability_asset_lifecycle_invalid"
            )
        if self.event_name == "driver_output_finalized" and (
            self.component != "driver"
            or self.driver_id is None
            or self.duration_ms is None
            or self.outcome not in {"succeeded", "failed"}
            or (
                self.outcome == "succeeded"
                and (
                    self.reason_code is not None
                    or set(attributes)
                    != {"output_bytes", "frame_count", "width", "height", "fps"}
                    or type(attributes.get("output_bytes")) is not int
                    or attributes["output_bytes"] < 16
                    or type(attributes.get("frame_count")) is not int
                    or attributes["frame_count"] < 1
                    or type(attributes.get("width")) is not int
                    or attributes["width"] < 1
                    or type(attributes.get("height")) is not int
                    or attributes["height"] < 1
                    or type(attributes.get("fps")) not in (int, float)
                    or not math.isfinite(float(attributes["fps"]))
                    or not 0 < attributes["fps"] <= 240
                )
            )
            or (
                self.outcome == "failed"
                and (self.reason_code is None or bool(attributes))
            )
        ):
            raise ValueError("video_observability_finalization_invalid")
        if self.event_name == "video_asset_publication_failed" and (
            self.reason_code is None
            or type(attributes.get("output_bytes")) is not int
            or attributes["output_bytes"] < 16
        ):
            raise ValueError("video_observability_asset_failure_invalid")
        object.__setattr__(self, "attributes", MappingProxyType(attributes))


class VideoRuntimeEventObserver(Protocol):
    """Synchronous sink; implementations must not block inference execution."""

    def record(self, event: VideoRuntimeEvent) -> None: ...


class BoundedVideoRuntimeEventRecorder:
    """Thread-safe in-memory ring buffer; events are intentionally not persisted."""

    def __init__(self, capacity: int = 1024) -> None:
        if type(capacity) is not int or not 1 <= capacity <= 10_000:
            raise ValueError("video_observability_capacity_invalid")
        self._events: deque[VideoRuntimeEvent] = deque(maxlen=capacity)
        self._capacity = capacity
        self._dropped = 0
        self._lock = threading.RLock()

    def record(self, event: VideoRuntimeEvent) -> None:
        if not isinstance(event, VideoRuntimeEvent):
            raise TypeError("video_observability_event_type_invalid")
        with self._lock:
            if len(self._events) == self._capacity:
                self._dropped += 1
            self._events.append(event)

    def snapshot(self, request_id: str | None = None) -> tuple[VideoRuntimeEvent, ...]:
        with self._lock:
            events = tuple(self._events)
        if request_id is None:
            return events
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("video_observability_request_id_invalid")
        return tuple(event for event in events if event.request_id == request_id)

    @property
    def dropped_count(self) -> int:
        with self._lock:
            return self._dropped


def normalize_video_progress_stage(stage: object) -> str:
    """Map Driver stage labels to a bounded, privacy-safe vocabulary."""
    return stage if isinstance(stage, str) and stage in _PROGRESS_STAGES else "other"


def emit_video_runtime_event(
    observer: VideoRuntimeEventObserver | None,
    *,
    request_id: str,
    runtime_id: str,
    model_id: str,
    event_name: str,
    outcome: str,
    reason_code: str | None = None,
    duration_ms: float | None = None,
    attributes: Mapping[str, str | int | float | bool | None] | None = None,
    driver_id: str | None = None,
    component: str = "execution_registry",
) -> bool:
    """Best-effort event delivery; telemetry failure never changes inference outcome."""
    if observer is None:
        return False
    try:
        event = VideoRuntimeEvent(
            event_id=uuid.uuid4().hex,
            occurred_at=datetime.now(UTC).isoformat(timespec="milliseconds"),
            request_id=request_id,
            runtime_id=runtime_id,
            model_id=model_id,
            component=component,
            event_name=event_name,
            outcome=outcome,
            reason_code=reason_code,
            duration_ms=duration_ms,
            attributes=attributes,
            driver_id=driver_id,
        )
        observer.record(event)
    except Exception:  # noqa: BLE001 - telemetry failures must never affect inference
        return False
    return True
