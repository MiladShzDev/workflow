"""Shared bounded image input validation for local multimodal inference."""
from __future__ import annotations

from typing import Any

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_IMAGE_DIMENSION = 8192
MAX_IMAGE_PIXELS = 4_194_304
SUPPORTED_IMAGE_MEDIA_TYPES = frozenset(
    {"image/jpeg", "image/png", "image/webp"}
)


class ImageInputError(ValueError):
    """A user-selected image failed bounded format or dimension validation."""


def image_dimensions(image: bytes, media_type: str) -> tuple[int, int] | None:
    if media_type == "image/png":
        if len(image) < 24 or image[12:16] != b"IHDR":
            return None
        width = int.from_bytes(image[16:20], "big")
        height = int.from_bytes(image[20:24], "big")
        return width, height

    if media_type == "image/jpeg":
        offset = 2
        frame_markers = {
            0xC0,
            0xC1,
            0xC2,
            0xC3,
            0xC5,
            0xC6,
            0xC7,
            0xC9,
            0xCA,
            0xCB,
            0xCD,
            0xCE,
            0xCF,
        }
        standalone_markers = {0xD8, 0xD9, 0x01, *range(0xD0, 0xD8)}
        while offset + 4 <= len(image):
            if image[offset] != 0xFF:
                offset += 1
                continue
            while offset < len(image) and image[offset] == 0xFF:
                offset += 1
            if offset >= len(image):
                break
            marker = image[offset]
            offset += 1
            if marker in standalone_markers:
                continue
            if offset + 2 > len(image):
                break
            segment_length = int.from_bytes(
                image[offset : offset + 2], "big"
            )
            if (
                segment_length < 2
                or offset + segment_length > len(image)
            ):
                break
            if marker in frame_markers and segment_length >= 7:
                height = int.from_bytes(
                    image[offset + 3 : offset + 5], "big"
                )
                width = int.from_bytes(
                    image[offset + 5 : offset + 7], "big"
                )
                return width, height
            offset += segment_length
        return None

    if media_type == "image/webp":
        if len(image) < 30:
            return None
        chunk = image[12:16]
        if chunk == b"VP8X":
            width = 1 + int.from_bytes(image[24:27], "little")
            height = 1 + int.from_bytes(image[27:30], "little")
            return width, height
        if chunk == b"VP8 " and image[23:26] == b"\x9d\x01\x2a":
            width = int.from_bytes(image[26:28], "little") & 0x3FFF
            height = int.from_bytes(image[28:30], "little") & 0x3FFF
            return width, height
        if chunk == b"VP8L" and image[20] == 0x2F:
            b1, b2, b3, b4 = image[21:25]
            width = 1 + (b1 | ((b2 & 0x3F) << 8))
            height = 1 + (
                (b2 >> 6) | (b3 << 2) | ((b4 & 0x0F) << 10)
            )
            return width, height

    return None


def validate_image_input(
    image: Any, media_type: Any
) -> tuple[bytes, str]:
    if not isinstance(image, bytes) or not 1 <= len(image) <= MAX_IMAGE_BYTES:
        raise ImageInputError("invalid_image_size")
    if (
        not isinstance(media_type, str)
        or media_type not in SUPPORTED_IMAGE_MEDIA_TYPES
    ):
        raise ImageInputError("unsupported_image_media_type")

    valid = (
        media_type == "image/jpeg" and image.startswith(b"\xff\xd8\xff")
        or media_type == "image/png"
        and image.startswith(b"\x89PNG\r\n\x1a\n")
        or media_type == "image/webp"
        and image.startswith(b"RIFF")
        and image[8:12] == b"WEBP"
    )
    if not valid:
        raise ImageInputError("image_content_type_mismatch")

    dimensions = image_dimensions(image, media_type)
    if dimensions is None:
        raise ImageInputError("invalid_image_dimensions")
    width, height = dimensions
    if (
        width <= 0
        or height <= 0
        or width > MAX_IMAGE_DIMENSION
        or height > MAX_IMAGE_DIMENSION
        or width * height > MAX_IMAGE_PIXELS
    ):
        raise ImageInputError("image_dimensions_out_of_bounds")
    return image, media_type
