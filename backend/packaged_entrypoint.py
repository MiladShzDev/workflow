"""Frozen-app entry point for the MyAgent local API server.

The regular backend/main.py intentionally only defines the FastAPI application.
PyInstaller must start Uvicorn explicitly, otherwise the bundled executable exits
successfully without opening the readiness endpoint expected by the desktop app.
"""
import uvicorn

from main import app


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8765,
        log_level="info",
        access_log=False,
    )
