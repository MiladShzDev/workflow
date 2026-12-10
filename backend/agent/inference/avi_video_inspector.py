"""Bounded AVI parsing and frame-level inspection for generated video output."""
from __future__ import annotations

import io
import struct
from collections.abc import Iterator

from PIL import Image, ImageStat


class AviVideoInspectionError(ValueError):
    """The AVI container or its decoded video frames are inconsistent."""


MAX_VIDEO_FRAMES = 121
MAX_FRAME_DIMENSION = 1280
MAX_FRAME_BYTES = 16 * 1024 * 1024
_NEAR_UNIFORM_STDDEV = 5.0


def _chunks(data: bytes, start: int, end: int) -> Iterator[tuple[bytes, int, int]]:
    position = start
    while position < end:
        if end - position < 8:
            raise AviVideoInspectionError("avi_chunk_header_truncated")
        tag, size = struct.unpack_from("<4sI", data, position)
        payload_start = position + 8
        payload_end = payload_start + size
        if payload_end > end:
            raise AviVideoInspectionError("avi_chunk_out_of_bounds")
        yield tag, payload_start, payload_end
        position = payload_end + (size & 1)
        if position > end:
            raise AviVideoInspectionError("avi_chunk_padding_out_of_bounds")
    if position != end:
        raise AviVideoInspectionError("avi_chunk_alignment_invalid")


