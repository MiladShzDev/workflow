import unittest

from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry


def _observation(**overrides):
    value = {
        "schema_version": 1,
        "status": "complete",
        "application_id": "com.apple.TextEdit",
        "window_id": "window-1",
        "observed_at": "2026-11-05T10:00:00+00:00",
        "text": "must not be retained",
        "elements": [
            {
                "element_id": "element-1",
                "role": "AXButton",
                "label": "Save",
                "value": "",
                "enabled": True,
                "focused": False,
                "editable": True,
                "bounds": {"x": 10.0, "y": 20.0, "width": 300.0, "height": 40.0},
            }
        ],
    }
    value.update(overrides)
    return value


class ObservationSnapshotRegistryTests(unittest.TestCase):
    def test_register_and_resolve_snapshot_for_owning_request(self):
        registry = ObservationSnapshotRegistry()
        reference = registry.register(request_id="request-1", observation=_observation())
        snapshot = registry.get(reference, request_id="request-1")
        self.assertIsNotNone(snapshot)
        self.assertEqual(snapshot.application_id, "com.apple.TextEdit")
        self.assertEqual(snapshot.window_id, "window-1")
        self.assertEqual(snapshot.elements[0].element_id, "element-1")
        self.assertTrue(snapshot.elements[0].editable)
        self.assertEqual(snapshot.elements[0].bounds["width"], 300.0)
        self.assertFalse(hasattr(snapshot, "text"))

    def test_snapshot_is_not_visible_to_another_request(self):
        registry = ObservationSnapshotRegistry()
        reference = registry.register(request_id="request-1", observation=_observation())
        self.assertIsNone(registry.get(reference, request_id="request-2"))

    def test_exact_application_and_window_scope_are_enforced(self):
        registry = ObservationSnapshotRegistry()
        reference = registry.register(request_id="request-1", observation=_observation())
        self.assertIsNone(registry.get(reference, request_id="request-1", application_id="com.apple.finder"))
        self.assertIsNone(registry.get(reference, request_id="request-1", window_id="window-2"))

    def test_expired_snapshot_is_rejected(self):
        now = [100.0]
        registry = ObservationSnapshotRegistry(ttl_seconds=5, clock=lambda: now[0])
        reference = registry.register(request_id="request-1", observation=_observation())
        now[0] = 105.0
        self.assertIsNone(registry.get(reference, request_id="request-1"))

    def test_unsupported_schema_and_naive_timestamp_are_rejected(self):
        registry = ObservationSnapshotRegistry()
        with self.assertRaisesRegex(ValueError, "schema version"):
            registry.register(request_id="request-1", observation=_observation(schema_version=2))
        with self.assertRaisesRegex(ValueError, "timezone"):
            registry.register(
                request_id="request-1",
                observation=_observation(observed_at="2026-11-05T10:00:00"),
            )

    def test_non_success_observation_cannot_be_registered(self):
        registry = ObservationSnapshotRegistry()
        with self.assertRaisesRegex(ValueError, "complete or truncated"):
            registry.register(request_id="request-1", observation=_observation(status="unavailable"))

    def test_duplicate_element_identity_is_rejected(self):
        registry = ObservationSnapshotRegistry()
        element = _observation()["elements"][0]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            registry.register(
                request_id="request-1",
                observation=_observation(elements=[element, dict(element)]),
            )

    def test_invalid_element_flags_are_rejected(self):
        registry = ObservationSnapshotRegistry()
        element = dict(_observation()["elements"][0], enabled=1)
        with self.assertRaisesRegex(ValueError, "enabled flag"):
            registry.register(request_id="request-1", observation=_observation(elements=[element]))

    def test_invalid_geometry_and_editable_metadata_are_rejected(self):
        registry = ObservationSnapshotRegistry()
        element = dict(_observation()["elements"][0], bounds={"x": 1, "y": 2, "width": float("nan"), "height": 4})
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            registry.register(request_id="request-1", observation=_observation(elements=[element]))
        element = dict(_observation()["elements"][0], bounds={"x": 1_000_001, "y": 2, "width": 10, "height": 10})
        with self.assertRaisesRegex(ValueError, "origin exceeds"):
            registry.register(request_id="request-1", observation=_observation(elements=[element]))
        element = dict(_observation()["elements"][0], editable="yes")
        with self.assertRaisesRegex(ValueError, "editable flag"):
            registry.register(request_id="request-1", observation=_observation(elements=[element]))

    def test_registry_capacity_evicts_oldest_snapshot(self):
        counter = [0]
        def token():
            counter[0] += 1
            return f"opaque-observation-reference-{counter[0]:08d}"
        registry = ObservationSnapshotRegistry(max_entries=1, token_factory=token)
        first = registry.register(request_id="request-1", observation=_observation())
        second = registry.register(request_id="request-1", observation=_observation())
        self.assertIsNone(registry.get(first, request_id="request-1"))
        self.assertIsNotNone(registry.get(second, request_id="request-1"))

    def test_request_cleanup_and_owner_scoped_revoke(self):
        registry = ObservationSnapshotRegistry()
        first = registry.register(request_id="request-1", observation=_observation())
        second = registry.register(request_id="request-1", observation=_observation())
        self.assertFalse(registry.revoke(first, request_id="request-2"))
        self.assertTrue(registry.revoke(first, request_id="request-1"))
        self.assertEqual(registry.clear_request("request-1"), 1)
        self.assertIsNone(registry.get(second, request_id="request-1"))


if __name__ == "__main__":
    unittest.main()
