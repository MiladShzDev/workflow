"""Format-aware, bounded inspection for locally generated video outputs."""
from __future__ import annotations

import struct
from collections.abc import Iterator
from typing import Any

from agent.inference.avi_video_inspector import (
    AviVideoInspectionError,
    inspect_avi_video,
)

MAX_VIDEO_OUTPUT_BYTES = 256 * 1024 * 1024
MAX_MP4_FRAMES = 1_000_000
MAX_MP4_BOXES = 100_000
MAX_MP4_SAMPLE_BYTES = 64 * 1024 * 1024
_MP4_VIDEO_CODECS = frozenset({"avc1", "avc3", "hvc1", "hev1", "vp09", "av01"})


class VideoOutputInspectionError(ValueError):
    """The output container or its bounded metadata is invalid."""


def _boxes(data: bytes, start: int, end: int, budget: list[int]) -> Iterator[tuple[bytes, int, int]]:
    position = start
    while position < end:
        if end - position < 8:
            raise VideoOutputInspectionError("video_box_header_truncated")
        size32, kind = struct.unpack_from(">I4s", data, position)
        header_size = 8
        if size32 == 1:
            if end - position < 16:
                raise VideoOutputInspectionError("video_box_extended_header_truncated")
            size = struct.unpack_from(">Q", data, position + 8)[0]
            header_size = 16
        elif size32 == 0:
            size = end - position
        else:
            size = size32
        if size < header_size or size > end - position:
            raise VideoOutputInspectionError("video_box_bounds_invalid")
        payload_start = position + header_size
        payload_end = position + size
        budget[0] += 1
        if budget[0] > MAX_MP4_BOXES:
            raise VideoOutputInspectionError("video_box_count_exceeded")
        yield kind, payload_start, payload_end
        position = payload_end
    if position != end:
        raise VideoOutputInspectionError("video_box_alignment_invalid")


def _children(data: bytes, box: tuple[bytes, int, int], budget: list[int]) -> list[tuple[bytes, int, int]]:
    kind, start, end = box
    if kind == b"meta":
        start += 4
    return list(_boxes(data, start, end, budget))


def _one(items: list[tuple[bytes, int, int]], kind: bytes, *, required: bool = True):
    matches = [item for item in items if item[0] == kind]
    if len(matches) > 1 or (required and not matches):
        raise VideoOutputInspectionError("video_box_cardinality_invalid")
    return matches[0] if matches else None


def _fullbox(data: bytes, box: tuple[bytes, int, int]) -> tuple[int, int, int]:
    _, start, end = box
    if end - start < 4:
        raise VideoOutputInspectionError("video_fullbox_truncated")
    version = data[start]
    flags = int.from_bytes(data[start + 1:start + 4], "big")
    return version, flags, start + 4


def _time_header(data: bytes, box: tuple[bytes, int, int]) -> tuple[int, int]:
    version, _, offset = _fullbox(data, box)
    _, _, end = box
    if version == 0:
        timescale_offset = offset + 8
        duration_offset = timescale_offset + 4
        duration_size = 4
    elif version == 1:
        timescale_offset = offset + 16
        duration_offset = timescale_offset + 4
        duration_size = 8
    else:
        raise VideoOutputInspectionError("video_time_header_version_unsupported")
    if duration_offset + duration_size > end:
        raise VideoOutputInspectionError("video_time_header_truncated")
    timescale = struct.unpack_from(">I", data, timescale_offset)[0]
    duration = int.from_bytes(data[duration_offset:duration_offset + duration_size], "big")
    if timescale <= 0 or duration <= 0:
        raise VideoOutputInspectionError("video_timebase_invalid")
    return timescale, duration


