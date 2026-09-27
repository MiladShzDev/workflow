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
class MovePrecondition:
    source: FilePrecondition
    destination: FilePrecondition

    def __post_init__(self) -> None:
        if not isinstance(self.source, FilePrecondition) or not isinstance(
            self.destination, FilePrecondition
        ):
            raise OperationPreconditionError("move precondition is invalid")
