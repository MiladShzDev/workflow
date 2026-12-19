import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.comfyui_direct_upstream import (
    _API,
    _REPOSITORY,
    ComfyUIDirectInstallError,
    _run_async,
    install_offline_bundle,
)


class ComfyUIDirectOfflineInstallTests(unittest.TestCase):
    def test_upstream_resolution_uses_official_comfy_org_repository(self):
        self.assertEqual(_REPOSITORY, "Comfy-Org/ComfyUI")
        self.assertEqual(
            _API,
            "https://api.github.com/repos/Comfy-Org/ComfyUI/commits/master",
        )

    def test_source_archive_requires_core_comfyui_layout(self):
        import zipfile

        from agent.inference.comfyui_direct_upstream import _safe_extract

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.zip"
            with zipfile.ZipFile(archive, "w") as source:
                source.writestr("ComfyUI-revision/requirements.txt", "torch\n")
                source.writestr("ComfyUI-revision/main.py", "print('ComfyUI')\n")
            destination = root / "extracted"
            destination.mkdir()
            with self.assertRaisesRegex(
                ComfyUIDirectInstallError, "comfyui_source_archive_incomplete"
            ):
                _safe_extract(archive, destination)

    def test_source_archive_rejects_symlink_members(self):
        import stat
        import zipfile

        from agent.inference.comfyui_direct_upstream import _safe_extract

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.zip"
            link = zipfile.ZipInfo("ComfyUI-revision/main.py")
            link.create_system = 3
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(archive, "w") as source:
                source.writestr(link, "../../outside.py")
            destination = root / "extracted"
            destination.mkdir()
            with self.assertRaisesRegex(
                ComfyUIDirectInstallError, "comfyui_source_archive_invalid"
            ):
                _safe_extract(archive, destination)

    def test_source_archive_rejects_case_insensitive_path_collisions(self):
        import zipfile

        from agent.inference.comfyui_direct_upstream import _safe_extract

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.zip"
            with zipfile.ZipFile(archive, "w") as source:
                source.writestr("ComfyUI-revision/main.py", "pass\n")
                source.writestr("ComfyUI-revision/MAIN.py", "pass\n")
            destination = root / "extracted"
            destination.mkdir()
            with self.assertRaisesRegex(
                ComfyUIDirectInstallError, "comfyui_source_archive_invalid"
            ):
                _safe_extract(archive, destination)

    def test_install_rejects_bundle_digest_mismatch_before_staging(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / "bundle.zip"
            bundle.write_bytes(b"not-the-reviewed-bundle")
            runtime = root / "runtimes" / "comfyui"
            fake_sys = SimpleNamespace(
                implementation=SimpleNamespace(name="cpython"),
                version_info=(3, 13),
                executable="/usr/bin/python3",
            )
            with (
                patch("agent.inference.comfyui_direct_upstream.sys", fake_sys),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.system",
                    return_value="Darwin",
                ),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.machine",
                    return_value="arm64",
                ),
                self.assertRaisesRegex(
                    ComfyUIDirectInstallError,
                    "comfyui_bundle_digest_or_path_invalid",
                ),
            ):
                install_offline_bundle(
                    bundle,
                    runtime,
                    expected_bundle_sha256=hashlib.sha256(b"different").hexdigest(),
                )
            self.assertFalse(runtime.exists())

    def test_install_publishes_main_entrypoint_expected_by_process_launch_plan(self):
        import json
        import zipfile

        from agent.inference.comfyui_direct_upstream import _sha

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_zip = root / "source.zip"
            with zipfile.ZipFile(source_zip, "w") as source:
                source.writestr("ComfyUI-revision/requirements.txt", "torch\n")
                source.writestr("ComfyUI-revision/main.py", "print('ComfyUI')\n")
                source.writestr("ComfyUI-revision/nodes.py", "# core nodes\n")
                source.writestr("ComfyUI-revision/comfy/__init__.py", "")
            wheel = b"test-wheel-payload"
            wheel_sha = hashlib.sha256(wheel).hexdigest()
            manifest = {
                "schema": "myagent.comfyui.offline-bundle.v1",
                "repository": "https://github.com/Comfy-Org/ComfyUI",
                "commit": "a" * 40,
                "python": "3.13",
                "target": "darwin-arm64-metal",
                "source_archive_sha256": _sha(source_zip),
                "wheels": [
                    {"name": "torch_test.whl", "size": len(wheel), "sha256": wheel_sha}
                ],
            }
            bundle = root / "bundle.zip"
            with zipfile.ZipFile(
                bundle, "w", compression=zipfile.ZIP_STORED
            ) as archive:
                archive.writestr("bundle.json", json.dumps(manifest))
                archive.write(source_zip, "source.zip")
                archive.writestr("wheelhouse/torch_test.whl", wheel)

            fake_sys = SimpleNamespace(
                implementation=SimpleNamespace(name="cpython"),
                version_info=(3, 13),
                executable="/usr/bin/python3",
            )

            commands = []

            def fake_run(args, *, cwd=None, timeout=7200):
                commands.append(args)
                if args[1:3] == ["-m", "venv"]:
                    python = Path(args[-1]) / "bin" / "python"
                    python.parent.mkdir(parents=True)
                    python.write_text("#!/bin/sh\nexit 0\n")
                    python.chmod(0o700)

            runtime = root / "runtimes" / "comfyui"
            with (
                patch("agent.inference.comfyui_direct_upstream.sys", fake_sys),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.system",
                    return_value="Darwin",
                ),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.machine",
                    return_value="arm64",
                ),
                patch(
                    "agent.inference.comfyui_direct_upstream._run", side_effect=fake_run
                ),
            ):
                result = install_offline_bundle(
                    bundle,
                    runtime,
                    expected_bundle_sha256=_sha(bundle),
                )

            self.assertEqual(
                result["entrypoint"], str(runtime / "venv" / "bin" / "python")
            )
            self.assertTrue((runtime / "main.py").is_file())
            launcher_source = (runtime / "main.py").read_text(encoding="utf-8")
            self.assertIn("ComfyUI", launcher_source)
            compile(launcher_source, str(runtime / "main.py"), "exec")
            self.assertTrue((runtime / "ComfyUI" / "main.py").is_file())
            self.assertTrue(
                any(args[1:3] == ["-m", "pip"] and "check" in args for args in commands)
            )
            self.assertTrue(
                any("-c" in args and "torchvision" in args[-1] for args in commands)
            )

            failed_runtime = root / "runtimes" / "comfyui-mps-failed"

            def fail_mps_probe(args, *, cwd=None, timeout=7200):
                if args[1:3] == ["-m", "venv"]:
                    python = Path(args[-1]) / "bin" / "python"
                    python.parent.mkdir(parents=True)
                    python.write_text("#!/bin/sh\nexit 0\n")
                    python.chmod(0o700)
                elif "-c" in args and "torchvision" in args[-1]:
                    raise ComfyUIDirectInstallError("comfyui_command_failed")

            with (
                patch("agent.inference.comfyui_direct_upstream.sys", fake_sys),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.system",
                    return_value="Darwin",
                ),
                patch(
                    "agent.inference.comfyui_direct_upstream.platform.machine",
                    return_value="arm64",
                ),
                patch(
                    "agent.inference.comfyui_direct_upstream._run",
                    side_effect=fail_mps_probe,
                ),
                self.assertRaisesRegex(
                    ComfyUIDirectInstallError, "comfyui_mps_qualification_failed"
                ),
            ):
                install_offline_bundle(
                    bundle,
                    failed_runtime,
                    expected_bundle_sha256=_sha(bundle),
                )
            self.assertFalse(failed_runtime.exists())


