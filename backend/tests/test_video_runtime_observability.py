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
        attributes={"artifact_count": 3, "execution_mode": "local"},
    )


class VideoRuntimeObservabilityTests(unittest.TestCase):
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
        recorder = BoundedVideoRuntimeEventRecorder()
        self.assertTrue(
            emit_video_runtime_event(
                recorder,
                request_id="resolve:publisher/model",
                runtime_id="engine-a",
                model_id="publisher/model",
                driver_id="engine-a-driver",
                component="driver",
                event_name="driver_model_resolved",
                outcome="succeeded",
                attributes={"resolution_status": "ready"},
            )
        )
        with self.assertRaisesRegex(ValueError, "resolution_invalid"):
            replace(
                event(),
                event_name="driver_runtime_resolved",
                outcome="succeeded",
                component="driver",
                attributes={},
            )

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

    def test_driver_output_finalization_success_requires_complete_projection(self):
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
                attributes=valid_attributes,
            )
        )
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(
                event(),
                event_name="driver_output_finalized",
                outcome="succeeded",
                component="driver",
                driver_id="engine-a-driver",
                attributes={"output_bytes": 16},
            )

    def test_driver_output_finalization_failure_requires_stable_reason_only(self):
        failed = replace(
            event(),
            event_name="driver_output_finalized",
            outcome="failed",
            component="driver",
            driver_id="engine-a-driver",
            reason_code="EXECUTION_FAILED",
            attributes={},
        )
        self.assertEqual(failed.outcome, "failed")
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, reason_code=None)
        with self.assertRaisesRegex(ValueError, "finalization_invalid"):
            replace(failed, attributes={"output_bytes": 16})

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

    def test_progress_events_reject_unmeasured_or_unbounded_percentages(self):
        with self.assertRaisesRegex(ValueError, "progress_invalid"):
            replace(
                event(),
                event_name="driver_progress",
                outcome="progress",
                component="driver",
                attributes={
                    "progress_percent": 101,
                    "progress_stage": "sampling",
                },
            )

    def test_invalid_identity_and_capacity_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "identity_invalid"):
            replace(event(), event_id="")
        with self.assertRaisesRegex(ValueError, "capacity_invalid"):
            BoundedVideoRuntimeEventRecorder(capacity=0)


if __name__ == "__main__":
    unittest.main()
