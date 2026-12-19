import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.diffusers_pypi_acquisition import (
    DiffusersPyPiReleaseSet,
    DiffusersPyPiWheel,
)
from agent.inference.diffusers_runtime_candidate import DiffusersDirectUpstreamCandidate
from agent.inference.diffusers_wheelhouse_contract import (
    DiffusersWheelhouseContract,
    DiffusersWheelhousePackage,
)
from agent.inference.runtime_manifest_v2_installer import RuntimeManifestV2Installer
from agent.inference.runtime_registry import ManagedRuntimeRegistry


class DiffusersRuntimeInstallerTests(unittest.TestCase):
    def test_installs_exact_wheelhouse_and_publishes_inactive_metal_record(self):
        definitions = (
            (
                "torch",
                "2.15.0",
                "torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl",
                b"torch-wheel-bytes",
            ),
            (
                "diffusers",
                "0.43.0",
                "diffusers-0.43.0-py3-none-any.whl",
                b"diffusers-wheel-bytes",
            ),
            (
                "transformers",
                "5.24.1",
                "transformers-5.24.1-py3-none-any.whl",
                b"transformers-wheel-bytes",
            ),
            (
                "accelerate",
                "1.16.0",
                "accelerate-1.16.0-py3-none-any.whl",
                b"accelerate-wheel-bytes",
            ),
        )
        packages = tuple(
            DiffusersWheelhousePackage(
                project=project,
                version=version,
                filename=filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
                size_bytes=len(payload),
                sha256=hashlib.sha256(payload).hexdigest(),
                requires_python=">=3.10",
                requires_dist=(),
            )
            for project, version, filename, payload in definitions
        )
        contract = DiffusersWheelhouseContract.validate(
            python_version="3.14",
            packages=packages,
        )
        release_set = DiffusersPyPiReleaseSet(
            python_version="3.14",
            wheels=tuple(
                DiffusersPyPiWheel(
                    project=item.project,
                    version=item.version,
                    filename=item.filename,
                    url=item.url,
                    size_bytes=item.size_bytes,
                    sha256=item.sha256,
                    requires_python=item.requires_python,
                    requires_dist=item.requires_dist,
                )
                for item in packages
            ),
            wheelhouse_fingerprint=contract.wheelhouse_fingerprint,
        )

        with tempfile.TemporaryDirectory() as temporary:
            state_root = Path(temporary) / "state"
            state_root.mkdir(mode=0o700)
            runtime_root = Path(temporary) / "runtimes"
            wheelhouse_root = state_root / "diffusers-wheelhouses"
            wheelhouse = wheelhouse_root / release_set.wheelhouse_fingerprint
            wheelhouse_root.mkdir(mode=0o700)
            wheelhouse.mkdir(mode=0o700)
            for _project, _version, filename, payload in definitions:
                (wheelhouse / filename).write_bytes(payload)
            marker = {
                "schema": "myagent.diffusers-wheelhouse-byte-verification.v1",
                "wheelhouse_fingerprint": release_set.wheelhouse_fingerprint,
                "python_version": "3.14",
                "packages": [
                    {
                        "project": item.project,
                        "version": item.version,
                        "filename": item.filename,
                        "size_bytes": item.size_bytes,
                        "expected_sha256": item.sha256,
                        "actual_sha256": item.sha256,
                        "digest_match": True,
                    }
                    for item in sorted(packages, key=lambda value: value.filename)
                ],
                "byte_verification_status": "verified_against_pypi_release_metadata",
                "trust_status": "pypi_release_metadata_only",
                "publisher_identity_verified": False,
                "signed_candidate_bound": False,
                "installable": False,
                "installation_status": "not_installed",
            }
            (wheelhouse / "verification.json").write_text(
                json.dumps(marker, sort_keys=True),
                encoding="utf-8",
            )
            candidate = DiffusersDirectUpstreamCandidate.from_acquired_wheelhouse(
                release_set,
                wheelhouse_root=wheelhouse_root,
                acquisition_result={
                    "wheelhouse_id": release_set.wheelhouse_fingerprint,
                    "byte_verification_status": "verified_against_pypi_release_metadata",
                    "trust_status": "pypi_release_metadata_only",
                    "publisher_identity_verified": False,
                    "signed_candidate_bound": False,
                    "installable": False,
                    "installation_status": "not_installed",
                },
            )
            installer = RuntimeManifestV2Installer(
                app_state_root=state_root,
                runtime_root=runtime_root,
                app_version="0.1.0",
                capabilities=("diffusers-runtime",),
            )
            commands = []

            def fake_command(command, **_kwargs):
                commands.append(command)
                if len(command) >= 4 and command[2:4] == ["-m", "venv"]:
                    venv_root = Path(command[-1])
                    (venv_root / "bin").mkdir(parents=True)
                    python_path = venv_root / "bin" / "python"
                    python_path.write_bytes(b"managed-python")
                    python_path.chmod(0o700)
                    (venv_root / "pyvenv.cfg").write_text(
                        "home = /usr/bin\\ninclude-system-site-packages = false\\n",
                        encoding="utf-8",
                    )

            with (
                patch("agent.inference.runtime_manifest_v2_installer.sys.platform", "darwin"),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.sys.version_info",
                    SimpleNamespace(major=3, minor=14),
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.sys.implementation",
                    SimpleNamespace(name="cpython", version=sys.implementation.version),
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.platform.machine",
                    return_value="arm64",
                ),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.platform.mac_ver",
                    return_value=("15.0", ("", "", ""), "arm64"),
                ),
                patch(
                    "agent.inference.system_profiler.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch.object(
                    installer,
                    "_run_diffusers_command",
                    side_effect=fake_command,
                ),
            ):
                records = installer.install_diffusers_wheelhouse(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                )

            self.assertEqual(commands[0][0], sys.executable)
            self.assertEqual(commands[0][1:5], ["-I", "-m", "venv", "--copies"])
            self.assertEqual(len(records), 1)
            record = records[0]
            self.assertEqual(record.runtime_id, "diffusers")
            self.assertEqual(record.target.backend, "metal")
            self.assertFalse(record.active)
            self.assertEqual(dict(record.installed_packages)["diffusers"], "0.43.0")
            self.assertEqual(
                set(dict(record.installed_packages)),
                {"torch", "diffusers", "transformers", "accelerate"},
            )
            install_command = next(
                command for command in commands if "install" in command
            )
            self.assertIn("--no-index", install_command)
            self.assertIn("--no-deps", install_command)
            self.assertIn("--only-binary=:all:", install_command)
            self.assertTrue(any("check" in command for command in commands))
            smoke_command = next(
                command for command in commands if any(
                    "CogVideoXPipeline" in argument for argument in command
                )
            )
            self.assertTrue(
                any("torch.backends.mps.is_available()" in argument for argument in smoke_command)
            )
            self.assertTrue(
                (runtime_root / record.package_directory / record.entrypoint).is_file()
            )
            registry_records = ManagedRuntimeRegistry(state_root).list()
            self.assertEqual(registry_records, [record])


if __name__ == "__main__":
    unittest.main()