def _inspect_mp4(data: bytes) -> dict[str, Any]:
    budget = [0]
    top = list(_boxes(data, 0, len(data), budget))
    ftyp = _one(top, b"ftyp")
    moov = _one(top, b"moov")
    mdat = _one(top, b"mdat")
    if (
        ftyp is None
        or ftyp[2] - ftyp[1] < 8
        or (ftyp[2] - ftyp[1] - 8) % 4 != 0
        or mdat[2] <= mdat[1]
    ):
        raise VideoOutputInspectionError("mp4_file_type_invalid")
    major_brand = data[ftyp[1]:ftyp[1] + 4].decode("ascii", errors="strict")
    if not major_brand.isalnum():
        raise VideoOutputInspectionError("mp4_brand_invalid")
    movie_children = _children(data, moov, budget)
    movie_timescale, movie_duration = _time_header(data, _one(movie_children, b"mvhd"))
    tracks = [item for item in movie_children if item[0] == b"trak"]
    video_tracks: list[dict[str, Any]] = []
    for track in tracks:
        track_children = _children(data, track, budget)
        mdia = _one(track_children, b"mdia")
        media_children = _children(data, mdia, budget)
        handler = _one(media_children, b"hdlr")
        _, _, handler_offset = _fullbox(data, handler)
        if handler_offset + 8 > handler[2]:
            raise VideoOutputInspectionError("mp4_handler_truncated")
        handler_type = data[handler_offset + 4:handler_offset + 8]
        if handler_type != b"vide":
            continue
        media_timescale, media_duration = _time_header(
            data, _one(media_children, b"mdhd")
        )
        minf = _one(media_children, b"minf")
        minf_children = _children(data, minf, budget)
        stbl = _one(minf_children, b"stbl")
        sample_children = _children(data, stbl, budget)
        stsd = _one(sample_children, b"stsd")
        _, _, stsd_offset = _fullbox(data, stsd)
        if stsd_offset + 4 > stsd[2]:
            raise VideoOutputInspectionError("mp4_sample_description_truncated")
        entry_count = struct.unpack_from(">I", data, stsd_offset)[0]
        entry_start = stsd_offset + 4
        entries = list(_boxes(data, entry_start, stsd[2], budget))
        if entry_count != 1 or len(entries) != 1:
            raise VideoOutputInspectionError("mp4_sample_description_unsupported")
        codec_box = entries[0]
        codec = codec_box[0].decode("ascii", errors="strict")
        if codec not in _MP4_VIDEO_CODECS or codec_box[2] - codec_box[1] < 28:
            raise VideoOutputInspectionError("mp4_video_codec_unsupported")
        width, height = struct.unpack_from(">HH", data, codec_box[1] + 24)
        if not 1 <= width <= 16_384 or not 1 <= height <= 16_384:
            raise VideoOutputInspectionError("mp4_video_dimensions_invalid")
        stts = _one(sample_children, b"stts")
        _, _, stts_offset = _fullbox(data, stts)
        if stts_offset + 4 > stts[2]:
            raise VideoOutputInspectionError("mp4_time_to_sample_truncated")
        count = struct.unpack_from(">I", data, stts_offset)[0]
        if count == 0 or count > MAX_MP4_FRAMES:
            raise VideoOutputInspectionError("mp4_time_to_sample_count_invalid")
        if stts_offset + 4 + count * 8 != stts[2]:
            raise VideoOutputInspectionError("mp4_time_to_sample_bounds_invalid")
        samples = 0
        total_ticks = 0
        for index in range(count):
            sample_count, sample_delta = struct.unpack_from(">II", data, stts_offset + 4 + index * 8)
            if sample_count <= 0 or sample_delta <= 0:
                raise VideoOutputInspectionError("mp4_sample_timing_invalid")
            samples += sample_count
            total_ticks += sample_count * sample_delta
            if samples > MAX_MP4_FRAMES:
                raise VideoOutputInspectionError("mp4_frame_count_exceeded")
        stsz = _one(sample_children, b"stsz")
        _, _, stsz_offset = _fullbox(data, stsz)
        if stsz_offset + 8 > stsz[2]:
            raise VideoOutputInspectionError("mp4_sample_size_truncated")
        constant_size, size_count = struct.unpack_from(">II", data, stsz_offset)
        if size_count != samples:
            raise VideoOutputInspectionError("mp4_sample_count_mismatch")
        if constant_size:
            if stsz_offset + 8 != stsz[2] or constant_size > MAX_MP4_SAMPLE_BYTES:
                raise VideoOutputInspectionError("mp4_constant_sample_size_invalid")
            sample_bytes = constant_size * size_count
        else:
            if stsz_offset + 8 + size_count * 4 != stsz[2]:
                raise VideoOutputInspectionError("mp4_sample_size_bounds_invalid")
            sample_bytes = 0
            for index in range(size_count):
                sample_size = struct.unpack_from(">I", data, stsz_offset + 8 + index * 4)[0]
                if sample_size <= 0 or sample_size > MAX_MP4_SAMPLE_BYTES:
                    raise VideoOutputInspectionError("mp4_sample_size_invalid")
                sample_bytes += sample_size
        if sample_bytes > mdat[2] - mdat[1]:
            raise VideoOutputInspectionError("mp4_sample_data_exceeds_mdat")
        if total_ticks <= 0 or media_duration < total_ticks:
            raise VideoOutputInspectionError("mp4_media_duration_inconsistent")
        video_tracks.append({
            "codec": codec,
            "width": width,
            "height": height,
            "frame_count": samples,
            "timescale": media_timescale,
            "duration_ticks": total_ticks,
        })
    if len(video_tracks) != 1:
        raise VideoOutputInspectionError("mp4_video_track_ambiguous")
    track = video_tracks[0]
    duration = track["duration_ticks"] / track["timescale"]
    movie_seconds = movie_duration / movie_timescale
    duration_tolerance = max(
        (1 / movie_timescale) + (1 / track["timescale"]),
        duration * 0.01,
    )
    if duration <= 0 or movie_seconds <= 0 or abs(movie_seconds - duration) > duration_tolerance:
        raise VideoOutputInspectionError("mp4_movie_duration_inconsistent")
    frames = track["frame_count"]
    average_interval = duration / frames
    fps = frames / duration
    return {
        "container": "mp4",
        "media_type": "video/mp4",
        "extension": ".mp4",
        "codec": track["codec"],
        "width": track["width"],
        "height": track["height"],
        "frame_count": frames,
        "fps": fps,
        "duration_seconds": duration,
        "timestamp_start_seconds": 0.0,
        "timestamp_end_seconds": max(0.0, duration - average_interval),
        "timestamp_interval_seconds": average_interval,
        "timestamp_monotonic": True,
        "decoded_frame_count": None,
        "frame_decode_status": "unavailable_no_approved_video_decoder",
        "mean_luma": None,
        "mean_luma_variance": None,
        "mean_red": None,
        "mean_green": None,
        "mean_blue": None,
        "mean_red_variance": None,
        "mean_green_variance": None,
        "mean_blue_variance": None,
        "near_uniform_frame_count": None,
        "near_uniform_ratio": None,
        "blank_frame_count": None,
        "visual_content_signal": "unavailable",
        "inspection_level": "container_and_timing",
        "major_brand": major_brand,
    }


