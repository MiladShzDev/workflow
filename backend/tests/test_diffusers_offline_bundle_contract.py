import copy
import hashlib
import json
import unittest

from packaging.tags import parse_tag

from agent.inference.diffusers_offline_bundle_contract import (
    DIFFUSERS_OFFLINE_BUNDLE_SCHEMA,
    DIFFUSERS_OFFLINE_ROOTS,
    DiffusersOfflineBundleContractError,
    DiffusersOfflineReleaseManifest,
)


def _wheel(project, version, filename, *, requires_dist=None):
    from packaging.utils import parse_wheel_filename

    _name, _version, _build, tags = parse_wheel_filename(filename)
    return {
        "project": project,
        "version": version,
        "filename": filename,
        "size_bytes": 1024,
        "sha256": hashlib.sha256(filename.encode()).hexdigest(),
        "tags": sorted(str(tag) for tag in tags),
        "requires_python": ">=3.11",
        "requires_dist": list(requires_dist or []),
    }


def _manifest():
    wheels = [
        _wheel(
            "torch",
            "2.15.0",
            "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
        ),
        _wheel("diffusers", "0.43.0", "diffusers-0.43.0-py3-none-any.whl"),
        _wheel("transformers", "5.24.1", "transformers-5.24.1-py3-none-any.whl"),
        _wheel("accelerate", "1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
    ]
    return DiffusersOfflineReleaseManifest.build_mapping(
        wheels=wheels,
        lock_size_bytes=128,
        lock_sha256=hashlib.sha256(b"lock").hexdigest(),
    )


class DiffusersOfflineBundleContractTests(unittest.TestCase):
    def test_accepts_exact_cpython314_macos_arm64_release_manifest(self):
        manifest = DiffusersOfflineReleaseManifest.from_mapping(_manifest())
        self.assertEqual(manifest.bundle_fingerprint, _manifest()["bundle_fingerprint"])
        self.assertEqual(
            {wheel.project: wheel.version for wheel in manifest.wheels},
            DIFFUSERS_OFFLINE_ROOTS,
        )
        self.assertEqual(manifest.lock_filename, "requirements.lock.txt")

    def test_json_round_trip_rejects_duplicate_json_keys(self):
        mapping = _manifest()
        encoded = json.dumps(mapping)
        parsed = DiffusersOfflineReleaseManifest.from_json(encoded)
        self.assertEqual(parsed.to_mapping(), mapping)
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "duplicate_json_key",
        ):
            DiffusersOfflineReleaseManifest.from_json(
                '{"schema":"x","schema":"y"}'
            )

    def test_rejects_unknown_schema_version(self):
        mapping = _manifest()
        mapping["schema"] = "myagent.diffusers-offline-release.v99"
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "target_or_schema_unsupported",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_missing_or_extra_manifest_fields(self):
        missing = _manifest()
        missing.pop("roots")
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "manifest_fields_invalid",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(missing)
        extra = _manifest()
        extra["unexpected"] = True
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "manifest_fields_invalid",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(extra)

    def test_rejects_target_or_python_abi_mismatch(self):
        for key, value in (
            ("target", {"os": "darwin", "architecture": "x86_64", "backend": "metal", "macos_min_version": "15.0"}),
            ("python", {"implementation": "cpython", "version": "3.13", "abi": "cp313"}),
        ):
            mapping = _manifest()
            mapping[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(
                DiffusersOfflineBundleContractError,
                "target_or_schema_unsupported",
            ):
                DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_duplicate_distribution_and_filename(self):
        mapping = _manifest()
        mapping["wheels"][1]["project"] = "torch"
        mapping["wheels"][1]["filename"] = "torch-2.15.0-py3-none-any.whl"
        mapping["wheels"][1]["tags"] = ["py3-none-any"]
        mapping["wheels"] = sorted(mapping["wheels"], key=lambda item: item["project"])
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "distribution_duplicate",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_missing_root_and_wrong_root_version(self):
        mapping = _manifest()
        mapping["wheels"] = [wheel for wheel in mapping["wheels"] if wheel["project"] != "torch"]
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "root_package_missing_or_mismatched",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

        mapping = _manifest()
        mapping["wheels"][0]["version"] = "2.15.1"
        mapping["wheels"][0]["filename"] = "torch-2.15.1-cp314-cp314-macosx_14_0_arm64.whl"
        mapping["wheels"][0]["sha256"] = hashlib.sha256(b"new").hexdigest()
        mapping["wheels"][0]["tags"] = sorted(
            str(tag) for tag in parse_tag("cp314-cp314-macosx_14_0_arm64")
        )
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "root_package_missing_or_mismatched",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_missing_and_extra_inventory_entries(self):
        missing = _manifest()
        missing["wheels"].pop()
        missing["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in missing.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "root_package_missing_or_mismatched",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(missing)

        extra = _manifest()
        extra["wheels"].append(
            _wheel("unreferenced", "1.0", "unreferenced-1.0-py3-none-any.whl")
        )
        extra["wheels"] = sorted(extra["wheels"], key=lambda item: item["project"])
        extra["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in extra.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "unreferenced_distribution",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(extra)

    def test_rejects_dependency_missing_or_version_mismatch(self):
        mapping = _manifest()
        mapping["wheels"][1]["requires_dist"] = ["missing-dependency>=1"]
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "dependency_missing",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_python_incompatible_and_non_macos_wheel_tags(self):
        mapping = _manifest()
        mapping["wheels"][0]["tags"] = ["cp314-cp314-manylinux_2_28_aarch64"]
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "wheel_identity_or_tag_mismatch",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

        mapping = _manifest()
        mapping["wheels"][1]["requires_python"] = ">=3.15"
        mapping["bundle_fingerprint"] = hashlib.sha256(
            json.dumps(
                {key: value for key, value in mapping.items() if key != "bundle_fingerprint"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "python_requirement_mismatch",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_rejects_lock_digest_or_bundle_fingerprint_drift(self):
        mapping = _manifest()
        mapping["lock"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "bundle_fingerprint_mismatch",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)
        mapping = _manifest()
        mapping["bundle_fingerprint"] = "0" * 64
        with self.assertRaisesRegex(
            DiffusersOfflineBundleContractError,
            "bundle_fingerprint_mismatch",
        ):
            DiffusersOfflineReleaseManifest.from_mapping(mapping)

    def test_fingerprint_is_stable_and_binds_lock_and_wheel_inventory(self):
        first = _manifest()
        second = _manifest()
        self.assertEqual(first["bundle_fingerprint"], second["bundle_fingerprint"])
        parsed = DiffusersOfflineReleaseManifest.from_mapping(first)
        candidate = parsed.candidate_identity()
        self.assertEqual(candidate["bundle_fingerprint"], parsed.bundle_fingerprint)
        self.assertEqual(len(candidate["candidate_fingerprint"]), 64)
        changed = copy.deepcopy(first)
        changed["wheels"][0]["sha256"] = "f" * 64
        self.assertNotEqual(
            first["bundle_fingerprint"],
            hashlib.sha256(
                json.dumps(
                    {key: value for key, value in changed.items() if key != "bundle_fingerprint"},
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode()
            ).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
