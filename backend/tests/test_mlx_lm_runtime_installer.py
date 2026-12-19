import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.mlx_lm_pypi_acquisition import (
    MlxLmPyPiReleaseSet,
    MlxLmPyPiWheel,
)
from agent.inference.mlx_lm_runtime_candidate import MlxLmDirectUpstreamCandidate
from agent.inference.mlx_lm_wheelhouse_contract import (
    MlxLmWheelhouseContract,
    MlxLmWheelhousePackage,
)
from agent.inference.runtime_manifest_v2_installer import RuntimeManifestV2Installer
from agent.inference.runtime_registry import ManagedRuntimeRegistry


class MlxLmRuntimeInstallerTests(unittest.TestCase):
    def test_installs_exact_wheelhouse_and_publishes_inactive_metal_record(self):
        root_bytes = b"mlx-lm-wheel-bytes"
        mlx_bytes = b"mlx-native-wheel-bytes"
        root_filename = "mlx_lm-0.32.2-py3-none-any.whl"
        mlx_filename = "mlx-0.32.5-cp311-cp311-macosx_14_0_arm64.whl"
        root_digest = hashlib.sha256(root_bytes).hexdigest()
        mlx_digest = hashlib.sha256(mlx_bytes).hexdigest()

        packages = (
            MlxLmWheelhousePackage(
                project="mlx-lm",
                version="0.32.2",
                filename=root_filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{root_filename}",
                size_bytes=len(root_bytes),
                sha256=root_digest,
                requires_python=">=3.11",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
            MlxLmWheelhousePackage(
                project="mlx",
                version="0.32.5",
                filename=mlx_filename,
                url=f"https://files.pythonhosted.org/packages/aa/bb/{mlx_filename}",
                size_bytes=len(mlx_bytes),
                sha256=mlx_digest,
                requires_python=">=3.10",
                requires_dist=(),
            ),
        )
        contract = MlxLmWheelhouseContract.validate(
            python_version="3.11",
            packages=packages,
        )
        release_set = MlxLmPyPiReleaseSet(
            python_version="3.11",
            wheels=tuple(
                MlxLmPyPiWheel(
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
            wheelhouse_root = state_root / "mlx-lm-wheelhouses"
            wheelhouse = wheelhouse_root / release_set.wheelhouse_fingerprint
            wheelhouse_root.mkdir(mode=0o700)
            wheelhouse.mkdir(mode=0o700)
            (wheelhouse / root_filename).write_bytes(root_bytes)
            (wheelhouse / mlx_filename).write_bytes(mlx_bytes)
            marker = {
                "schema": "myagent.mlx-lm-wheelhouse-byte-verification.v1",
                "wheelhouse_fingerprint": release_set.wheelhouse_fingerprint,
                "python_version": "3.11",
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
            candidate = MlxLmDirectUpstreamCandidate.from_acquired_wheelhouse(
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
                capabilities=("mlx-lm-text-generation",),
            )

            def fake_command(command, **_kwargs):
                if len(command) >= 4 and command[2:4] == ["-m", "venv"]:
                    venv_root = Path(command[-1])
                    (venv_root / "bin").mkdir(parents=True)
                    python_path = venv_root / "bin" / "python"
                    python_path.write_bytes(b"managed-python")
                    python_path.chmod(0o700)
                    (venv_root / "pyvenv.cfg").write_text(
                        "home = /usr/bin\ninclude-system-site-packages = false\n",
                        encoding="utf-8",
                    )

            with (
                patch("agent.inference.runtime_manifest_v2_installer.sys.platform", "darwin"),
                patch(
                    "agent.inference.runtime_manifest_v2_installer.sys.version_info",
                    SimpleNamespace(major=3, minor=11),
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
                    return_value=("14.0", ("", "", ""), "arm64"),
                ),
                patch(
                    "agent.inference.system_profiler.SystemProfiler._metal_support",
                    return_value=True,
                ),
                patch.object(installer, "_run_mlx_lm_command", side_effect=fake_command),
            ):
                records = installer.install_mlx_lm_wheelhouse(
                    candidate=candidate,
                    release_set=release_set,
                    wheelhouse_root=wheelhouse_root,
                )

            self.assertEqual(len(records), 1)
            record = records[0]
            self.assertEqual(record.runtime_id, "mlx-lm")
            self.assertEqual(record.target.backend, "metal")
            self.assertFalse(record.active)
            self.assertEqual(dict(record.installed_packages)["mlx-lm"], "0.32.2")
            self.assertTrue(
                (runtime_root / record.package_directory / record.entrypoint).is_file()
            )
            registry_records = ManagedRuntimeRegistry(state_root).list()
            self.assertEqual(registry_records, [record])


if __name__ == "__main__":
    unittest.main()
