from __future__ import annotations

import asyncio
import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.inference.diffusers_video_runtime_adapter import (
    DiffusersVideoGenerationAdapter,
    DiffusersVideoRuntimeError,
)


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def _fullbox(kind: bytes, payload: bytes) -> bytes:
    return _box(kind, b"\x00" * 4 + payload)


def _mp4(*, frame_count: int = 9) -> bytes:
    ftyp = _box(b"ftyp", b"isom" + struct.pack(">I", 0) + b"isom")
    mdat = _box(b"mdat", b"x" * (frame_count * 10))
    mvhd = _fullbox(
        b"mvhd", struct.pack(">IIII", 0, 0, 1000, frame_count * 125) + b"\x00" * 80
    )
    mdhd = _fullbox(
        b"mdhd", struct.pack(">IIII", 0, 0, 1000, frame_count * 125) + b"\x00" * 4
    )
    hdlr = _fullbox(b"hdlr", struct.pack(">I4s", 0, b"vide") + b"\x00" * 12)
    sample_entry = _box(b"avc1", b"\x00" * 24 + struct.pack(">HH", 64, 48) + b"\x00" * 8)
    stsd = _fullbox(b"stsd", struct.pack(">I", 1) + sample_entry)
    stts = _fullbox(b"stts", struct.pack(">III", 1, frame_count, 125))
    stsz = _fullbox(b"stsz", struct.pack(">II", 10, frame_count))
    stbl = _box(b"stbl", stsd + stts + stsz)
    minf = _box(b"minf", stbl)
    mdia = _box(b"mdia", mdhd + hdlr + minf)
    trak = _box(b"trak", mdia)
    moov = _box(b"moov", mvhd + trak)
    return ftyp + mdat + moov


class _FakeProcess:
    pid = 12345
    returncode = 0

    async def communicate(self):
        return b"", b""


class DiffusersVideoAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addAsyncCleanup(asyncio.to_thread, self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.executable = self.root / "python"
        self.executable.write_text("#!/bin/sh\\n", encoding="utf-8")
        self.executable.chmod(0o755)
        self.model = self.root / "model"
        self.model.mkdir()
        (self.model / "model_index.json").write_text("{}", encoding="utf-8")
        self.adapter = DiffusersVideoGenerationAdapter()

    async def _run(self, payload: bytes):
        async def spawn(*args, **_kwargs):
            Path(args[-2]).write_bytes(payload)
            return _FakeProcess()

        with patch(
            "agent.inference.diffusers_video_runtime_adapter.asyncio.create_subprocess_exec",
            side_effect=spawn,
        ):
            return await self.adapter.generate_video(
                executable=self.executable,
                model_path=self.model,
                prompt="A small boat on a lake",
                options={"num_frames": 9, "fps": 8},
                timeout_seconds=10,
            )

    async def test_returns_mp4_metadata_parsed_from_output(self):
        result = await self._run(_mp4())
        self.assertEqual(result["media_type"], "video/mp4")
        self.assertEqual(result["extension"], ".mp4")
        self.assertEqual((result["width"], result["height"]), (64, 48))
        self.assertEqual(result["frame_count"], 9)
        self.assertAlmostEqual(result["fps"], 8.0)
        self.assertEqual(result["inspection"]["inspection_level"], "container_and_timing")
        self.assertIsNone(result["inspection"]["decoded_frame_count"])

    async def test_rejects_mp4_metadata_that_does_not_match_request(self):
        with self.assertRaises(DiffusersVideoRuntimeError) as raised:
            await self._run(_mp4(frame_count=13))
        self.assertEqual(raised.exception.code, "RESPONSE_INVALID")

    @unittest.skipUnless(os.name == "posix", "process groups require POSIX")
    async def test_cancellation_stops_the_inference_process(self):
        marker = self.root / "active.pid"
        self.executable.write_text(
            f"#!/bin/sh\necho $$ > '{marker}'\nexec sleep 30\n", encoding="utf-8"
        )
        task = asyncio.create_task(self.adapter.generate_video(
            executable=self.executable,
            model_path=self.model,
            prompt="A small boat on a lake",
            options={"num_frames": 9, "fps": 8},
            timeout_seconds=10,
        ))
        for _ in range(500):
            if marker.exists() and marker.read_text().strip():
                break
            await asyncio.sleep(0.01)
        process_id = int(marker.read_text())

        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        with self.assertRaises(ProcessLookupError):
            os.kill(process_id, 0)

if __name__ == "__main__":
    unittest.main()
