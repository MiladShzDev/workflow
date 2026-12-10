"""Pinned, application-managed FFmpeg conversion for Chat video assets.

The bundled executable is resolved only from the pinned imageio-ffmpeg wheel.
System PATH and IMAGEIO_FFMPEG_EXE overrides are intentionally ignored.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import platform
import re
import signal
import stat
import tempfile
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any, Literal

from imageio_ffmpeg._definitions import FNAME_PER_PLATFORM
from imageio_ffmpeg._definitions import __version__ as PACKAGE_VERSION

from agent.inference.video_output_inspector import (
    MAX_VIDEO_OUTPUT_BYTES,
    VideoOutputInspectionError,
    inspect_video_output,
)

FFMPEG_PACKAGE_VERSION = "0.8.1"
FFMPEG_BINARY_VERSION = "9.0"
FFMPEG_MACOS_ARM64_SHA256 = "591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e"
MAX_TRANSCODE_SECONDS = 300
MAX_PROBE_OUTPUT_BYTES = 64 * 1024
logger = logging.getLogger(__name__)


class VideoTranscodeError(RuntimeError):
    """Stable, non-sensitive failure from the managed video conversion boundary."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _target_args(container: str, codec: str) -> tuple[str, ...]:
    if container == "avi" and codec == "mjpeg":
        return ("-c:v", "mjpeg", "-q:v", "2", "-pix_fmt", "yuvj420p", "-f", "avi")
    if container == "mp4" and codec == "h264":
        return (
            "-vf", "scale=out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-tag:v", "avc1", "-movflags", "+faststart", "-f", "mp4",
        )
    if container == "mp4" and codec == "h265_main10":
        return (
            "-c:v", "libx265", "-preset", "medium", "-crf", "20",
            "-profile:v", "main10", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1",
            "-x265-params", "pools=2:frame-threads=1",
            "-movflags", "+faststart", "-f", "mp4",
        )
    raise VideoTranscodeError("VIDEO_OUTPUT_FORMAT_CODEC_UNSUPPORTED")


def _verify_probe_line(line: str, codec: str) -> tuple[str, int, str]:
    if codec == "h264":
        valid = (
            re.search(r"Video:\s*h264\b", line)
            and re.search(r"\(\s*High(?:\s|,|\))", line, re.IGNORECASE)
            and re.search(r",\s*yuv420p(?:\s|,|\()", line)
            and "yuv420p10le" not in line
        )
        if not valid:
            safe_line = "".join(char if char.isprintable() else " " for char in line)[:512]
            logger.warning("Rejected H.264 FFmpeg probe stream descriptor: %s", safe_line)
            raise VideoTranscodeError("VIDEO_OUTPUT_CODEC_VALIDATION_FAILED")
        profile = "High"
        pixel_format = "yuv420p"
        bit_depth = 8
    elif codec == "h265_main10":
        valid = re.search(r"Video:\s*hevc\s*\(Main 10\)", line) and "yuv420p10le" in line
        if not valid:
            raise VideoTranscodeError("VIDEO_OUTPUT_CODEC_VALIDATION_FAILED")
        profile = "Main 10"
        pixel_format = "yuv420p10le"
        bit_depth = 10
    else:
        valid = re.search(r"Video:\s*mjpeg\b", line) and "yuvj420p" in line
        if not valid:
            raise VideoTranscodeError("VIDEO_OUTPUT_CODEC_VALIDATION_FAILED")
        profile = "MJPEG"
        pixel_format = "yuvj420p"
        bit_depth = 8
    return pixel_format, bit_depth, profile


