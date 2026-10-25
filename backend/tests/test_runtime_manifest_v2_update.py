import hashlib
import io
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

from agent.inference.runtime_manifest_contract import (
    RuntimeArchiveContract,
    RuntimeContractPackage,
    RuntimeEntrypoint,
    RuntimeManifestContract,
    RuntimeResourceRequirements,
)
from agent.inference.runtime_manifest_signatures import VerifiedRuntimeManifest
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2
from agent.inference.runtime_manifest_v2_update import (
    RuntimeManifestV2UpdateCoordinator,
    RuntimeManifestV2UpdateError,
)


TARGET = ("darwin", "arm64", "cpu", "macos-arm64")


def archive_bytes():
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("bin/runtime", "#!/bin/sh\necho ready\n")
    return stream.getvalue()


def trusted_fixture(payload):
    digest = hashlib.sha256(payload).hexdigest()
    package = RuntimeContractPackage(
        runtime_id="llama.cpp-cli",
        version="1.2.3",
        release_id="release-123",
        os_name=TARGET[0],
        architecture=TARGET[1],
        backend=TARGET[2],
        abi=TARGET[3],
        minimum_app_version="1.0.0",
        artifact_url="https://downloads.example.test/runtime.zip",
        archive=RuntimeArchiveContract(
            format="zip",
            size_bytes=len(payload),
            unpacked_size_bytes=4096,
            sha256=digest,
            max_entries=20,
            allow_symlinks=False,
        ),
        entrypoint=RuntimeEntrypoint(path="bin/runtime", kind="native_executable"),
        resources=RuntimeResourceRequirements(
            minimum_ram_bytes=1,
            download_bytes=len(payload),
            unpacked_bytes=4096,
            rollback_reserve_bytes=4096,
        ),
        dependencies=(),
        required_capabilities=(),
    )
    now = datetime(2026, 10, 25, 12, 0, tzinfo=timezone.utc)
    verified = VerifiedRuntimeManifest(
        payload=b"manifest",
        manifest={},
        manifest_sequence=1,
        payload_sha256="b" * 64,
        issued_at=now,
        expires_at=datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc),
    )
    return TrustedRuntimeManifestV2(
        verified=verified,
        contract=RuntimeManifestContract(schema_version=2, packages=(package,)),
    ), package


