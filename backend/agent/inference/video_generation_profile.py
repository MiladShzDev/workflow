"""Versioned, deterministic video-generation profile mapping.

This module describes the current native-only stable-diffusion.cpp Wan path.
It deliberately does not advertise resize/upscale support that is not installed.
"""
from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

PROFILE_SCHEMA_VERSION = 1
RESOLUTION_PRESETS: dict[str, int] = {
    "144p": 144,
    "320p": 320,
    "480p": 480,
    "540p": 540,
    "720p": 720,
    "1080p": 1080,
    "2k": 2048,
    "4k": 3840,
}
ASPECT_RATIOS: dict[str, tuple[int, int]] = {
    "16:9": (16, 9),
    "9:16": (9, 16),
    "1:1": (1, 1),
    "4:3": (4, 3),
    "3:2": (3, 2),
}
DETAIL_STEPS = {"draft": 12, "standard": 20, "high": 30}
MIN_NATIVE_DIMENSION = 256
MAX_NATIVE_DIMENSION = 1280
DIMENSION_ALIGNMENT = 32
MIN_FRAMES = 5
MAX_FRAMES = 121
MIN_FPS = 1
MAX_FPS = 24


class VideoGenerationProfileError(ValueError):
    """Invalid or unsupported versioned generation profile."""