async def _read_limited(stream: asyncio.StreamReader, limit: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await stream.read(8192):
        total += len(chunk)
        if total > limit:
            raise VideoTranscodeError("VIDEO_FFMPEG_OUTPUT_LIMIT_EXCEEDED")
        chunks.append(chunk)
    return b"".join(chunks)


async def _terminate(process: asyncio.subprocess.Process) -> None:
    if process.returncode is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        await process.wait()
        return
    try:
        await asyncio.wait_for(process.wait(), timeout=5)
        return
    except TimeoutError:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    await process.wait()


async def _run(
    executable: Path,
    arguments: tuple[str, ...],
    *,
    timeout: int,
    capture_limit: int = MAX_PROBE_OUTPUT_BYTES,
) -> tuple[int, bytes, bytes]:
    try:
        process = await asyncio.create_subprocess_exec(
            str(executable),
            *arguments,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as exc:
        raise VideoTranscodeError("VIDEO_FFMPEG_LAUNCH_FAILED") from exc
    assert process.stdout is not None and process.stderr is not None
    try:
        returncode, stdout, stderr = await asyncio.wait_for(
            asyncio.gather(
                process.wait(),
                _read_limited(process.stdout, capture_limit),
                _read_limited(process.stderr, capture_limit),
            ),
            timeout=timeout,
        )
        return returncode, stdout, stderr
    except asyncio.CancelledError:
        await _terminate(process)
        raise
    except TimeoutError as exc:
        await _terminate(process)
        raise VideoTranscodeError("VIDEO_FFMPEG_TIMEOUT") from exc
    except BaseException:
        await _terminate(process)
        raise


def _managed_ffmpeg_resource():
    if platform.system() != "Darwin" or platform.machine().lower() not in {"arm64", "aarch64"}:
        raise VideoTranscodeError("VIDEO_FFMPEG_HOST_UNSUPPORTED")
    if PACKAGE_VERSION != FFMPEG_PACKAGE_VERSION:
        raise VideoTranscodeError("VIDEO_FFMPEG_PACKAGE_VERSION_MISMATCH")
    filename = FNAME_PER_PLATFORM.get("macos-aarch64")
    if not filename:
        raise VideoTranscodeError("VIDEO_FFMPEG_BINARY_UNAVAILABLE")
    return files("imageio_ffmpeg.binaries").joinpath(filename)


async def transcode_video_output(
    data: bytes,
    *,
    source_media_type: str,
    output_container: Literal["mp4", "avi"],
    output_codec: Literal["h264", "h265_main10", "mjpeg"],
    expected_width: int,
    expected_height: int,
    expected_frame_count: int,
    expected_fps: int,
    cpu_threads: int = 2,
) -> dict[str, Any]:
    """Convert one bounded adapter output and verify the final container/codec.

    The child is request-owned, shell-free, process-group cancellable and always
    reaped before the private temporary directory is removed.
    """
    target_args = _target_args(output_container, output_codec)
    if type(cpu_threads) is not int or not 1 <= cpu_threads <= 64:
        raise VideoTranscodeError("VIDEO_TRANSCODE_THREAD_BUDGET_INVALID")
    try:
        source = await asyncio.to_thread(
            inspect_video_output, data, media_type=source_media_type
        )
    except VideoOutputInspectionError as exc:
        raise VideoTranscodeError("VIDEO_SOURCE_INSPECTION_FAILED") from exc
    if (
        source["width"] != expected_width
        or source["height"] != expected_height
        or source["frame_count"] != expected_frame_count
        or abs(float(source["fps"]) - expected_fps) > 0.01
    ):
        raise VideoTranscodeError("VIDEO_SOURCE_PROFILE_MISMATCH")

    resource = _managed_ffmpeg_resource()
    with as_file(resource) as binary:
        executable = Path(binary)
        try:
            info = executable.lstat()
        except OSError as exc:
            raise VideoTranscodeError("VIDEO_FFMPEG_BINARY_UNAVAILABLE") from exc
        if (
            not stat.S_ISREG(info.st_mode)
            or executable.is_symlink()
            or not os.access(executable, os.X_OK)
            or not 1 <= info.st_size <= 100 * 1024 * 1024
        ):
            raise VideoTranscodeError("VIDEO_FFMPEG_BINARY_INVALID")
        digest_value = await asyncio.to_thread(
            lambda: hashlib.sha256(executable.read_bytes()).hexdigest()
        )
        if digest_value != FFMPEG_MACOS_ARM64_SHA256:
            raise VideoTranscodeError("VIDEO_FFMPEG_BINARY_DIGEST_MISMATCH")

        version_code, version_out, version_err = await _run(
            executable, ("-hide_banner", "-version"), timeout=10
        )
        version_text = (version_out + version_err).decode("utf-8", errors="replace")
        first_line = version_text.splitlines()[:1]
        if version_code != 0 or not first_line or not first_line[0].startswith(
            f"ffmpeg version {FFMPEG_BINARY_VERSION}"
        ):
            raise VideoTranscodeError("VIDEO_FFMPEG_BINARY_VERSION_MISMATCH")

        encoder_code, encoder_out, encoder_err = await _run(
            executable, ("-hide_banner", "-encoders"), timeout=15
        )
        required_encoder = {
            "h264": "libx264",
            "h265_main10": "libx265",
            "mjpeg": "mjpeg",
        }[output_codec]
        if encoder_code != 0 or not re.search(
            rf"\b{re.escape(required_encoder)}\b",
            (encoder_out + encoder_err).decode("utf-8", errors="replace"),
        ):
            raise VideoTranscodeError("VIDEO_FFMPEG_ENCODER_UNAVAILABLE")

        with tempfile.TemporaryDirectory(prefix="myagent-video-transcode-") as directory:
            root = Path(directory)
            source_path = root / ("source.avi" if source["container"] == "avi" else "source.mp4")
            output_path = root / ("output.avi" if output_container == "avi" else "output.mp4")
            source_path.write_bytes(data)
            effective_target_args = tuple(
                f"pools={cpu_threads}:frame-threads=1" if item == "pools=2:frame-threads=1" else item
                for item in target_args
            )
            command = (
                "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
                "-i", str(source_path), "-map", "0:v:0", "-an", "-sn", "-dn",
                "-map_metadata", "-1", "-map_chapters", "-1", "-fps_mode", "passthrough",
                "-threads", str(cpu_threads), *effective_target_args, str(output_path),
            )
            conversion_code, _, _ = await _run(
                executable, command, timeout=MAX_TRANSCODE_SECONDS
            )
            if conversion_code != 0:
                raise VideoTranscodeError("VIDEO_TRANSCODE_FAILED")
            try:
                output_info = output_path.lstat()
                if (
                    not stat.S_ISREG(output_info.st_mode)
                    or output_path.is_symlink()
                    or not 16 <= output_info.st_size <= MAX_VIDEO_OUTPUT_BYTES
                ):
                    raise OSError("output_bounds_invalid")
                output_bytes = output_path.read_bytes()
            except OSError as exc:
                raise VideoTranscodeError("VIDEO_TRANSCODE_OUTPUT_INVALID") from exc

            media_type = "video/mp4" if output_container == "mp4" else "video/x-msvideo"
            try:
                inspection = await asyncio.to_thread(
                    inspect_video_output, output_bytes, media_type=media_type
                )
            except VideoOutputInspectionError as exc:
                raise VideoTranscodeError("VIDEO_TRANSCODE_OUTPUT_INVALID") from exc
            expected_sample_codec = {
                "h264": {"avc1", "avc3"},
                "h265_main10": {"hvc1", "hev1"},
                "mjpeg": {"MJPG"},
            }[output_codec]
            if (
                inspection["container"] != output_container
                or inspection["codec"] not in expected_sample_codec
                or inspection["width"] != expected_width
                or inspection["height"] != expected_height
                or inspection["frame_count"] != expected_frame_count
                or abs(float(inspection["fps"]) - expected_fps) > 0.01
            ):
                raise VideoTranscodeError("VIDEO_TRANSCODE_OUTPUT_PROFILE_MISMATCH")

            probe_code, probe_stdout, probe_stderr = await _run(
                executable,
                (
                    "-hide_banner", "-nostdin", "-i", str(output_path),
                    "-map", "0:v:0", "-frames:v", "1", "-f", "null", "-",
                ),
                timeout=60,
            )
            log = (probe_stdout + probe_stderr).decode("utf-8", errors="replace")
            expected_probe_codec = {
                "h264": r"Video:\s*h264\b",
                "h265_main10": r"Video:\s*hevc\b",
                "mjpeg": r"Video:\s*mjpeg\b",
            }[output_codec]
            video_lines = [
                line for line in log.splitlines()
                if re.search(expected_probe_codec, line)
            ]
            if probe_code != 0 or len(video_lines) != 1:
                raise VideoTranscodeError("VIDEO_TRANSCODE_DECODE_FAILED")
            pixel_format, bit_depth, profile = _verify_probe_line(
                video_lines[0], output_codec
            )
            inspection = {
                **inspection,
                "pixel_format": pixel_format,
                "bit_depth": bit_depth,
                "codec_profile": profile,
            }
            return {
                "bytes": output_bytes,
                "media_type": media_type,
                "extension": ".mp4" if output_container == "mp4" else ".avi",
                "inspection": inspection,
                "post_processing": "transcoded",
            }
