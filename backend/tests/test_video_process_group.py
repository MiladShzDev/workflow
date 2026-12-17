"""Cancellation must reap the whole request-owned process group, not only its leader."""

from __future__ import annotations

import asyncio
import os
import signal
import sys
import tempfile
import unittest
from pathlib import Path

from agent.inference.video_process_group import terminate_process_group

# The leader exits on SIGTERM; its child ignores SIGTERM and keeps the group alive.
_CHILD = (
    "import os, signal, sys, time\n"
    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
    "open(sys.argv[1], 'w').write(str(os.getpid()))\n"
    "time.sleep(60)\n"
)
_LEADER = (
    "import subprocess, sys, time\n"
    f"subprocess.Popen([sys.executable, '-c', {_CHILD!r}, sys.argv[1]])\n"
    "time.sleep(60)\n"
)


def _running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        # An orphan awaiting its reaper is dead, although its PID still exists.
        status = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return True
    return status.rsplit(")", 1)[1].split()[0] != "Z"


@unittest.skipUnless(os.name == "posix", "process groups require POSIX")
class TerminateProcessGroupTests(unittest.IsolatedAsyncioTestCase):
    async def _spawn(self) -> tuple[asyncio.subprocess.Process, int]:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        marker = Path(temp.name) / "child.pid"
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-c", _LEADER, str(marker), start_new_session=True
        )
        self.addCleanup(self._kill_group, process.pid)
        for _ in range(500):
            if marker.exists() and marker.read_text():
                return process, int(marker.read_text())
            await asyncio.sleep(0.01)
        self.fail("child process did not start")

    @staticmethod
    def _kill_group(pgid: int) -> None:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    async def _assert_stopped(self, pid: int) -> None:
        for _ in range(200):
            if not _running(pid):
                return
            await asyncio.sleep(0.01)
        self.fail("group member survived termination")

    async def test_kills_descendant_that_ignores_sigterm_after_leader_exits(self):
        process, child = await self._spawn()

        await terminate_process_group(process, grace_seconds=0.2)

        self.assertIsNotNone(process.returncode)
        await self._assert_stopped(child)

    async def test_repeated_cancellation_does_not_abandon_the_group(self):
        process, child = await self._spawn()
        cleanup = asyncio.create_task(
            terminate_process_group(process, grace_seconds=0.3)
        )
        await asyncio.sleep(0.05)
        cleanup.cancel()
        await asyncio.sleep(0.05)
        cleanup.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await cleanup
        self.assertIsNotNone(process.returncode)
        await self._assert_stopped(child)