def inspect_video_output(
    data: bytes, *, media_type: str | None = None
) -> dict[str, Any]:
    """Inspect supported AVI/MJPEG and MP4 outputs without invoking external tools."""
    if not isinstance(data, bytes) or not 16 <= len(data) <= MAX_VIDEO_OUTPUT_BYTES:
        raise VideoOutputInspectionError("video_output_size_invalid")
    if data.startswith(b"RIFF") and data[8:12] == b"AVI ":
        if media_type not in (None, "video/x-msvideo"):
            raise VideoOutputInspectionError("video_output_media_type_mismatch")
        try:
            metadata = inspect_avi_video(data)
        except AviVideoInspectionError as exc:
            raise VideoOutputInspectionError(str(exc)) from exc
        return {
            **metadata,
            "container": "avi",
            "media_type": "video/x-msvideo",
            "extension": ".avi",
            "fps": metadata["fps_numerator"] / metadata["fps_denominator"],
            "inspection_level": "decoded_frames",
            "frame_decode_status": "complete",
        }
    if len(data) >= 12 and data[4:8] == b"ftyp":
        if media_type not in (None, "video/mp4"):
            raise VideoOutputInspectionError("video_output_media_type_mismatch")
        try:
            return _inspect_mp4(data)
        except (UnicodeDecodeError, struct.error, OverflowError) as exc:
            raise VideoOutputInspectionError("mp4_metadata_invalid") from exc
    raise VideoOutputInspectionError("video_output_format_unsupported")
