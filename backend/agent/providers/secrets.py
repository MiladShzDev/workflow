from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Protocol


class SecretStore(Protocol):
    """Secure storage boundary for provider credentials.

    Implementations must never persist secret values in provider metadata or
    expose secret values through metadata/listing APIs.
    """

    def get(self, reference: str) -> str | None:
        ...

    def set(self, reference: str, value: str) -> None:
        ...

    def delete(self, reference: str) -> bool:
        ...

    def has(self, reference: str) -> bool:
        ...

    def references(self) -> tuple[str, ...]:
        ...


@dataclass(frozen=True, slots=True)
class SecretReference:
    """A non-secret identifier pointing at a credential in SecretStore."""

    value: str

    def __post_init__(self) -> None:
        if not self.value.strip():
            raise ValueError("Secret reference is required")


class InMemorySecretStore:
    """Test/development implementation; never intended as durable storage."""

    def __init__(self) -> None:
        self._values: dict[str, str] = {}
        self._lock = RLock()

    def get(self, reference: str) -> str | None:
        with self._lock:
            return self._values.get(self._validate_reference(reference))

    def set(self, reference: str, value: str) -> None:
        reference = self._validate_reference(reference)
        if not isinstance(value, str):
            raise TypeError("Secret value must be a string")
        with self._lock:
            self._values[reference] = value

    def delete(self, reference: str) -> bool:
        with self._lock:
            return self._values.pop(self._validate_reference(reference), None) is not None

    def has(self, reference: str) -> bool:
        with self._lock:
            return self._validate_reference(reference) in self._values

    def references(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._values)

    @staticmethod
    def _validate_reference(reference: str) -> str:
        if not isinstance(reference, str) or not reference.strip():
            raise ValueError("Secret reference is required")
        return reference