def inspect_avi_video(data: bytes) -> dict[str, int | float | str | bool]:
    """Validate AVI timing and decode every bounded MJPEG frame.

    Frame timestamps are derived from the AVI stream's rational time base.
    Pixel statistics are diagnostic signals only; they do not claim perceptual
    quality or reject a near-uniform image by themselves.
    """
    if not isinstance(data, bytes) or len(data) < 12 or data[:4] != b"RIFF":
        raise AviVideoInspectionError("avi_riff_header_invalid")
    riff_size = struct.unpack_from("<I", data, 4)[0]
    riff_end = 8 + riff_size
    if riff_size < 4 or riff_end != len(data) or data[8:12] != b"AVI ":
        raise AviVideoInspectionError("avi_riff_bounds_invalid")

    main_headers: list[tuple[int, int, int, int]] = []
    video_streams: list[tuple[int, int, int, int, int, int, int]] = []
    stream_formats: dict[int, tuple[str, int, int]] = {}
    frame_payloads: list[tuple[int, int]] = []
    stream_list_count = 0
    chunks_seen = 0

    def walk(
        start: int,
        end: int,
        list_kind: bytes | None = None,
        depth: int = 0,
        stream_index: int | None = None,
    ) -> None:
        nonlocal chunks_seen, stream_list_count
        if depth > 8:
            raise AviVideoInspectionError("avi_list_nesting_exceeded")
        for tag, payload_start, payload_end in _chunks(data, start, end):
            chunks_seen += 1
            if chunks_seen > 100_000:
                raise AviVideoInspectionError("avi_chunk_count_exceeded")
            payload_size = payload_end - payload_start
            if tag == b"LIST":
                if payload_size < 4:
                    raise AviVideoInspectionError("avi_list_header_invalid")
                child_kind = data[payload_start:payload_start + 4]
                child_stream_index = stream_index
                if child_kind == b"strl":
                    child_stream_index = stream_list_count
                    stream_list_count += 1
                if child_kind in (b"hdrl", b"strl", b"movi", b"rec "):
                    walk(
                        payload_start + 4,
                        payload_end,
                        child_kind,
                        depth + 1,
                        child_stream_index,
                    )
            elif tag == b"avih" and list_kind == b"hdrl":
                if payload_size < 56:
                    raise AviVideoInspectionError("avi_main_header_truncated")
                values = struct.unpack_from("<14I", data, payload_start)
                main_headers.append((values[0], values[4], values[8], values[9]))
            elif (
                list_kind in (b"movi", b"rec ")
                and len(tag) == 4
                and tag[:2].isascii()
                and tag[:2].isdigit()
                and tag[2:] in (b"db", b"dc")
            ):
                stream_number = int(tag[:2].decode("ascii"))
                if stream_number == 0:
                    frame_payloads.append((payload_start, payload_end))
                    if len(frame_payloads) > MAX_VIDEO_FRAMES:
                        raise AviVideoInspectionError("avi_video_frame_count_exceeded")
            elif tag == b"strh" and list_kind == b"strl":
                if payload_size < 56 or stream_index is None:
                    raise AviVideoInspectionError("avi_stream_header_truncated")
                values = struct.unpack_from("<4s4sIHH8I4h", data, payload_start)
                if values[0] == b"vids":
                    scale, rate, start, length = values[6], values[7], values[8], values[9]
                    width = values[15] - values[13]
                    height = values[16] - values[14]
                    if scale <= 0 or rate <= 0 or length <= 0:
                        raise AviVideoInspectionError("avi_video_timing_invalid")
                    video_streams.append((stream_index, scale, rate, start, length, width, height))
            elif tag == b"strf" and list_kind == b"strl":
                if payload_size < 40 or stream_index is None:
                    raise AviVideoInspectionError("avi_stream_format_truncated")
                header_size, width, height, planes, bit_count, compression = (
                    struct.unpack_from("<IiiHH4s", data, payload_start)
                )
                if (
                    header_size < 40
                    or planes != 1
                    or bit_count not in {0, 24, 32}
                    or width == 0
                    or height == 0
                ):
                    raise AviVideoInspectionError("avi_stream_format_invalid")
                codec = compression.decode("ascii", errors="replace").strip("\x00 ")
                stream_formats[stream_index] = (codec, abs(width), abs(height))

    walk(12, riff_end)
    if len(main_headers) != 1 or len(video_streams) != 1:
        raise AviVideoInspectionError("avi_video_stream_ambiguous")

    microseconds_per_frame, total_frames, width, height = main_headers[0]
    stream_index, scale, rate, stream_start, stream_frames, stream_width, stream_height = video_streams[0]
    stream_format = stream_formats.get(stream_index)
    if stream_format is None:
        raise AviVideoInspectionError("avi_video_format_missing")
    codec, format_width, format_height = stream_format
    if (
        total_frames <= 0 or total_frames > MAX_VIDEO_FRAMES
        or width <= 0 or height <= 0
        or width > MAX_FRAME_DIMENSION or height > MAX_FRAME_DIMENSION
        or stream_index != 0
        or stream_start != 0
        or total_frames != stream_frames
        or len(frame_payloads) != stream_frames
        or abs(microseconds_per_frame - (1_000_000 * scale + rate // 2) // rate) > 1
        or stream_width < 0 or stream_height < 0
        or (stream_width > 0 and stream_width != width)
        or (stream_height > 0 and stream_height != height)
        or format_width != width or format_height != height
        or codec not in {"MJPG", "JPEG"}
        or microseconds_per_frame <= 0
    ):
        raise AviVideoInspectionError("avi_header_metadata_inconsistent")

    luma_means: list[float] = []
    luma_variances: list[float] = []
    rgb_means: list[tuple[float, float, float]] = []
    rgb_variances: list[tuple[float, float, float]] = []
    blank_frames = 0
    for frame_start, frame_end in frame_payloads:
        if frame_end - frame_start > MAX_FRAME_BYTES:
            raise AviVideoInspectionError("avi_video_frame_too_large")
        frame_data = data[frame_start:frame_end]
        try:
            with Image.open(io.BytesIO(frame_data)) as frame:
                if frame.format != "JPEG" or frame.size != (width, height):
                    raise AviVideoInspectionError("avi_video_frame_format_mismatch")
                frame.load()
                grayscale = frame.convert("L")
                rgb_frame = frame.convert("RGB")
                luma_statistics = ImageStat.Stat(grayscale)
                rgb_statistics = ImageStat.Stat(rgb_frame)
                mean_luma = float(luma_statistics.mean[0])
                variance = float(luma_statistics.var[0])
                if (mean_luma <= 1.0 or mean_luma >= 254.0) and variance == 0.0:
                    blank_frames += 1
                luma_means.append(mean_luma)
                luma_variances.append(variance)
                rgb_means.append(tuple(float(value) for value in rgb_statistics.mean))
                rgb_variances.append(tuple(float(value) for value in rgb_statistics.var))
                grayscale.close()
                rgb_frame.close()
        except AviVideoInspectionError:
            raise
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
            raise AviVideoInspectionError("avi_video_frame_decode_failed") from exc

    if len(luma_means) != stream_frames or not luma_means:
        raise AviVideoInspectionError("avi_video_frame_decode_incomplete")

    mean_luma = sum(luma_means) / len(luma_means)
    mean_variance = sum(luma_variances) / len(luma_variances)
    mean_rgb = tuple(
        sum(values[channel] for values in rgb_means) / len(rgb_means)
        for channel in range(3)
    )
    mean_rgb_variance = tuple(
        sum(values[channel] for values in rgb_variances) / len(rgb_variances)
        for channel in range(3)
    )
    near_uniform_frames = sum(
        sum(channel_variances) / 3 < _NEAR_UNIFORM_STDDEV**2
        for channel_variances in rgb_variances
    )
    near_uniform_ratio = near_uniform_frames / stream_frames
    gray_near_uniform = (
        96.0 <= mean_luma <= 160.0 and near_uniform_ratio >= 0.9
    )
    visual_signal = (
        "blank_or_near_uniform" if blank_frames == stream_frames
        else "gray_near_uniform" if gray_near_uniform
        else "near_uniform" if near_uniform_ratio >= 0.9
        else "varied"
    )

    timestamp_start = 0.0
    timestamp_interval = scale / rate
    timestamp_end = (stream_frames - 1) * timestamp_interval
    duration = stream_frames * timestamp_interval
    return {
        "width": width,
        "height": height,
        "frame_count": stream_frames,
        "fps_numerator": rate,
        "fps_denominator": scale,
        "duration_numerator": stream_frames * scale,
        "duration_denominator": rate,
        "codec": codec,
        "decoded_frame_count": len(luma_means),
        "timestamp_start_seconds": timestamp_start,
        "timestamp_end_seconds": timestamp_end,
        "timestamp_interval_seconds": timestamp_interval,
        "timestamp_monotonic": True,
        "mean_luma": mean_luma,
        "mean_luma_variance": mean_variance,
        "mean_red": mean_rgb[0],
        "mean_green": mean_rgb[1],
        "mean_blue": mean_rgb[2],
        "mean_red_variance": mean_rgb_variance[0],
        "mean_green_variance": mean_rgb_variance[1],
        "mean_blue_variance": mean_rgb_variance[2],
        "near_uniform_frame_count": near_uniform_frames,
        "near_uniform_ratio": near_uniform_ratio,
        "blank_frame_count": blank_frames,
        "visual_content_signal": visual_signal,
        "duration_seconds": duration,
    }