class RuntimeManifestV2UpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "runtimes"
        self.payload = archive_bytes()
        self.manifest, self.package = trusted_fixture(self.payload)
        self.coordinator = RuntimeManifestV2UpdateCoordinator(
            install_root=self.root, runtime_id="llama.cpp-cli", target=TARGET
        )

    def test_downloads_verifies_stages_health_checks_and_activates(self):
        result = self.coordinator.update(
            trusted_manifest=self.manifest,
            consent=lambda request: request["candidate_fingerprint"] != "",
            refresh_trusted_manifest=lambda: self.manifest,
            download=lambda package, limit: self.payload,
            health_check=lambda executable: executable.is_file(),
        )
        self.assertIsNotNone(result)
        self.assertTrue(result.is_file())
        active = (self.root / "active-runtime.json").read_text()
        self.assertIn('"llama.cpp-cli"', active)
        import json
        pointer = json.loads(active)
        self.assertEqual(pointer["packages"]["llama.cpp-cli"], self.root.joinpath(pointer["packages"]["llama.cpp-cli"]).name)
        self.assertEqual(pointer["entrypoints"]["llama.cpp-cli"], "bin/runtime")
        self.assertTrue((self.root / ".staging").is_dir())
        self.assertFalse(any((self.root / ".staging").iterdir()))

    def test_cancellation_before_consent_work_does_not_create_install_root(self):
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_install_cancelled"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.payload,
                health_check=lambda executable: True,
                cancelled=lambda: True,
            )
        self.assertFalse(self.root.exists())

    def test_progress_reports_stages_and_completion(self):
        events = []
        result = self.coordinator.update(
            trusted_manifest=self.manifest,
            consent=lambda request: True,
            refresh_trusted_manifest=lambda: self.manifest,
            download=lambda package, limit: self.payload,
            health_check=lambda executable: True,
            progress=lambda event: events.append(dict(event)),
        )
        self.assertIsNotNone(result)
        stages = [event["stage"] for event in events]
        self.assertIn("downloading", stages)
        self.assertIn("staging", stages)
        self.assertIn("activating", stages)
        self.assertEqual(stages[-1], "complete")
        self.assertEqual(events[-1]["completed"], events[-1]["total"])

    def test_declined_consent_does_not_download_or_create_install_root(self):
        calls = []
        result = self.coordinator.update(
            trusted_manifest=self.manifest,
            consent=lambda request: False,
            refresh_trusted_manifest=lambda: self.manifest,
            download=lambda package, limit: calls.append(package) or self.payload,
            health_check=lambda executable: True,
        )
        self.assertIsNone(result)
        self.assertEqual(calls, [])
        self.assertFalse(self.root.exists())

    def test_digest_mismatch_does_not_activate(self):
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_package_digest_mismatch"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: b"X" * len(self.payload),
                health_check=lambda executable: True,
            )
        self.assertFalse((self.root / "active-runtime.json").exists())


    def test_streamed_download_is_written_to_disk_and_activated(self):
        def download_to_file(package, limit, destination, checkpoint):
            with destination.open("xb") as stream:
                for offset in range(0, len(self.payload), 4):
                    stream.write(self.payload[offset:offset + 4])
                    checkpoint()
        result = self.coordinator.update(
            trusted_manifest=self.manifest,
            consent=lambda request: True,
            refresh_trusted_manifest=lambda: self.manifest,
            download=lambda package, limit: self.fail("legacy downloader must not be used"),
            download_to_file=download_to_file,
            health_check=lambda executable: executable.is_file(),
        )
        self.assertTrue(result.is_file())
        self.assertTrue((self.root / "active-runtime.json").is_file())

    def test_cancellation_during_streamed_download_does_not_activate(self):
        checks = {"count": 0}
        def cancelled():
            checks["count"] += 1
            return checks["count"] >= 5
        def download_to_file(package, limit, destination, checkpoint):
            with destination.open("xb") as stream:
                stream.write(self.payload[:4])
                checkpoint()
                stream.write(self.payload[4:])
                checkpoint()
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_install_cancelled"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.payload,
                download_to_file=download_to_file,
                health_check=lambda executable: True,
                cancelled=cancelled,
            )
        self.assertFalse(self.root.exists())

    def test_streamed_digest_mismatch_does_not_activate(self):
        def download_to_file(package, limit, destination, checkpoint):
            destination.write_bytes(b"X" * limit)
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_package_digest_mismatch"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.payload,
                download_to_file=download_to_file,
                health_check=lambda executable: True,
            )
        self.assertFalse((self.root / "active-runtime.json").exists())

    def test_streamed_short_download_is_rejected_without_activation(self):
        def download_to_file(package, limit, destination, checkpoint):
            with destination.open("xb") as stream:
                stream.write(self.payload[:-1])
                checkpoint()

        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_package_size_mismatch"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.fail("legacy downloader must not be used"),
                download_to_file=download_to_file,
                health_check=lambda executable: True,
            )

        self.assertFalse(self.root.exists())

    def test_streamed_oversized_download_is_rejected_without_activation(self):
        def download_to_file(package, limit, destination, checkpoint):
            destination.write_bytes(self.payload + b"x")
            checkpoint()

        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_package_size_mismatch"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.fail("legacy downloader must not be used"),
                download_to_file=download_to_file,
                health_check=lambda executable: True,
            )

        self.assertFalse(self.root.exists())

    def test_changed_manifest_after_consent_is_rejected(self):
        changed, _ = trusted_fixture(self.payload)
        verified = changed.verified
        changed = TrustedRuntimeManifestV2(
            verified=VerifiedRuntimeManifest(
                payload=verified.payload,
                manifest=verified.manifest,
                manifest_sequence=2,
                payload_sha256="c" * 64,
                issued_at=verified.issued_at,
                expires_at=verified.expires_at,
            ),
            contract=changed.contract,
        )
        calls = []
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_candidate_changed_after_consent"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: changed,
                download=lambda package, limit: calls.append(package) or self.payload,
                health_check=lambda executable: True,
            )
        self.assertEqual(calls, [])
        self.assertFalse(self.root.exists())

    def test_failed_health_check_does_not_activate(self):
        with self.assertRaisesRegex(RuntimeManifestV2UpdateError, "runtime_health_check_failed"):
            self.coordinator.update(
                trusted_manifest=self.manifest,
                consent=lambda request: True,
                refresh_trusted_manifest=lambda: self.manifest,
                download=lambda package, limit: self.payload,
                health_check=lambda executable: False,
            )
        self.assertFalse((self.root / "active-runtime.json").exists())


if __name__ == "__main__":
    unittest.main()
