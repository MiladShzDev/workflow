import unittest
from datetime import datetime, timezone

from agent.computer_use.observation_snapshot_registry import ObservationSnapshotRegistry


def _observation(**overrides):
    value = {
        "schema_version": 1,
        "status": "complete",
        "application_id": "com.apple.TextEdit",
        "window_id": "window-1",
        "observed_at": datetime.now(timezone.utc).isoformat(),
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


    def test_bind_target_requires_process_identity_and_unique_ax_identifier(self):
        registry = ObservationSnapshotRegistry()
        observation = _observation(
            process_id=4321,
            process_instance_id="4321:1793872800000",
            elements=[dict(
                _observation()["elements"][0],
                ax_identifier="save-button",
                identity_stable=True,
            )],
        )
        reference = registry.register(request_id="request-1", observation=observation)
        binding = registry.bind_target(
            reference,
            request_id="request-1",
            application_id="com.apple.TextEdit",
            window_id="window-1",
            element_id="element-1",
        )
        self.assertIsNotNone(binding)
        self.assertEqual(binding.process_id, 4321)
        self.assertEqual(binding.process_instance_id, "4321:1793872800000")
        self.assertEqual(binding.ax_identifier, "save-button")
        self.assertEqual(binding.value, "")
        with self.assertRaises(Exception):
            binding.process_id = 9999

    def test_bind_target_rejects_wrong_owner_scope_and_expired_observation(self):
        now = [10.0]
        registry = ObservationSnapshotRegistry(ttl_seconds=2, clock=lambda: now[0])
        observation = _observation(
            process_id=4321,
            process_instance_id="4321:1793872800000",
            elements=[dict(_observation()["elements"][0], ax_identifier="save-button", identity_stable=True)],
        )
        reference = registry.register(request_id="request-1", observation=observation)
        arguments = {
            "application_id": "com.apple.TextEdit",
            "window_id": "window-1",
            "element_id": "element-1",
        }
        self.assertIsNone(registry.bind_target(reference, request_id="request-2", **arguments))
        self.assertIsNone(registry.bind_target(reference, request_id="request-1", **{**arguments, "window_id": "window-2"}))
        now[0] = 12.0
        self.assertIsNone(registry.bind_target(reference, request_id="request-1", **arguments))

    def test_bind_target_rejects_index_path_and_duplicate_ax_identifiers(self):
        registry = ObservationSnapshotRegistry()
        fallback = _observation(
            process_id=4321,
            process_instance_id="4321:1793872800000",
        )
        fallback_ref = registry.register(request_id="request-1", observation=fallback)
        arguments = {
            "request_id": "request-1",
            "application_id": "com.apple.TextEdit",
            "window_id": "window-1",
            "element_id": "element-1",
        }
        self.assertIsNone(registry.bind_target(fallback_ref, **arguments))

        first = dict(_observation()["elements"][0], ax_identifier="duplicate", identity_stable=True)
        second = dict(first, element_id="element-2")
        duplicate_ref = registry.register(
            request_id="request-1",
            observation=_observation(
                process_id=4321,
                process_instance_id="4321:1793872800000",
                elements=[first, second],
            ),
        )
        self.assertIsNone(registry.bind_target(duplicate_ref, **arguments))



    def test_bind_target_allows_only_unique_focused_editable_text_path_when_enabled(self):
        registry = ObservationSnapshotRegistry()
        text_element = {
            "element_id": "window.0.1.2",
            "role": "AXTextArea",
            "label": "",
            "value": "",
            "enabled": True,
            "focused": True,
            "editable": True,
            "bounds": None,
            "ax_identifier": None,
            "identity_stable": False,
        }
        reference = registry.register(
            request_id="request-1",
            observation=_observation(
                process_id=4321,
                process_instance_id="4321:1793872800000",
                elements=[text_element],
            ),
        )
        arguments = {
            "request_id": "request-1",
            "application_id": "com.apple.TextEdit",
            "window_id": "window-1",
            "element_id": "window.0.1.2",
        }
        self.assertIsNone(registry.bind_target(reference, **arguments))
        binding = registry.bind_target(
            reference, **arguments, allow_index_path_fallback=True
        )
        self.assertIsNotNone(binding)
        self.assertIsNone(binding.ax_identifier)
        self.assertEqual(binding.element_id, "window.0.1.2")

    def test_bind_target_rejects_ambiguous_or_unfocused_text_path_fallback(self):
        registry = ObservationSnapshotRegistry()
        first = {
            "element_id": "window.0.1.2",
            "role": "AXTextArea",
            "label": "",
            "value": "",
            "enabled": True,
            "focused": True,
            "editable": True,
            "bounds": None,
            "ax_identifier": None,
            "identity_stable": False,
        }
        second = dict(first, element_id="window.0.1.3")
        reference = registry.register(
            request_id="request-1",
            observation=_observation(
                process_id=4321,
                process_instance_id="4321:1793872800000",
                elements=[first, second],
            ),
        )
        arguments = {
            "request_id": "request-1",
            "application_id": "com.apple.TextEdit",
            "window_id": "window-1",
            "element_id": first["element_id"],
            "allow_index_path_fallback": True,
        }
        self.assertIsNone(registry.bind_target(reference, **arguments))
        unfocused_ref = registry.register(
            request_id="request-2",
            observation=_observation(
                process_id=4321,
                process_instance_id="4321:1793872800000",
                elements=[dict(first, focused=False)],
            ),
        )
        self.assertIsNone(registry.bind_target(
            unfocused_ref,
            **{**arguments, "request_id": "request-2"},
        ))

    def test_bind_target_requires_explicit_application_window_and_element(self):
        registry = ObservationSnapshotRegistry()
        observation = _observation(
            process_id=4321,
            process_instance_id="4321:1793872800000",
            elements=[dict(
                _observation()["elements"][0],
                ax_identifier="save-button",
                identity_stable=True,
            )],
        )
        reference = registry.register(request_id="request-1", observation=observation)
        self.assertIsNone(registry.bind_target(
            reference,
            request_id="request-1",
            application_id=None,
            window_id="window-1",
            element_id="element-1",
        ))
        self.assertIsNone(registry.bind_target(
            reference,
            request_id="request-1",
            application_id="com.apple.TextEdit",
            window_id=None,
            element_id="element-1",
        ))

    def test_truncated_snapshot_cannot_produce_actionable_binding(self):
        registry = ObservationSnapshotRegistry()
        observation = _observation(
            status="truncated",
            process_id=4321,
            process_instance_id="4321:1793872800000",
            elements=[dict(
                _observation()["elements"][0],
                ax_identifier="save-button",
                identity_stable=True,
            )],
        )
        reference = registry.register(request_id="request-1", observation=observation)
        self.assertIsNone(registry.bind_target(
            reference,
            request_id="request-1",
            application_id="com.apple.TextEdit",
            window_id="window-1",
            element_id="element-1",
        ))

    def test_process_identity_must_be_complete_and_valid(self):
        registry = ObservationSnapshotRegistry()
        with self.assertRaisesRegex(ValueError, "process identity must be complete"):
            registry.register(
                request_id="request-1",
                observation=_observation(process_id=4321),
            )
        with self.assertRaisesRegex(ValueError, "process_id"):
            registry.register(
                request_id="request-1",
                observation=_observation(process_id=True, process_instance_id="instance-1"),
            )


if __name__ == "__main__":
    unittest.main()
