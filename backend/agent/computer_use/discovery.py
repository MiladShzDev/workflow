from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ApplicationDescriptor:
    application_id: str
    name: str
    bundle_id: str | None = None
    pid: int | None = None
    running: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WindowDescriptor:
    window_id: str
    application_id: str
    title: str
    bounds: tuple[int, int, int, int] | None = None
    focused: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DiscoveryLimits:
    max_applications: int = 100
    max_windows: int = 100
    max_text_length: int = 512

    def __post_init__(self) -> None:
        if not isinstance(self.max_applications, int) or isinstance(self.max_applications, bool) or not 1 <= self.max_applications <= 1000:
            raise ValueError("max_applications must be between 1 and 1000")
        if not isinstance(self.max_windows, int) or isinstance(self.max_windows, bool) or not 1 <= self.max_windows <= 1000:
            raise ValueError("max_windows must be between 1 and 1000")
        if not isinstance(self.max_text_length, int) or isinstance(self.max_text_length, bool) or not 1 <= self.max_text_length <= 4096:
            raise ValueError("max_text_length must be between 1 and 4096")


@dataclass(frozen=True)
class ApplicationDiscoveryRequest:
    name: str | None = None
    bundle_id: str | None = None
    running_only: bool = True


@dataclass(frozen=True)
class WindowDiscoveryRequest:
    application_id: str
    title: str | None = None
    focused_only: bool = False


class ComputerDiscoveryAdapter(ABC):
    @property
    @abstractmethod
    def platform(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def list_applications(self, request: ApplicationDiscoveryRequest, limits: DiscoveryLimits, timeout_seconds: int) -> tuple[ApplicationDescriptor, ...]:
        raise NotImplementedError

    @abstractmethod
    def list_windows(self, request: WindowDiscoveryRequest, limits: DiscoveryLimits, timeout_seconds: int) -> tuple[WindowDescriptor, ...]:
        raise NotImplementedError


class ComputerDiscoveryEngine:
    def __init__(self, adapter: ComputerDiscoveryAdapter, limits: DiscoveryLimits | None = None):
        self._adapter = adapter
        self._limits = limits or DiscoveryLimits()

    @property
    def platform(self) -> str:
        return self._adapter.platform

    def list_applications(self, request: ApplicationDiscoveryRequest, timeout_seconds: int = 10) -> tuple[ApplicationDescriptor, ...]:
        self._validate_timeout(timeout_seconds)
        self._validate_application_request(request)
        return self._adapter.list_applications(request, self._limits, timeout_seconds)

    def list_windows(self, request: WindowDiscoveryRequest, timeout_seconds: int = 10) -> tuple[WindowDescriptor, ...]:
        self._validate_timeout(timeout_seconds)
        self._validate_window_request(request)
        return self._adapter.list_windows(request, self._limits, timeout_seconds)

    @staticmethod
    def _validate_timeout(timeout_seconds: int) -> None:
        if not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool) or not 1 <= timeout_seconds <= 30:
            raise ValueError("Discovery timeout must be between 1 and 30 seconds")

    @staticmethod
    def _validate_application_request(request: ApplicationDiscoveryRequest) -> None:
        if not isinstance(request, ApplicationDiscoveryRequest):
            raise TypeError("Invalid application discovery request")
        if request.name is not None and (not isinstance(request.name, str) or not request.name.strip()):
            raise ValueError("Application name must be non-empty when provided")
        if request.bundle_id is not None and (not isinstance(request.bundle_id, str) or not request.bundle_id.strip()):
            raise ValueError("Bundle id must be non-empty when provided")
        if not isinstance(request.running_only, bool):
            raise ValueError("running_only must be boolean")

    @staticmethod
    def _validate_window_request(request: WindowDiscoveryRequest) -> None:
        if not isinstance(request, WindowDiscoveryRequest):
            raise TypeError("Invalid window discovery request")
        if not isinstance(request.application_id, str) or not request.application_id.strip():
            raise ValueError("Application id is required")
        if request.title is not None and (not isinstance(request.title, str) or not request.title.strip()):
            raise ValueError("Window title must be non-empty when provided")
        if not isinstance(request.focused_only, bool):
            raise ValueError("focused_only must be boolean")
