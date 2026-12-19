import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent.inference.comfyui_direct_upstream import (
    ComfyUIDirectInstallError,
    install_offline_bundle,
)


class ComfyUIDirectOfflineInstallTests(unittest.TestCase):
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
                patch("agent.inference.comfyui_direct_upstream.platform.system", return_value="Darwin"),
                patch("agent.inference.comfyui_direct_upstream.platform.machine", return_value="arm64"),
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


if __name__ == "__main__":
    unittest.main()
