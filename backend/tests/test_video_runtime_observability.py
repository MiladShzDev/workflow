from __future__ import annotations

import unittest
from dataclasses import replace

from agent.inference.video_runtime_observability import (
    BoundedVideoRuntimeEventRecorder,
    VideoRuntimeEvent,
    emit_video_runtime_event,
)


def event(request_id="request-1", event_id="event-1"):
    return VideoRuntimeEvent(
        event_id,
        "2026-12-10T12:00:00.000Z",
        request_id,
        "engine-a",
        "publisher/model",
        "execution_registry",
        "driver_dispatched",
        "started",
        attributes={
            "timeout_seconds": 300,
            "artifact_count": 3,
            "execution_mode": "local",
        },
        driver_id="engine-a-driver",
    )


class VideoRuntimeObservabilityTests(unittest.TestCase):
    def test_readiness_event_requires_bounded_ready_or_blocked_projection(self):
        ready = replace(
            event(),
            component="driver",
            event_name="driver_readiness_resolved",
            outcome="succeeded",
            duration_ms=1.5,
            attributes={"readiness_status": "ready"},
        )
        self.assertEqual(ready.attributes["readiness_status"], "ready")
        blocked = replace(
            ready,
            outcome="failed",
            reason_code="VIDEO_DRIVER_READINESS_FAILED",
            attributes={"readiness_status": "blocked"},
        )
        self.assertEqual(blocked.attributes["readiness_status"], "blocked")
        with self.assertRaisesRegex(ValueError, "readiness_invalid"):
            replace(ready, reason_code="UNEXPECTED_REASON")
        with self.assertRaisesRegex(ValueError, "readiness_invalid"):
            replace(ready, attributes={"readiness_status": "unknown"})
        with self.assertRaisesRegex(ValueError, "readiness_invalid"):
            replace(blocked, reason_code=None)
        with self.assertRaisesRegex(ValueError, "readiness_invalid"):
            replace(ready, duration_ms=None)

    def test_recorder_is_bounded_and_counts_evictions(self):
        recorder = BoundedVideoRuntimeEventRecorder(capacity=2)
        recorder.record(event(event_id="one"))
        recorder.record(event(event_id="two"))
        recorder.record(event(event_id="three"))
        self.assertEqual(
            [item.event_id for item in recorder.snapshot()], ["two", "three"]
        )
        self.assertEqual(recorder.dropped_count, 1)

    def test_snapshot_filters_by_request_id(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        recorder.record(event("request-1", "one"))
        recorder.record(event("request-2", "two"))
        self.assertEqual(
            [item.event_id for item in recorder.snapshot("request-1")], ["one"]
        )

    def test_sensitive_or_unregistered_attributes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "attributes_invalid"):
            replace(event(), attributes={"prompt": "private text"})

    def test_event_attributes_are_immutable(self):
        with self.assertRaises(TypeError):
            event().attributes["frame_count"] = 33

    def test_driver_identity_is_preserved_as_a_bounded_event_field(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        self.assertTrue(
            emit_video_runtime_event(
                recorder,
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                event_name="driver_dispatched",
                outcome="started",
                driver_id="wan-family-driver",
                attributes={
                    "timeout_seconds": 300,
                    "artifact_count": 2,
                    "execution_mode": "local",
                },
            )
        )
        self.assertEqual(recorder.snapshot()[0].driver_id, "wan-family-driver")
        with self.assertRaisesRegex(ValueError, "driver_id_invalid"):
            replace(event(), driver_id="invalid driver id")

    def test_event_delivery_is_best_effort(self):
        class BrokenSink:
            def record(self, item):
                raise RuntimeError("sink unavailable")

        self.assertFalse(
            emit_video_runtime_event(
                BrokenSink(),
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                event_name="driver_failed",
                outcome="failed",
                reason_code="EXECUTION_FAILED",
                duration_ms=1.0,
            )
        )
        self.assertFalse(
            emit_video_runtime_event(
                None,
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                event_name="driver_failed",
                outcome="failed",
            )
        )

    def test_invalid_event_payload_is_dropped_without_escaping(self):
        recorder = BoundedVideoRuntimeEventRecorder()

        self.assertFalse(
            emit_video_runtime_event(
                recorder,
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                event_name="driver_failed",
                outcome="failed",
                attributes={"prompt": "must never be recorded"},
            )
        )
        self.assertEqual(recorder.snapshot(), ())

    def test_resolution_events_require_a_bounded_driver_projection(self):
        for event_name in ("driver_model_resolved", "driver_runtime_resolved"):
            with self.subTest(event_name=event_name):
                ready = replace(
                    event(),
                    event_name=event_name,
                    outcome="succeeded",
                    component="driver",
                    duration_ms=1.5,
                    attributes={"resolution_status": "ready"},
                )
                self.assertEqual(ready.driver_id, "engine-a-driver")

                blocked = replace(
                    ready,
                    reason_code="VIDEO_RUNTIME_NOT_READY",
                    attributes={"resolution_status": "blocked"},
                )
                self.assertEqual(blocked.reason_code, "VIDEO_RUNTIME_NOT_READY")

                invalid_changes = (
                    {"driver_id": None},
                    {"duration_ms": None},
                    {"reason_code": "VIDEO_RUNTIME_NOT_READY"},
                    {
                        "reason_code": None,
                        "attributes": {"resolution_status": "blocked"},
                    },
                    {
                        "attributes": {
                            "resolution_status": "ready",
                            "queue_depth": 1,
                        }
                    },
                )
                for changes in invalid_changes:
                    with (
                        self.subTest(changes=changes),
                        self.assertRaisesRegex(ValueError, "resolution_invalid"),
                    ):
                        replace(ready, **changes)

    def test_inspection_event_rejects_claimed_decode_without_frame_evidence(self):
        with self.assertRaisesRegex(ValueError, "inspection_invalid"):
            replace(
                event(),
                event_name="driver_output_inspected",
                outcome="succeeded",
                component="driver",
                attributes={
                    "inspection_level": "decoded_frames",
                    "frame_decode_status": "complete",
                },
            )

    def test_metadata_only_mp4_inspection_is_explicitly_not_decoded(self):
        recorder = BoundedVideoRuntimeEventRecorder()
        self.assertTrue(
            emit_video_runtime_event(
                recorder,
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                driver_id="engine-a-driver",
                component="driver",
                event_name="driver_output_inspected",
                outcome="succeeded",
                attributes={
                    "inspection_level": "container_and_timing",
                    "frame_decode_status": "unavailable_no_approved_video_decoder",
                },
            )
        )
        self.assertIsNone(recorder.snapshot()[0].attributes.get("decoded_frame_count"))

    def test_inspection_event_requires_exact_driver_projection(self):
        decoded = replace(
            event(),
            event_name="driver_output_inspected",
            outcome="succeeded",
            component="driver",
            attributes={
                "inspection_level": "decoded_frames",
                "frame_decode_status": "complete",
                "decoded_frame_count": 12,
            },
        )
        self.assertEqual(decoded.attributes["decoded_frame_count"], 12)

        invalid_changes = (
            {"driver_id": None},
            {"reason_code": "INSPECTION_FAILED"},
            {"duration_ms": 1.0},
            {
                "attributes": {
                    **decoded.attributes,
                    "output_bytes": 1024,
                }
            },
            {
                "attributes": {
                    "inspection_level": "decoded_frames",
                    "frame_decode_status": "complete",
                    "decoded_frame_count": True,
                }
            },
        )
        for changes in invalid_changes:
            with (
                self.subTest(changes=changes),
                self.assertRaisesRegex(ValueError, "inspection_invalid"),
            ):
                replace(decoded, **changes)

    def test_metadata_only_inspection_rejects_decoded_frame_claims(self):
        metadata_only = replace(
            event(),
            event_name="driver_output_inspected",
            outcome="succeeded",
            component="driver",
            attributes={
                "inspection_level": "container_and_timing",
                "frame_decode_status": "unavailable_no_approved_video_decoder",
            },
        )
        with self.assertRaisesRegex(ValueError, "inspection_invalid"):
            replace(
                metadata_only,
                attributes={
                    **metadata_only.attributes,
                    "decoded_frame_count": 1,
                },
            )

    def test_asset_lifecycle_events_require_asset_manager_component(self):
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(
                event(),
                event_name="video_asset_published",
                outcome="succeeded",
                component="driver",
            )

    def test_asset_lifecycle_events_require_complete_projection(self):
        published = replace(
            event(),
            event_name="video_asset_published",
            outcome="succeeded",
            component="asset_manager",
            driver_id="engine-a-driver",
            attributes={"output_bytes": 16},
        )
        self.assertEqual(published.attributes["output_bytes"], 16)

        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(published, reason_code="UNEXPECTED_REASON")
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(
                published,
                attributes={"output_bytes": 16, "artifact_count": 1},
            )
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(published, driver_id=None)

        rolled_back = replace(
            event(),
            event_name="video_asset_publication_rolled_back",
            outcome="cancelled",
            component="asset_manager",
            driver_id="engine-a-driver",
            reason_code="CLIENT_DELIVERY_UNAVAILABLE",
            attributes={"output_bytes": 16},
        )
        self.assertEqual(rolled_back.reason_code, "CLIENT_DELIVERY_UNAVAILABLE")
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(rolled_back, reason_code=None)
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(rolled_back, attributes={"output_bytes": 16, "width": 640})
        with self.assertRaisesRegex(ValueError, "asset_lifecycle_invalid"):
            replace(rolled_back, outcome="succeeded")

    def test_driver_output_finalization_success_requires_exact_correlated_projection(
        self,
    ):
        recorder = BoundedVideoRuntimeEventRecorder()
        valid_attributes = {
            "output_bytes": 16,
            "frame_count": 12,
            "width": 640,
            "height": 360,
            "fps": 24.0,
        }
        self.assertTrue(
            emit_video_runtime_event(
                recorder,
                request_id="request-1",
                runtime_id="engine-a",
                model_id="publisher/model",
                driver_id="engine-a-driver",
                component="driver",
                event_name="driver_output_finalized",
                outcome="succeeded",
                duration_ms=2.5,
                attributes=valid_attributes,
            )
        )
        accepted = replace(
            event(),
            component="driver",
            event_name="driver_output_finalized",
            outcome="succeeded",
            duration_ms=2.5,
            attributes=valid_attributes,
        )
        self.assertEqual(accepted.driver_id, "engine-a-driver")
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(accepted, driver_id=None)
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(accepted, duration_ms=None)
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(accepted, reason_code="UNEXPECTED_REASON")
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(accepted, attributes={**valid_attributes, "queue_depth": 1})
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(
                accepted,
                attributes={
                    key: value
                    for key, value in valid_attributes.items()
                    if key != "fps"
                },
            )
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(
                event(),
                event_name="driver_output_finalized",
                outcome="succeeded",
                component="driver",
                driver_id="engine-a-driver",
                duration_ms=2.5,
                attributes={"output_bytes": 16},
            )

    def test_driver_output_finalization_failure_requires_correlated_stable_reason_only(
        self,
    ):
        failed = replace(
            event(),
            event_name="driver_output_finalized",
            outcome="failed",
            component="driver",
            driver_id="engine-a-driver",
            duration_ms=1.0,
            reason_code="EXECUTION_FAILED",
            attributes={},
        )
        self.assertEqual(failed.outcome, "failed")
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, reason_code=None)
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, attributes={"output_bytes": 16})
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, driver_id=None)
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, duration_ms=None)

    def test_asset_publication_failure_requires_reason_and_output_size(self):
        with self.assertRaisesRegex(ValueError, "asset_failure_invalid"):
            replace(
                event(),
                event_name="video_asset_publication_failed",
                outcome="failed",
                component="asset_manager",
                driver_id="engine-a-driver",
                attributes={"output_bytes": 16},
            )
        with self.assertRaisesRegex(ValueError, "asset_failure_invalid"):
            replace(
                event(),
                event_name="video_asset_publication_failed",
                outcome="failed",
                component="asset_manager",
                driver_id="engine-a-driver",
                reason_code="ASSET_REGISTRATION_FAILED",
                attributes={},
            )
        accepted = replace(
            event(),
            event_name="video_asset_publication_failed",
            outcome="failed",
            component="asset_manager",
            driver_id="engine-a-driver",
            reason_code="ASSET_REGISTRATION_FAILED",
            attributes={"output_bytes": 16},
        )
        self.assertEqual(accepted.reason_code, "ASSET_REGISTRATION_FAILED")

    def test_execution_lifecycle_events_require_exact_dispatch_projection(self):
        dispatched = event()
        self.assertEqual(dispatched.driver_id, "engine-a-driver")
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(dispatched, component="driver")
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(dispatched, outcome="succeeded")
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(dispatched, reason_code="UNEXPECTED_REASON")
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(dispatched, driver_id=None)
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(
                dispatched,
                attributes={
                    "timeout_seconds": 300,
                    "artifact_count": 3,
                    "execution_mode": "local",
                    "output_bytes": 64,
                },
            )
        with self.assertRaisesRegex(ValueError, "dispatch_invalid"):
            replace(
                dispatched,
                attributes={
                    "timeout_seconds": True,
                    "artifact_count": 3,
                    "execution_mode": "local",
                },
            )

    def test_execution_completion_requires_complete_bounded_output_projection(self):
        completed = replace(
            event(),
            event_name="driver_completed",
            outcome="succeeded",
            duration_ms=125.5,
            attributes={
                "output_bytes": 128,
                "frame_count": 24,
                "width": 640,
                "height": 360,
                "fps": 24.0,
            },
        )
        self.assertEqual(completed.outcome, "succeeded")
        with self.assertRaisesRegex(ValueError, "completion_invalid"):
            replace(completed, component="driver")
        with self.assertRaisesRegex(ValueError, "completion_invalid"):
            replace(completed, reason_code="UNEXPECTED_REASON")
        with self.assertRaisesRegex(ValueError, "completion_invalid"):
            replace(completed, driver_id=None)
        with self.assertRaisesRegex(ValueError, "completion_invalid"):
            replace(completed, attributes={"output_bytes": 128})
        with self.assertRaisesRegex(ValueError, "attributes_invalid"):
            replace(
                completed,
                attributes={
                    "output_bytes": 128,
                    "frame_count": 24,
                    "width": 640,
                    "height": 360,
                    "fps": float("nan"),
                },
            )

    def test_execution_failure_requires_stable_reason_and_empty_projection(self):
        failed = replace(
            event(),
            event_name="driver_failed",
            outcome="failed",
            reason_code="EXECUTION_FAILED",
            duration_ms=42.0,
            attributes={},
            driver_id=None,
        )
        self.assertEqual(failed.reason_code, "EXECUTION_FAILED")
        self.assertIsNone(failed.driver_id)
        with self.assertRaisesRegex(ValueError, "failure_invalid"):
            replace(failed, reason_code=None)
        with self.assertRaisesRegex(ValueError, "failure_invalid"):
            replace(failed, attributes={"failure_code": "EXECUTION_FAILED"})
        with self.assertRaisesRegex(ValueError, "failure_invalid"):
            replace(failed, outcome="cancelled")

    def test_execution_cancellation_requires_driver_identity_and_empty_projection(self):
        cancelled = replace(
            event(),
            event_name="driver_cancelled",
            outcome="cancelled",
            duration_ms=12.0,
            attributes={},
        )
        self.assertEqual(cancelled.outcome, "cancelled")
        with self.assertRaisesRegex(ValueError, "cancellation_invalid"):
            replace(cancelled, reason_code="CANCELLED")
        with self.assertRaisesRegex(ValueError, "cancellation_invalid"):
            replace(cancelled, driver_id=None)
        with self.assertRaisesRegex(ValueError, "cancellation_invalid"):
            replace(cancelled, attributes={"duration_ms": 12})

    def test_progress_events_require_exact_driver_projection(self):
        progress = replace(
            event(),
            event_name="driver_progress",
            outcome="progress",
            component="driver",
            attributes={
                "progress_percent": 50,
                "progress_stage": "sampling",
            },
        )
        self.assertEqual(progress.attributes["progress_percent"], 50)

        invalid_changes = (
            {"driver_id": None},
            {"reason_code": "UNEXPECTED_REASON"},
            {"duration_ms": 1.0},
            {
                "attributes": {
                    **progress.attributes,
                    "queue_depth": 1,
                }
            },
            {"attributes": {"progress_percent": 50}},
            {
                "attributes": {
                    "progress_percent": 101,
                    "progress_stage": "sampling",
                }
            },
        )
        for changes in invalid_changes:
            with (
                self.subTest(changes=changes),
                self.assertRaisesRegex(ValueError, "progress_invalid"),
            ):
                replace(progress, **changes)

    def test_invalid_identity_and_capacity_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "identity_invalid"):
            replace(event(), event_id="")
        with self.assertRaisesRegex(ValueError, "capacity_invalid"):
            BoundedVideoRuntimeEventRecorder(capacity=0)


if __name__ == "__main__":
    unittest.main()
