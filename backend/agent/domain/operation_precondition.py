from __future__ import annotations

from dataclasses import dataclass


class OperationPreconditionError(ValueError):
    """Raised when a durable operation precondition is invalid."""


@dataclass(frozen=True, slots=True)
class FilePrecondition:
    existed: bool
    sha256: str | None = None
    size: int | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.existed, bool):
            raise OperationPreconditionError("filesystem precondition.existed is invalid")
        if self.existed:
            if not isinstance(self.sha256, str) or len(self.sha256) != 64:
                raise OperationPreconditionError("existing filesystem precondition requires SHA-256")
            try:
                int(self.sha256, 16)
            except ValueError as exc:
                raise OperationPreconditionError("filesystem precondition SHA-256 is invalid") from exc
            if not isinstance(self.size, int) or isinstance(self.size, bool) or self.size < 0:
                raise OperationPreconditionError(
                    "existing filesystem precondition requires non-negative size"
                )
        elif self.sha256 is not None or self.size is not None:
            raise OperationPreconditionError(
                "absent filesystem precondition cannot carry file metadata"
            )


@dataclass(frozen=True, slots=True)
class DirectoryPrecondition:
    existed: bool

    def __post_init__(self) -> None:
        if not isinstance(self.existed, bool):
            raise OperationPreconditionError("directory precondition.existed is invalid")


@dataclass(frozen=True, slots=True)
class MovePrecondition:
    source: FilePrecondition
    destination: FilePrecondition

    def __post_init__(self) -> None:
        if not isinstance(self.source, FilePrecondition) or not isinstance(
            self.destination, FilePrecondition
        ):
            raise OperationPreconditionError("move precondition is invalid")


def encode_precondition(
    value: FilePrecondition | DirectoryPrecondition | MovePrecondition | None,
) -> dict | None:
    if value is None:
        return None
    if isinstance(value, FilePrecondition):
        return {
            "kind": "file",
            "value": {
                "existed": value.existed,
                "sha256": value.sha256,
                "size": value.size,
            },
        }
    if isinstance(value, DirectoryPrecondition):
        return {
            "kind": "directory",
            "value": {"existed": value.existed},
        }
    if isinstance(value, MovePrecondition):
        return {
            "kind": "move",
            "source": encode_precondition(value.source)["value"],
            "destination": encode_precondition(value.destination)["value"],
        }
    raise OperationPreconditionError("operation precondition is invalid")


def decode_precondition(value: object) -> FilePrecondition | DirectoryPrecondition | MovePrecondition | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise OperationPreconditionError("operation precondition is malformed")
    try:
        if value.get("kind") == "file":
            payload = value["value"]
            if not isinstance(payload, dict):
                raise OperationPreconditionError("file precondition is malformed")
            return FilePrecondition(**payload)
        if value.get("kind") == "directory":
            payload = value["value"]
            if not isinstance(payload, dict):
                raise OperationPreconditionError("directory precondition is malformed")
            return DirectoryPrecondition(**payload)
        if value.get("kind") == "move":
            return MovePrecondition(
                source=FilePrecondition(**value["source"]),
                destination=FilePrecondition(**value["destination"]),
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise OperationPreconditionError("operation precondition is invalid") from exc
    raise OperationPreconditionError("operation precondition kind is invalid")
