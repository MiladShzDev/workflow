from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from agent.inference.video_model_package import (
    VideoIntegerBounds,
    VideoModelPackageError,
    VideoNumberBounds,
    VideoParameterCapability,
    parse_video_model_package_manifest,
)


class VideoModelPackageContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.payload = b"immutable model weights"
        (self.root / "model.bin").write_bytes(self.payload)
        self.mapping = self._mapping()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _mapping(self) -> dict:
        return {
            "schema_version": 1,
            "model": {
                "model_id": "publisher/model",
                "revision": "immutable-revision",
                "architecture": "architecture-a",
                "task": "video_generation",
                "artifact_format": "safetensors",
                "fingerprint": "a" * 64,
            },
            "artifacts": [{
                "role": "primary_model",
                "relative_path": "model.bin",
                "size_bytes": len(self.payload),
                "sha256": hashlib.sha256(self.payload).hexdigest(),
                "required": True,
            }],
            "capabilities": {
                "schema_version": 1,
                "state": "known",
                "modes": ["text_to_video", "image_to_video"],
                "input_requirements": ["text_prompt"],
                "parameters": [{
                    "name": "frames",
                    "value_type": "integer",
                    "required": True,
                    "minimum": 1,
                    "maximum": 121,
                    "allowed_values": [],
                }],
                "width": {"minimum": 256, "maximum": 1024, "step": 64},
                "height": {"minimum": 256, "maximum": 1024, "step": 64},
                "frame_count": {"minimum": 1, "maximum": 121, "step": 1},
                "fps": {"minimum": 1.0, "maximum": 60.0, "step": 1.0},
                "output_formats": ["mp4", "webm"],
                "optional_features": ["negative_prompt", "seed"],
            },
        }

    def test_parses_strict_versioned_manifest(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        self.assertEqual(manifest.model.revision, "immutable-revision")
        self.assertEqual(manifest.capabilities.modes, ("image_to_video", "text_to_video"))
        self.assertEqual(manifest.artifacts[0].role, "primary_model")

    def test_json_round_trip_preserves_canonical_fingerprint(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        restored = parse_video_model_package_manifest(
            json.dumps(manifest.to_mapping(), separators=(",", ":"))
        )
        self.assertEqual(restored.manifest_fingerprint, manifest.manifest_fingerprint)

    def test_manifest_fingerprint_is_order_independent(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        reordered = self._mapping()
        reordered["capabilities"]["modes"].reverse()
        reordered["capabilities"]["output_formats"].reverse()
        reordered["capabilities"]["optional_features"].reverse()
        self.assertEqual(
            parse_video_model_package_manifest(reordered).manifest_fingerprint,
            manifest.manifest_fingerprint,
        )

    def test_fingerprint_changes_when_execution_capability_changes(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        changed = self._mapping()
        changed["capabilities"]["modes"] = ["video_to_video"]
        self.assertNotEqual(
            parse_video_model_package_manifest(changed).manifest_fingerprint,
            manifest.manifest_fingerprint,
        )

    def test_rejects_unknown_top_level_and_nested_fields(self) -> None:
        invalid = self._mapping()
        invalid["display_name"] = "untrusted label"
        with self.assertRaisesRegex(VideoModelPackageError, "MANIFEST_FIELDS_INVALID"):
            parse_video_model_package_manifest(invalid)
        invalid = self._mapping()
        invalid["capabilities"]["arbitrary_command"] = "not executable"
        with self.assertRaisesRegex(VideoModelPackageError, "CAPABILITY_FIELDS_INVALID"):
            parse_video_model_package_manifest(invalid)

    def test_rejects_unsupported_package_and_capability_versions(self) -> None:
        invalid = self._mapping()
        invalid["schema_version"] = 2
        with self.assertRaisesRegex(VideoModelPackageError, "PACKAGE_SCHEMA_UNSUPPORTED"):
            parse_video_model_package_manifest(invalid)
        invalid = self._mapping()
        invalid["capabilities"]["schema_version"] = 2
        with self.assertRaisesRegex(VideoModelPackageError, "CAPABILITY_SCHEMA_UNSUPPORTED"):
            parse_video_model_package_manifest(invalid)

    def test_rejects_duplicate_json_keys(self) -> None:
        with self.assertRaisesRegex(VideoModelPackageError, "DUPLICATE_KEY"):
            parse_video_model_package_manifest('{"schema_version":1,"schema_version":1}')

    def test_rejects_duplicate_artifact_roles(self) -> None:
        invalid = self._mapping()
        invalid["artifacts"].append(dict(invalid["artifacts"][0]))
        with self.assertRaisesRegex(VideoModelPackageError, "ROLE_DUPLICATE"):
            parse_video_model_package_manifest(invalid)

    def test_rejects_path_traversal_absolute_and_platform_paths(self) -> None:
        for path in ("../outside.bin", "/etc/passwd", r"folder\model.bin", "C:/model.bin", "."):
            invalid = self._mapping()
            invalid["artifacts"][0]["relative_path"] = path
            with self.subTest(path=path), self.assertRaisesRegex(
                VideoModelPackageError, "ARTIFACT_PATH_INVALID"
            ):
                parse_video_model_package_manifest(invalid)

    def test_rejects_invalid_artifact_metadata(self) -> None:
        for field, value in (("size_bytes", 0), ("sha256", "bad"), ("required", 1)):
            invalid = self._mapping()
            invalid["artifacts"][0][field] = value
            with self.subTest(field=field), self.assertRaises(VideoModelPackageError):
                parse_video_model_package_manifest(invalid)

    def test_unknown_and_unsupported_capability_states_are_explicit(self) -> None:
        for state in ("unknown", "unsupported"):
            invalid = self._mapping()
            invalid["capabilities"] = {
                "schema_version": 1, "state": state, "modes": [],
                "input_requirements": [], "parameters": [], "width": None,
                "height": None, "frame_count": None, "fps": None,
                "output_formats": [], "optional_features": [],
            }
            self.assertEqual(
                parse_video_model_package_manifest(invalid).capabilities.state, state
            )

    def test_rejects_conflicting_unknown_capability_payload(self) -> None:
        invalid = self._mapping()
        invalid["capabilities"]["state"] = "unknown"
        with self.assertRaisesRegex(VideoModelPackageError, "STATE_CONFLICT"):
            parse_video_model_package_manifest(invalid)

    def test_parameter_schema_enforces_types_and_bounds(self) -> None:
        with self.assertRaisesRegex(VideoModelPackageError, "PARAMETER_BOUNDS_INVALID"):
            VideoParameterCapability("frames", "integer", True, 10, 1)
        with self.assertRaisesRegex(VideoModelPackageError, "PARAMETER_ENUM_INVALID"):
            VideoParameterCapability("frames", "integer", True, 1, 10, (True,))
        with self.assertRaisesRegex(VideoModelPackageError, "INTEGER_BOUNDS_INVALID"):
            VideoIntegerBounds(1, 10, 0)
        with self.assertRaisesRegex(VideoModelPackageError, "NUMBER_BOUNDS_INVALID"):
            VideoNumberBounds(1.0, float("inf"))

    def test_resolves_and_verifies_required_artifact(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        artifacts = manifest.resolve_artifacts(self.root)
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].path, (self.root / "model.bin").resolve())
        self.assertEqual(artifacts[0].sha256, hashlib.sha256(self.payload).hexdigest())

    def test_missing_optional_artifact_is_omitted(self) -> None:
        optional = dict(self.mapping["artifacts"][0])
        optional.update({
            "role": "optional_adapter", "relative_path": "optional.bin", "required": False,
        })
        self.mapping["artifacts"].append(optional)
        manifest = parse_video_model_package_manifest(self.mapping)
        self.assertEqual(
            [item.role for item in manifest.resolve_artifacts(self.root)], ["primary_model"]
        )

    def test_missing_required_artifact_fails_closed(self) -> None:
        self.mapping["artifacts"][0]["relative_path"] = "missing.bin"
        manifest = parse_video_model_package_manifest(self.mapping)
        with self.assertRaisesRegex(VideoModelPackageError, "ARTIFACT_MISSING"):
            manifest.resolve_artifacts(self.root)

    def test_artifact_size_or_digest_drift_fails_closed(self) -> None:
        (self.root / "model.bin").write_bytes(b"changed weights")
        manifest = parse_video_model_package_manifest(self.mapping)
        with self.assertRaisesRegex(VideoModelPackageError, "SIZE_MISMATCH|DIGEST_MISMATCH"):
            manifest.resolve_artifacts(self.root)

    def test_symlink_artifact_is_rejected(self) -> None:
        outside = self.root.parent / f"{self.root.name}-outside-model.bin"
        outside.write_bytes(self.payload)
        link = self.root / "linked.bin"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            outside.unlink(missing_ok=True)
            self.skipTest("symlink creation is unavailable on this host")
        self.mapping["artifacts"][0]["relative_path"] = "linked.bin"
        manifest = parse_video_model_package_manifest(self.mapping)
        try:
            with self.assertRaisesRegex(VideoModelPackageError, "SYMLINK_REJECTED"):
                manifest.resolve_artifacts(self.root)
        finally:
            outside.unlink(missing_ok=True)

    def test_package_root_must_be_absolute_and_real(self) -> None:
        manifest = parse_video_model_package_manifest(self.mapping)
        with self.assertRaisesRegex(VideoModelPackageError, "PACKAGE_ROOT_INVALID"):
            manifest.resolve_artifacts(Path("."))


if __name__ == "__main__":
    unittest.main()
