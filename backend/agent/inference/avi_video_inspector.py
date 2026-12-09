"""Bounded AVI header inspection for generated video output."""
from __future__ import annotations

import struct
from collections.abc import Iterator


class AviVideoInspectionError(ValueError):
    """The AVI container does not expose one consistent video stream."""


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


def inspect_avi_video(data: bytes) -> dict[str, int]:
    """Read the AVI main/video stream headers without decoding frame payloads.

    The returned timing values come from AVIStreamHeader; frame chunks in movi
    are counted independently so a header cannot claim missing video frames.
    """
    if not isinstance(data, bytes) or len(data) < 12 or data[:4] != b"RIFF":
        raise AviVideoInspectionError("avi_riff_header_invalid")
    riff_size = struct.unpack_from("<I", data, 4)[0]
    riff_end = 8 + riff_size
    if riff_size < 4 or riff_end != len(data) or data[8:12] != b"AVI ":
        raise AviVideoInspectionError("avi_riff_bounds_invalid")

    main_headers: list[tuple[int, int, int, int]] = []
    video_streams: list[tuple[int, int, int, int, int]] = []
    video_frame_chunks = 0
    chunks_seen = 0

    def walk(
        start: int, end: int, list_kind: bytes | None = None, depth: int = 0
    ) -> None:
        nonlocal chunks_seen, video_frame_chunks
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
                if child_kind in (b"hdrl", b"strl", b"movi", b"rec "):
                    walk(payload_start + 4, payload_end, child_kind, depth + 1)
            elif tag == b"avih" and list_kind == b"hdrl":
                if payload_size < 56:
                    raise AviVideoInspectionError("avi_main_header_truncated")
                values = struct.unpack_from("<14I", data, payload_start)
                main_headers.append((values[0], values[4], values[8], values[9]))
            elif (
                list_kind in (b"movi", b"rec ")
                and tag[:2].isdigit()
                and tag[2:] in (b"db", b"dc")
            ):
                video_frame_chunks += 1
            elif tag == b"strh" and list_kind == b"strl":
                if payload_size < 56:
                    raise AviVideoInspectionError("avi_stream_header_truncated")
                values = struct.unpack_from("<4s4sIHH8I4h", data, payload_start)
                if values[0] == b"vids":
                    scale, rate, length = values[6], values[7], values[9]
                    if scale <= 0 or rate <= 0 or length <= 0:
                        raise AviVideoInspectionError("avi_video_timing_invalid")
                    stream_width = values[15] - values[13]
                    stream_height = values[16] - values[14]
                    video_streams.append((scale, rate, length, stream_width, stream_height))

    walk(12, riff_end)
    if len(main_headers) != 1 or len(video_streams) != 1:
        raise AviVideoInspectionError("avi_video_stream_ambiguous")
    microseconds_per_frame, total_frames, width, height = main_headers[0]
    scale, rate, stream_frames, stream_width, stream_height = video_streams[0]
    if (
        total_frames <= 0 or width <= 0 or height <= 0
        or total_frames != stream_frames
        or video_frame_chunks != stream_frames
        or abs(microseconds_per_frame - (1_000_000 * scale + rate // 2) // rate) > 1
        or stream_width < 0 or stream_height < 0
        or (stream_width > 0 and stream_width != width)
        or (stream_height > 0 and stream_height != height)
        or microseconds_per_frame <= 0
    ):
        raise AviVideoInspectionError("avi_header_metadata_inconsistent")
    return {
        "width": width,
        "height": height,
        "frame_count": stream_frames,
        "fps_numerator": rate,
        "fps_denominator": scale,
        "duration_numerator": stream_frames * scale,
        "duration_denominator": rate,
    }
