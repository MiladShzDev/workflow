from __future__ import annotations

import sys
import types
import unittest
from unittest.mock import patch

from packaged_entrypoint import main


class PackagedEntrypointTests(unittest.TestCase):
    def test_batch06_mode_dispatches_inside_frozen_entrypoint(self):
        with patch(
            "scripts.runtime_batch06_acceptance.main",
            return_value=7,
        ) as acceptance_main:
            result = main([
                "--batch06-acceptance",
                "--operation",
                "recover",
                "--app-bundle",
                "/Applications/MyAgent.app",
                "--app-state-root",
                "/tmp/myagent-state",
                "--app-version",
                "1.2.3",
            ])

        self.assertEqual(result, 7)
        acceptance_main.assert_called_once_with([
            "--operation",
            "recover",
            "--app-bundle",
            "/Applications/MyAgent.app",
            "--app-state-root",
            "/tmp/myagent-state",
            "--app-version",
            "1.2.3",
        ])

    def test_default_mode_starts_uvicorn_with_packaged_app(self):
        uvicorn = types.ModuleType("uvicorn")
        uvicorn.run = unittest.mock.Mock()
        backend_main = types.ModuleType("main")
        backend_main.app = object()

        with (
            patch.dict(sys.modules, {"uvicorn": uvicorn, "main": backend_main}),
        ):
            result = main([])

        self.assertEqual(result, 0)
        uvicorn.run.assert_called_once_with(
            backend_main.app,
            host="127.0.0.1",
            port=8765,
            log_level="info",
            access_log=False,
        )


if __name__ == "__main__":
    unittest.main()
