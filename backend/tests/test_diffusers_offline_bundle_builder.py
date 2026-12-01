from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile

from agent.inference.diffusers_offline_bundle_builder import (
    DiffusersOfflineBundleBuildError,
    _verify_archive,
    build_offline_release_bundle,
)
from agent.inference.diffusers_offline_bundle_contract import (
    DiffusersOfflineReleaseManifest,
)


_ROOTS = (
    ("torch", "2.15.0", "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl"),
    ("diffusers", "0.43.0", "diffusers-0.43.0-py3-none-any.whl"),
    ("transformers", "5.24.1", "transformers-5.24.1-py3-none-any.whl"),
    ("accelerate", "1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
)


class DiffusersOfflineBundleBuilderTests(unittest.TestCase):
    def _fixture(self, root: Path):
        wheelhouse = root / "wheelhouse"
        wheelhouse.mkdir()
        packages = []
        for project, version, filename in _ROOTS:
            wheel_path = wheelhouse / filename
            wheel_path.write_bytes(f"wheel:{project}:{version}".encode())
            packages.append({
                "project": project,
                "version": version,
                "filename": filename,
                "sha256": hashlib.sha256(wheel_path.read_bytes()).hexdigest(),
                "requires_python": ">=3.11",
                "requires_dist": [],
            })
        packages.sort(key=lambda item: item["project"])
        lock = root / "requirements.lock.txt"
        lock.write_text(
            "".join(
                f"{item['project']}=={item['version']} --hash=sha256:{item['sha256']}\n"
                for item in packages
            ),
            encoding="utf-8",
        )
        return wheelhouse, lock, packages

    def test_builds_contract_compliant_archive_and_verifies_exact_members(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            archive = root / "release.zip"
            result = build_offline_release_bundle(wheelhouse, lock, packages, archive)

            self.assertEqual(result["verification"], "archive_round_trip_verified")
            self.assertFalse(result["installable"])
            self.assertFalse(result["publisher_identity_verified"])
            with ZipFile(archive) as bundle:
                names = set(bundle.namelist())
                self.assertEqual(names, {
                    "manifest.json",
                    "requirements.lock.txt",
                    *(f"wheels/{item['filename']}" for item in packages),
                })
                self.assertTrue(
                    all(
                        info.compress_type == ZIP_STORED
                        for info in bundle.infolist()
                    )
                )
                manifest = DiffusersOfflineReleaseManifest.from_json(
                    bundle.read("manifest.json")
                )
                self.assertEqual(manifest.bundle_fingerprint, result["bundle_fingerprint"])

    def test_archive_is_byte_deterministic_for_identical_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            first = root / "first.zip"
            second = root / "second.zip"
            build_offline_release_bundle(wheelhouse, lock, packages, first)
            build_offline_release_bundle(wheelhouse, lock, packages, second)
            self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_rejects_extra_wheelhouse_member(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            (wheelhouse / "unexpected.whl").write_bytes(b"extra")
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "wheel_inventory_mismatch",
            ):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_rejects_missing_wheel(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            (wheelhouse / packages[0]["filename"]).unlink()
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "wheel_missing",
            ):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_rejects_corrupt_wheel_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            (wheelhouse / packages[0]["filename"]).write_bytes(b"corrupted")
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "wheel_digest_mismatch",
            ):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_rejects_lock_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            lock.write_text(
                lock.read_text(encoding="utf-8") + "# drift\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "lock_inventory_mismatch",
            ):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_rejects_incomplete_dependency_closure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            packages[1]["requires_dist"] = ["missing-package>=1"]
            with self.assertRaisesRegex(ValueError, "dependency_missing"):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_rejects_wheel_filename_for_incompatible_platform(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            torch = next(item for item in packages if item["project"] == "torch")
            old_path = wheelhouse / torch["filename"]
            new_name = "torch-2.15.0-cp314-cp314-manylinux_2_28_aarch64.whl"
            new_path = wheelhouse / new_name
            old_path.rename(new_path)
            torch["filename"] = new_name
            torch["sha256"] = hashlib.sha256(new_path.read_bytes()).hexdigest()
            lock.write_text(
                "".join(
                    f"{item['project']}=={item['version']} --hash=sha256:{item['sha256']}\n"
                    for item in packages
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "identity_or_tag_mismatch"):
                build_offline_release_bundle(
                    wheelhouse, lock, packages, root / "release.zip"
                )

    def test_archive_reopen_rejects_corrupt_wheel_member(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            archive_path = root / "release.zip"
            build_offline_release_bundle(wheelhouse, lock, packages, archive_path)
            with ZipFile(archive_path) as source:
                members = {
                    info.filename: source.read(info.filename)
                    for info in source.infolist()
                }
            target = next(name for name in members if name.startswith("wheels/"))
            members[target] = b"corrupted wheel bytes"
            with ZipFile(archive_path, "w", compression=ZIP_STORED) as target_archive:
                for name, data in members.items():
                    target_archive.writestr(name, data, compress_type=ZIP_STORED)
            manifest = DiffusersOfflineReleaseManifest.from_json(members["manifest.json"])
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "wheel_digest_mismatch",
            ):
                _verify_archive(
                    archive_path,
                    manifest,
                    members["manifest.json"],
                    members["requirements.lock.txt"],
                )

    def test_archive_reopen_rejects_extra_member(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheelhouse, lock, packages = self._fixture(root)
            archive_path = root / "release.zip"
            build_offline_release_bundle(
                wheelhouse, lock, packages, archive_path
            )
            with ZipFile(archive_path) as archive:
                manifest_bytes = archive.read("manifest.json")
            manifest = DiffusersOfflineReleaseManifest.from_json(manifest_bytes)
            with ZipFile(archive_path, "a") as archive:
                archive.writestr("unexpected.txt", b"extra")
            with self.assertRaisesRegex(
                DiffusersOfflineBundleBuildError,
                "member_set_mismatch",
            ):
                _verify_archive(
                    archive_path,
                    manifest,
                    manifest_bytes,
                    lock.read_bytes(),
                )


if __name__ == "__main__":
    unittest.main()
