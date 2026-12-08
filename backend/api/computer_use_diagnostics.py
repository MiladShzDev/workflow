"""Local Desktop-only diagnostic routes; never enter the Computer Use Action lifecycle."""
import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from agent.computer_use.installed_application_catalog import (
    refresh_installed_application_catalog,
)
from agent.computer_use.running_application_diagnostic_service import (
    RunningApplicationDiagnosticError,
    RunningApplicationDiagnosticService,
)
from api.local_client_auth import require_local_desktop_client
from core.agent_container import container

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/computer-use/diagnostics",
    tags=["computer-use-diagnostics"],
    dependencies=[Depends(require_local_desktop_client)],
)
# Shares only the bounded ProcessManager; it does not use the ComputerUseEngine or evidence registry.
diagnostic_service = RunningApplicationDiagnosticService(container.process_manager)
_catalog_refresh_lock = asyncio.Lock()
_catalog_refresh_task: asyncio.Task | None = None


async def _refresh_installed_application_catalog() -> None:
    try:
        count = await asyncio.to_thread(refresh_installed_application_catalog)
    except Exception as exc:  # noqa: BLE001 - background refresh must not escape the local API boundary.
        logger.warning(
            "Local installed application catalog refresh failed (%s)",
            type(exc).__name__,
        )
    else:
        logger.info("Local installed application catalog refresh completed (%s apps)", count)


@router.post("/installed-applications/refresh")
async def refresh_installed_applications(request: Request):
    """Schedule a bounded local bundle-metadata refresh for each Desktop launch."""
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) < 0 or int(content_length) > 2:
                raise HTTPException(status_code=422, detail={"code": "catalog_refresh_request_must_be_empty"})
        except ValueError:
            raise HTTPException(status_code=400, detail={"code": "invalid_content_length"}) from None
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 2:
            raise HTTPException(status_code=422, detail={"code": "catalog_refresh_request_must_be_empty"})
        body.extend(chunk)
    if bytes(body) not in {b"", b"{}"}:
        raise HTTPException(status_code=422, detail={"code": "catalog_refresh_request_must_be_empty"})

    global _catalog_refresh_task
    async with _catalog_refresh_lock:
        already_running = _catalog_refresh_task is not None and not _catalog_refresh_task.done()
        if not already_running:
            _catalog_refresh_task = asyncio.create_task(
                _refresh_installed_application_catalog()
            )
    return JSONResponse(
        status_code=202,
        content={"success": True, "status": "already_running" if already_running else "scheduled"},
        headers={"Cache-Control": "no-store"},
    )


@router.post("/running-applications")
async def diagnose_running_applications(request: Request):
    """Return a local-only inventory after accepting no input or exactly {}."""
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) < 0 or int(content_length) > 2:
                raise HTTPException(status_code=422, detail={"code": "diagnostic_request_must_be_empty"})
        except ValueError:
            raise HTTPException(status_code=400, detail={"code": "invalid_content_length"}) from None
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 2:
            raise HTTPException(
                status_code=422,
                detail={"code": "diagnostic_request_must_be_empty"},
            )
        body.extend(chunk)
        if len(body) > 2:
            raise HTTPException(status_code=422, detail={"code": "diagnostic_request_must_be_empty"})
    if bytes(body) not in {b"", b"{}"}:
        raise HTTPException(status_code=422, detail={"code": "diagnostic_request_must_be_empty"})
    try:
        result = await run_in_threadpool(diagnostic_service.discover)
    except asyncio.CancelledError:
        diagnostic_service.cancel_active()
        raise
    except RunningApplicationDiagnosticError as exc:
        status_code = {
            "unsupported_platform": 501,
            "diagnostic_busy": 409,
            "diagnostic_rate_limited": 429,
        }.get(exc.code, 503)
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
        raise HTTPException(status_code=status_code, detail={"code": exc.code}, headers=headers) from None
    return JSONResponse(content={"success": True, "diagnostic": result}, headers={"Cache-Control": "no-store"})