class ComfyUIDirectAsyncAcquisitionTests(unittest.IsolatedAsyncioTestCase):
    async def test_dependency_runner_drains_output_and_reports_bounded_activity(self):
        class Stream:
            def __init__(self):
                self.lines = iter([b"Collecting package\n", b"Downloading wheel\n"])

            def __aiter__(self):
                return self

            async def __anext__(self):
                try:
                    return next(self.lines)
                except StopIteration:
                    raise StopAsyncIteration

        class Process:
            stdout = Stream()
            returncode = 0

            async def wait(self):
                return 0

        events = []

        async def spawn(*args, **kwargs):
            self.assertEqual(args[1:3], ("-m", "pip"))
            return Process()

        with patch(
            "agent.inference.comfyui_direct_upstream.asyncio.create_subprocess_exec",
            side_effect=spawn,
        ):
            await _run_async(
                ["python", "-m", "pip", "download"], progress_callback=events.append
            )

        self.assertEqual(
            events,
            [{"stage": "downloading_dependencies", "completed": 1, "total": 0}],
        )

    async def test_dependency_runner_rejects_nonzero_exit(self):
        class Stream:
            def __aiter__(self):
                return self

            async def __anext__(self):
                raise StopAsyncIteration

        class Process:
            stdout = Stream()
            returncode = 23

            async def wait(self):
                return 23

        async def spawn(*args, **kwargs):
            return Process()

        with (
            patch(
                "agent.inference.comfyui_direct_upstream.asyncio.create_subprocess_exec",
                side_effect=spawn,
            ),
            self.assertRaisesRegex(
                ComfyUIDirectInstallError, "comfyui_dependency_download_failed"
            ),
        ):
            await _run_async(["python", "-m", "pip", "download"])


if __name__ == "__main__":
    unittest.main()
