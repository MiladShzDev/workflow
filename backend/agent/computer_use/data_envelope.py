"""Immutable, bounded metadata contract for Computer Use data transfer."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class ComputerUseDataDirection(str, Enum):
    COMPUTER_TO_AGENT = "computer_to_agent"
    AGENT_TO_COMPUTER = "agent_to_computer"


class ComputerUseDataSensitivity(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass(frozen=True)
class ComputerUseDataEnvelope:
    direction: ComputerUseDataDirection
    payload_ref: str
    media_type: str
    byte_length: int
    sha256: str
    source: str
    destination: str
    request_id: str
    sensitivity: ComputerUseDataSensitivity

    def __post_init__(self) -> None:
        if not isinstance(self.direction, ComputerUseDataDirection):
            raise ValueError("invalid data direction")
        if not isinstance(self.sensitivity, ComputerUseDataSensitivity):
            raise ValueError("invalid data sensitivity")
        for name, value in (("payload_ref", self.payload_ref), ("source", self.source),
                            ("destination", self.destination), ("request_id", self.request_id)):
            if not isinstance(value, str) or not value.strip() or len(value) > 256:
                raise ValueError(f"{name} must be a non-empty bounded string")
        if "/" in self.payload_ref or "\\" in self.payload_ref or self.payload_ref in {".", ".."}:
            raise ValueError("payload_ref must be opaque and must not contain path separators")
        if not isinstance(self.media_type, str) or len(self.media_type) > 127 or not re.fullmatch(
            r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+", self.media_type
        ):
            raise ValueError("media_type must be a normalized MIME type")
        if type(self.byte_length) is not int or self.byte_length < 0:
            raise ValueError("byte_length must be a non-negative integer")
        if not isinstance(self.sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise ValueError("sha256 must be a lowercase SHA-256 digest")
