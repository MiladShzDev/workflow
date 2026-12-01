import hashlib
import json
import platform
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from agent.inference.diffusers_offline_install_validation import (
    DiffusersOfflineInstallValidationError,
    DiffusersOfflineInstallValidator,
    _extract_verified_wheels,
    _validate_audit_document,
    _subprocess_exit_detail,
)
from agent.inference.diffusers_offline_install_validation import main as validator_main

ROOTS = {
    "torch": ("2.15.0", "torch-2.15.0-py3-none-any.whl"),
    "diffusers": ("0.43.0", "diffusers-0.43.0-py3-none-any.whl"),
    "transformers": ("5.24.1", "transformers-5.24.1-py3-none-any.whl"),
    "accelerate": ("1.16.0", "accelerate-1.16.0-py3-none-any.whl"),
}


def _fixture(root: Path):
    packages = []
    payloads = {}
    for project, (version, filename) in ROOTS.items():
        payload = f"wheel:{project}:{version}".encode()
        payloads[filename] = payload
        packages.append({
            "project": project,
            "version": version,
            "filename": filename,
            "url": f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
            "requires_python": ">=3.11",
            "requires_dist": [],
        })
    archive = root / "diffusers-macos-arm64-cp314-wheelhouse.zip"
    with ZipFile(archive, "w", compression=ZIP_STORED) as output:
        for filename, payload in payloads.items():
            info = ZipInfo(f"wheelhouse/{filename}")
            info.compress_type = ZIP_STORED
            info.external_attr = 0o100600 << 16
            output.writestr(info, payload)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    audit = {
        "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
        "runtime_id": "diffusers",
        "target": {
            "os": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "python_implementation": "cpython",
            "python_version": f"{platform.python_version_tuple()[0]}.{platform.python_version_tuple()[1]}",
            "python_full_version": platform.python_version(),
            "macos_version": "15.0",
        },
        "packages": packages,
        "package_count": len(packages),
        "pip_resolved_dependency_closure_complete": True,
        "archive": {
            "filename": archive.name,
            "size_bytes": archive.stat().st_size,
            "sha256": digest,
        },
    }
    audit_path = root / "wheelhouse-audit.json"
    audit_path.write_text(json.dumps(audit), encoding="utf-8")
    return archive, audit_path, audit, payloads


