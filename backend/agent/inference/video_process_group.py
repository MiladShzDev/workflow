"""Bounded termination of a request-owned video subprocess group."""

from __future__ import annotations

import asyncio
import logging
import os
import signal

logger = logging.getLogger(__name__)

_POLL_SECONDS = 0.02


def _group_exists(pgid: int) -> bool:
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # Some platforms report this while only unreaped members remain.
        return True
    return True


async def _wait_until_group_exits(
    process: asyncio.subprocess.Process, timeout: float
) -> bool:
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while process.returncode is None or _group_exists(process.pid):
        if loop.time() >= deadline:
            return False
        await asyncio.sleep(_POLL_SECONDS)
    return True


async def _terminate(
    process: asyncio.subprocess.Process, grace_seconds: float
) -> None:
    for signum in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, signum)
        except (ProcessLookupError, PermissionError):
            pass
        if await _wait_until_group_exits(process, grace_seconds):
            return
    logger.warning("Video process group was not confirmed gone after SIGKILL")
    await process.wait()


async def terminate_process_group(
    process: asyncio.subprocess.Process, *, grace_seconds: float = 5.0
) -> None:
    """Stop every member of the group led by ``process`` and reap the leader.

    ``process`` must have been started with ``start_new_session=True``. Members
    that outlive the leader are escalated to SIGKILL, and cancellation of the
    caller is deferred until cleanup has finished. A descendant that created
    its own session is outside this group and is not covered.
    """
    cleanup = asyncio.create_task(_terminate(process, grace_seconds))
    cancelled = False
    while not cleanup.done():
        try:
            await asyncio.shield(cleanup)
        except asyncio.CancelledError:
            cancelled = True
    cleanup.result()
    if cancelled:
        raise asyncio.CancelledError