def _align_dimension(value: int) -> int:
    """Round to nearest 32; ties round upward, independent of banker's rounding."""
    return max(
        DIMENSION_ALIGNMENT,
        ((value + DIMENSION_ALIGNMENT // 2) // DIMENSION_ALIGNMENT)
        * DIMENSION_ALIGNMENT,
    )


def _requested_dimensions(preset: str, aspect_ratio: str) -> tuple[int, int]:
    edge = RESOLUTION_PRESETS[preset]
    ratio_w, ratio_h = ASPECT_RATIOS[aspect_ratio]
    if ratio_w >= ratio_h:
        return round(edge * ratio_w / ratio_h), edge
    return edge, round(edge * ratio_h / ratio_w)


def _native_dimensions(preset: str, aspect_ratio: str) -> tuple[int, int]:
    """Choose aligned dimensions minimizing aspect-ratio and target-size error."""
    requested_width, requested_height = _requested_dimensions(preset, aspect_ratio)
    ratio_w, ratio_h = ASPECT_RATIOS[aspect_ratio]
    target_ratio = ratio_w / ratio_h
    target_edge = RESOLUTION_PRESETS[preset]
    best: tuple[float, float, int, int, int] | None = None
    for width in range(MIN_NATIVE_DIMENSION, MAX_NATIVE_DIMENSION + 1, DIMENSION_ALIGNMENT):
        for height in range(MIN_NATIVE_DIMENSION, MAX_NATIVE_DIMENSION + 1, DIMENSION_ALIGNMENT):
            actual_ratio = width / height
            ratio_error = abs(actual_ratio / target_ratio - 1.0)
            short_edge = min(width, height)
            resolution_error = abs(short_edge - target_edge) / target_edge
            size_error = (
                abs(width - requested_width) / requested_width
                + abs(height - requested_height) / requested_height
            )
            score = ratio_error * 500.0 + resolution_error + size_error
            candidate = (score, size_error, -short_edge, width, height)
            if best is None or candidate < best:
                best = candidate
    assert best is not None
    return best[3], best[4]


def frames_for_duration(duration_seconds: float, fps: int) -> int:
    """Convert exact duration to frames; reject non-integral or Wan-invalid counts."""
    if (
        type(fps) is not int
        or not MIN_FPS <= fps <= MAX_FPS
        or type(duration_seconds) not in (int, float)
        or not math.isfinite(float(duration_seconds))
        or not 0 < float(duration_seconds) <= 121
    ):
        raise VideoGenerationProfileError("duration_or_fps_invalid")
    exact_frames = Fraction(str(duration_seconds)) * fps
    if exact_frames.denominator != 1:
        raise VideoGenerationProfileError("duration_not_representable_at_fps")
    frames = exact_frames.numerator
    if (
        not MIN_FRAMES <= frames <= MAX_FRAMES
        or (frames - 1) % 4
    ):
        raise VideoGenerationProfileError("wan_frame_count_unsupported")
    return frames


def resolve_video_generation_profile(
    *,
    profile_version: int = PROFILE_SCHEMA_VERSION,
    resolution_preset: str = "480p",
    aspect_ratio: str = "9:16",
    duration_seconds: float = 33 / 16,
    duration_frames: int | None = None,
    fps: int = 16,
    detail_preset: str = "standard",
    cfg_scale: float = 6.0,
    seed: int = 42,
    negative_prompt: str = "",
) -> dict[str, Any]:
    """Return the canonical effective profile or fail closed."""
    if type(profile_version) is not int or profile_version != PROFILE_SCHEMA_VERSION:
        raise VideoGenerationProfileError("profile_version_unsupported")
    if not isinstance(resolution_preset, str) or resolution_preset not in RESOLUTION_PRESETS:
        raise VideoGenerationProfileError("resolution_preset_unsupported")
    if not isinstance(aspect_ratio, str) or aspect_ratio not in ASPECT_RATIOS:
        raise VideoGenerationProfileError("aspect_ratio_unsupported")
    if not isinstance(detail_preset, str) or detail_preset not in DETAIL_STEPS:
        raise VideoGenerationProfileError("detail_preset_unsupported")
    if (
        type(cfg_scale) not in (int, float)
        or not math.isfinite(float(cfg_scale))
        or not 1.0 <= float(cfg_scale) <= 10.0
        or type(seed) is not int
        or not 0 <= seed <= 2**31 - 1
        or not isinstance(negative_prompt, str)
        or "\x00" in negative_prompt
        or len(negative_prompt) > 1000
    ):
        raise VideoGenerationProfileError("profile_parameter_invalid")

    if type(fps) is not int or not MIN_FPS <= fps <= MAX_FPS:
        raise VideoGenerationProfileError("duration_or_fps_invalid")
    if duration_frames is None:
        frames = frames_for_duration(duration_seconds, fps)
    elif (
        type(duration_frames) is not int
        or not MIN_FRAMES <= duration_frames <= MAX_FRAMES
        or (duration_frames - 1) % 4
    ):
        raise VideoGenerationProfileError("wan_frame_count_unsupported")
    else:
        frames = duration_frames
    requested_width, requested_height = _requested_dimensions(
        resolution_preset, aspect_ratio
    )
    width, height = _native_dimensions(resolution_preset, aspect_ratio)
    native_bounds_supported = (
        MIN_NATIVE_DIMENSION <= width <= MAX_NATIVE_DIMENSION
        and MIN_NATIVE_DIMENSION <= height <= MAX_NATIVE_DIMENSION
        and width % DIMENSION_ALIGNMENT == 0
        and height % DIMENSION_ALIGNMENT == 0
    )
    native_short_edge = min(width, height)
    resolution_error = abs(
        native_short_edge - RESOLUTION_PRESETS[resolution_preset]
    ) / RESOLUTION_PRESETS[resolution_preset]
    native_aspect = math.gcd(width, height)
    native_aspect_ratio = f"{width // native_aspect}:{height // native_aspect}"
    if resolution_preset == "144p":
        native_supported = False
        pipeline = "requires_downscale"
        unsupported_reason = "downscale_not_available"
    elif not native_bounds_supported:
        native_supported = False
        pipeline = "requires_upscale"
        unsupported_reason = "native_dimensions_exceed_runtime_bounds"
    elif resolution_error > 0.10:
        native_supported = False
        pipeline = "requires_upscale"
        unsupported_reason = "native_resolution_below_requested_target"
    else:
        native_supported = True
        pipeline = "native_only"
        unsupported_reason = None
    # No post-processing is claimed. Unsupported profiles report no final
    # dimensions because the requested target has not been produced.
    final_width, final_height = (width, height) if native_supported else (None, None)
    return {
        "schema_version": PROFILE_SCHEMA_VERSION,
        "resolution_preset": resolution_preset,
        "aspect_ratio": aspect_ratio,
        "requested_short_edge": RESOLUTION_PRESETS[resolution_preset],
        "requested_width": requested_width,
        "requested_height": requested_height,
        "native_width": width,
        "native_height": height,
        "native_short_edge": native_short_edge,
        "native_aspect_ratio": native_aspect_ratio,
        "resolution_error_ratio": resolution_error,
        "final_width": final_width,
        "final_height": final_height,
        "pipeline": pipeline,
        "post_processing": {
            "resize_available": False,
            "upscale_available": False,
            "required": not native_supported,
        },
        "duration_seconds": frames / fps,
        "fps": fps,
        "frame_count": frames,
        "detail_preset": detail_preset,
        "steps": DETAIL_STEPS[detail_preset],
        "cfg_scale": float(cfg_scale),
        "seed": seed,
        "negative_prompt": negative_prompt.strip(),
        "negative_prompt_source": "user" if negative_prompt.strip() else "adapter_default",
        "supported": native_supported,
        "unsupported_reason": unsupported_reason,
    }
