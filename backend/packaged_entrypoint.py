"""Frozen-app entry point for the MyAgent local API server and release acceptance.

The regular backend/main.py intentionally only defines the FastAPI application.
PyInstaller starts Uvicorn for normal app launches. The explicit Batch 06 mode
runs inside this same frozen executable so release acceptance exercises the
packaged backend code rather than a source-checkout substitute.
"""
from __future__ import annotations

import sys
from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["--batch06-acceptance"]:
        from scripts.runtime_batch06_acceptance import main as acceptance_main

        return acceptance_main(arguments[1:])

    import uvicorn

    from main import app

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8765,
        log_level="info",
        access_log=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
