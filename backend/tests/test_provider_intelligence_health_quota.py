import unittest
from datetime import datetime, timedelta, timezone

from agent.providers.health import ProviderFailureKind, ProviderHealthState, ProviderHealthTracker
from agent.providers.intelligence import (
    CapabilityEvidence,
    CapabilityProfileBuilder,
    EvidenceSource,
    ProviderCapabilityRegistry,
)
from agent.providers.quota import ProviderQuotaTracker


class ProviderCapabilityIntelligenceTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def evidence(self, capability, source, **kwargs):
        return CapabilityEvidence(
            provider_id="p1", capability=capability, source=source,
            confidence=kwargs.get("confidence", 1.0),
            observed_at=self.NOW, evidence_id=f"{capability}-{source}",
            success=kwargs.get("success"), latency_ms=kwargs.get("latency"),
            modality=kwargs.get("modality"),
        )

    def test_profile_is_built_from_evidence_not_provider_name(self):
        profile = CapabilityProfileBuilder().build("p1", (
            self.evidence("coding", EvidenceSource.METADATA),
            self.evidence("coding", EvidenceSource.TASK_OUTCOME, success=True, latency=100),
            self.evidence("research", EvidenceSource.TASK_OUTCOME, success=False),
        ))
        self.assertIn("coding", profile.capabilities)
        self.assertNotIn("research", profile.capabilities)
        self.assertEqual(profile.provider_id, "p1")
        self.assertEqual(profile.latency_p50_ms, 100)

    def test_profile_tracks_modalities_and_reliability(self):
        profile = CapabilityProfileBuilder().build("p1", (
            self.evidence("multimodal", EvidenceSource.PROBE, success=True, modality="image"),
            self.evidence("multimodal", EvidenceSource.VERIFICATION, success=True, modality="text"),
            self.evidence("multimodal", EvidenceSource.TASK_OUTCOME, success=False),
        ))
        self.assertEqual(profile.modalities, ("image", "text"))
        self.assertGreater(profile.reliability, 0.0)
        self.assertLess(profile.reliability, 1.0)

    def test_profile_rejects_mixed_provider_evidence(self):
        foreign = CapabilityEvidence(
            provider_id="p2", capability="coding", source=EvidenceSource.PROBE,
            confidence=1.0, observed_at=self.NOW, evidence_id="foreign",
        )
        with self.assertRaises(ValueError):
            CapabilityProfileBuilder().build("p1", (foreign,))

    def test_capability_registry_rebuilds_profile_from_bounded_evidence(self):
        registry = ProviderCapabilityRegistry(max_evidence_per_provider=2)
        registry.record(self.evidence("coding", EvidenceSource.PROBE, success=True))
        registry.record(self.evidence("research", EvidenceSource.PROBE, success=True))
        registry.record(
            CapabilityEvidence(
                provider_id="p1",
                capability="debugging",
                source=EvidenceSource.TASK_OUTCOME,
                confidence=1.0,
                observed_at=self.NOW,
                evidence_id="debugging-latest",
                success=True,
            )
        )
        self.assertEqual(len(registry.evidence_for("p1")), 2)
        profile = registry.profile_for("p1")
        self.assertEqual(profile.capabilities, ("debugging", "research"))

    def test_capability_registry_rejects_duplicate_evidence(self):
        registry = ProviderCapabilityRegistry()
        evidence = self.evidence("coding", EvidenceSource.PROBE)
        registry.record(evidence)
        with self.assertRaises(ValueError):
            registry.record(evidence)

    def test_evidence_rejects_naive_timestamp_and_invalid_confidence(self):
        with self.assertRaises(ValueError):
            self.evidence("coding", EvidenceSource.PROBE, confidence=1.1)
        with self.assertRaises(ValueError):
            CapabilityEvidence(
                provider_id="p1", capability="coding", source=EvidenceSource.PROBE,
                confidence=1.0, observed_at=datetime(2026, 9, 18, 12, 0), evidence_id="naive",
            )


class ProviderHealthLifecycleTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def test_rate_limit_excludes_provider_until_cooldown(self):
        tracker = ProviderHealthTracker(default_cooldown_seconds=60)
        record = tracker.record_failure("p1", ProviderFailureKind.RATE_LIMIT, now=self.NOW)
        self.assertEqual(record.state, ProviderHealthState.RATE_LIMITED)
        self.assertFalse(tracker.available_for_routing("p1", now=self.NOW + timedelta(seconds=59)))
        self.assertFalse(tracker.available_for_routing("p1", now=self.NOW + timedelta(seconds=60)))

    def test_cooldown_requires_probe_before_reentry(self):
        tracker = ProviderHealthTracker(default_cooldown_seconds=60)
        tracker.record_failure("p1", ProviderFailureKind.QUOTA, now=self.NOW)
        status = tracker.status("p1", now=self.NOW + timedelta(seconds=61))
        self.assertEqual(status.state, ProviderHealthState.COOLDOWN)
        self.assertTrue(status.probe_required)
        self.assertFalse(tracker.available_for_routing("p1", now=self.NOW + timedelta(seconds=61)))
        with self.assertRaises(ValueError):
            tracker.record_success("p1", now=self.NOW + timedelta(seconds=61))

    def test_successful_probe_reenters_active(self):
        tracker = ProviderHealthTracker(default_cooldown_seconds=60)
        tracker.record_failure("p1", ProviderFailureKind.RATE_LIMIT, now=self.NOW)
        record = tracker.record_probe("p1", success=True, now=self.NOW + timedelta(seconds=61))
        self.assertEqual(record.state, ProviderHealthState.ACTIVE)
        self.assertTrue(tracker.available_for_routing("p1", now=self.NOW + timedelta(seconds=61)))

    def test_failed_probe_keeps_provider_out_of_routing(self):
        tracker = ProviderHealthTracker(default_cooldown_seconds=60)
        tracker.record_failure("p1", ProviderFailureKind.RATE_LIMIT, now=self.NOW)
        record = tracker.record_probe("p1", success=False, now=self.NOW + timedelta(seconds=61))
        self.assertEqual(record.state, ProviderHealthState.COOLDOWN)
        self.assertFalse(tracker.available_for_routing("p1", now=self.NOW + timedelta(seconds=61)))

    def test_failure_classes_have_distinct_lifecycle_states(self):
        tracker = ProviderHealthTracker()
        self.assertEqual(tracker.record_failure("quota", ProviderFailureKind.QUOTA, now=self.NOW).state, ProviderHealthState.RATE_LIMITED)
        self.assertEqual(tracker.record_failure("auth", ProviderFailureKind.AUTHENTICATION, now=self.NOW).state, ProviderHealthState.AUTH_REQUIRED)
        self.assertEqual(tracker.record_failure("network", ProviderFailureKind.NETWORK, now=self.NOW).state, ProviderHealthState.DEGRADED)
        self.assertEqual(tracker.record_failure("bad", ProviderFailureKind.INVALID_REQUEST, now=self.NOW).state, ProviderHealthState.DEGRADED)

    def test_disabled_and_unavailable_are_not_routable(self):
        tracker = ProviderHealthTracker()
        tracker.mark_disabled("disabled", now=self.NOW)
        tracker.mark_unavailable("offline", now=self.NOW)
        self.assertFalse(tracker.available_for_routing("disabled", now=self.NOW))
        self.assertFalse(tracker.available_for_routing("offline", now=self.NOW))

    def test_authentication_recovery_is_explicit(self):
        tracker = ProviderHealthTracker()
        tracker.record_failure("p1", ProviderFailureKind.AUTHENTICATION, now=self.NOW)
        with self.assertRaises(ValueError):
            tracker.record_success("p1", now=self.NOW)
        record = tracker.mark_authenticated("p1", now=self.NOW + timedelta(seconds=1))
        self.assertEqual(record.state, ProviderHealthState.ACTIVE)


class ProviderQuotaLifecycleTests(unittest.TestCase):
    NOW = datetime(2026, 9, 18, 12, 0, tzinfo=timezone.utc)

    def test_exhausted_quota_is_not_routable(self):
        tracker = ProviderQuotaTracker()
        record = tracker.update("p1", remaining=0, limit=100, reset_at=self.NOW + timedelta(minutes=5), now=self.NOW)
        self.assertTrue(record.exhausted)
        self.assertFalse(tracker.available_for_routing("p1", now=self.NOW))

    def test_quota_becomes_routable_after_reset(self):
        tracker = ProviderQuotaTracker()
        reset = self.NOW + timedelta(minutes=5)
        tracker.update("p1", remaining=0, limit=100, reset_at=reset, now=self.NOW)
        status = tracker.status("p1", now=reset)
        self.assertFalse(status.exhausted)
        self.assertTrue(tracker.available_for_routing("p1", now=reset))

    def test_quota_remaining_cannot_exceed_limit(self):
        tracker = ProviderQuotaTracker()
        with self.assertRaises(ValueError):
            tracker.update("p1", remaining=101, limit=100, now=self.NOW)

    def test_unknown_quota_is_not_treated_as_exhausted(self):
        tracker = ProviderQuotaTracker()
        self.assertTrue(tracker.available_for_routing("p1", now=self.NOW))


if __name__ == "__main__":
    unittest.main()