class DiffusersOfflineInstallValidationTests(unittest.TestCase):
    def test_requires_explicit_acknowledgement_before_any_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive, audit, _document, _payloads = _fixture(root)
            with self.assertRaisesRegex(
                DiffusersOfflineInstallValidationError,
                "explicit_unreviewed_wheel_execution_acknowledgement_required",
            ):
                DiffusersOfflineInstallValidator().validate(
                    archive_path=archive,
                    audit_path=audit,
                    output_path=root / "report.json",
                    acknowledge_unreviewed_wheel_execution=False,
                )
            self.assertFalse((root / "report.json").exists())

    def test_rejects_duplicate_audit_projects_and_wrong_root_versions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _archive, _audit, document, _payloads = _fixture(root)
            document["packages"][1]["project"] = "torch"
            with patch("agent.inference.diffusers_offline_install_validation._validate_host", return_value="3.14"), self.assertRaisesRegex(
                DiffusersOfflineInstallValidationError,
                "wheelhouse_audit_package_invalid",
            ):
                _validate_audit_document(document)

    def test_rejects_archive_digest_drift_before_extraction(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive, audit, _document, _payloads = _fixture(root)
            archive.write_bytes(archive.read_bytes() + b"x")
            validator = DiffusersOfflineInstallValidator()
            with patch("agent.inference.diffusers_offline_install_validation._validate_host", return_value="3.14"), self.assertRaisesRegex(
                DiffusersOfflineInstallValidationError,
                "wheelhouse_archive_digest_mismatch",
            ):
                validator.validate(
                    archive_path=archive,
                    audit_path=audit,
                    output_path=root / "report.json",
                    acknowledge_unreviewed_wheel_execution=True,
                )

    def test_extracts_only_exact_members_and_rechecks_wheel_digests(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive, _audit, document, _payloads = _fixture(root)
            with patch("agent.inference.diffusers_offline_install_validation._validate_host", return_value="3.14"):
                inventory, _expected = _validate_audit_document(document)
            extracted = _extract_verified_wheels(archive, inventory, root / "extracted")
            self.assertEqual(len(extracted), 4)
            self.assertTrue(all(path.is_file() and not path.is_symlink() for path in extracted))

    def test_rejects_unexpected_archive_member(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive, _audit, document, _payloads = _fixture(root)
            with ZipFile(archive, "a", compression=ZIP_STORED) as output:
                output.writestr("unexpected.txt", b"unexpected")
            with patch("agent.inference.diffusers_offline_install_validation._validate_host", return_value="3.14"):
                inventory, _expected = _validate_audit_document(document)
            with self.assertRaisesRegex(
                DiffusersOfflineInstallValidationError,
                "wheelhouse_archive_inventory_mismatch",
            ):
                _extract_verified_wheels(archive, inventory, root / "extracted")

    def test_sandbox_command_denies_network_and_limits_writable_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            validator = DiffusersOfflineInstallValidator(sandbox_executable="/usr/bin/sandbox-exec")
            command = validator._sandbox_command(["/tmp/venv/bin/python", "-m", "pip", "check"], root)
            profile = command[2]
            self.assertIn("(deny network*)", profile)
            self.assertIn("(deny default)", profile)
            self.assertIn(f'(subpath "{root.resolve()}")', profile)
            self.assertNotIn("(allow network*)", profile)


    def test_subprocess_abort_diagnostic_identifies_stage_and_signal(self):
        detail = _subprocess_exit_detail(
            stage="wheel_install:torch-2.15.0.whl",
            executable="python",
            return_code=-6,
            output="",
        )
        self.assertIn("stage=wheel_install:torch-2.15.0.whl", detail)
        self.assertIn("executable=python", detail)
        self.assertIn("exit_status=-6", detail)
        self.assertIn("signal=SIGABRT", detail)
        self.assertIn("output=<empty>", detail)

    def test_subprocess_diagnostic_bounds_output(self):
        detail = _subprocess_exit_detail(
            stage="pip_check",
            executable="python",
            return_code=1,
            output="x" * 2000,
        )
        self.assertLessEqual(len(detail.split("output=", 1)[1]), 1200)

    def test_cli_preserves_sanitized_subprocess_diagnostic(self):
        stderr = StringIO()
        with patch(
            "agent.inference.diffusers_offline_install_validation.DiffusersOfflineInstallValidator.validate",
            side_effect=DiffusersOfflineInstallValidationError(
                "offline_install_command_failed: pip exited 1: <sandbox>/command-output.log"
            ),
        ), redirect_stderr(stderr):
            result = validator_main([
                "--archive", "/tmp/wheelhouse.zip",
                "--wheelhouse-audit", "/tmp/audit.json",
                "--output", "/tmp/report.json",
                "--acknowledge-unreviewed-wheel-execution",
            ])
        self.assertEqual(result, 2)
        self.assertIn(
            "offline_install_command_failed: pip exited 1: <sandbox>/command-output.log",
            stderr.getvalue(),
        )


    def test_cli_reports_sanitized_unexpected_exception_details(self):
        stderr = StringIO()
        with patch(
            "agent.inference.diffusers_offline_install_validation.DiffusersOfflineInstallValidator.validate",
            side_effect=OSError(
                "cannot access /Users/milad/private-data at https://example.invalid/secret"
            ),
        ), redirect_stderr(stderr):
            result = validator_main([
                "--archive", "/tmp/wheelhouse.zip",
                "--wheelhouse-audit", "/tmp/audit.json",
                "--output", "/tmp/report.json",
                "--acknowledge-unreviewed-wheel-execution",
            ])
        output = stderr.getvalue()
        self.assertEqual(result, 2)
        self.assertIn("OSError:", output)
        self.assertIn("<redacted-path>", output)
        self.assertIn("<redacted-url>", output)
        self.assertNotIn("/Users/milad", output)
        self.assertNotIn("https://example.invalid", output)

    def test_rejects_output_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive, audit, _document, _payloads = _fixture(root)
            output = root / "report.json"
            output.write_text("keep", encoding="utf-8")
            with self.assertRaisesRegex(
                DiffusersOfflineInstallValidationError,
                "offline_validation_output_path_conflict",
            ):
                DiffusersOfflineInstallValidator().validate(
                    archive_path=archive,
                    audit_path=audit,
                    output_path=output,
                    acknowledge_unreviewed_wheel_execution=True,
                )


if __name__ == "__main__":
    unittest.main()
