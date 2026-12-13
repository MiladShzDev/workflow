"""App-owned ComfyUI process lifecycle contract backed by a native isolation host.

The Backend never starts ComfyUI directly. A verified native host (the future
macOS XPC helper) owns process creation, sandboxing, loopback binding and reaping.
"""
from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from typing import Protocol
from urllib.parse import urlsplit

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


class ComfyUIProcessError(RuntimeError):
    """Stable fail-closed error from the ComfyUI process boundary."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUIProcessLaunchSpec:
    """Exact immutable Runtime, node-set and filesystem scope approved by Backend."""

    runtime_version: str
    runtime_fingerprint: str
    package_set_fingerprint: str
    executable: Path
    runtime_root: Path
    package_store_root: Path
    comfyui_data_root: Path
    model_roots: tuple[Path, ...]
    package_ids: tuple[str, ...]
    enable_custom_nodes: bool = False
    execution_mode: str = "sandboxed"

    def __post_init__(self) -> None:
        paths = (
            self.executable,
            self.runtime_root,
            self.package_store_root,
            self.comfyui_data_root,
        )
        if (
            not isinstance(self.runtime_version, str)
            or not self.runtime_version
            or self.runtime_version != self.runtime_version.strip()
            or len(self.runtime_version) > 128
            or not isinstance(self.runtime_fingerprint, str)
            or _SHA256.fullmatch(self.runtime_fingerprint) is None
            or not isinstance(self.package_set_fingerprint, str)
            or _SHA256.fullmatch(self.package_set_fingerprint) is None
            or any(
                not isinstance(path, Path)
                or not path.is_absolute()
                or path.is_symlink()
                for path in paths
            )
            or not self.comfyui_data_root.is_dir()
            or any(
                (self.comfyui_data_root / name).is_symlink()
                or not (self.comfyui_data_root / name).is_dir()
                for name in ("models", "input", "output")
            )
            or not isinstance(self.model_roots, tuple)
            or any(
                not isinstance(path, Path)
                or not path.is_absolute()
                or path.is_symlink()
                for path in self.model_roots
            )
            or len(set(self.model_roots)) != len(self.model_roots)
            or not isinstance(self.package_ids, tuple)
            or tuple(sorted(set(self.package_ids))) != self.package_ids
            or any(
                not isinstance(item, str) or _TOKEN.fullmatch(item) is None
                for item in self.package_ids
            )
            or type(self.enable_custom_nodes) is not bool
            or (self.enable_custom_nodes and not self.package_ids)
            or not isinstance(self.execution_mode, str)
            or self.execution_mode not in {"sandboxed", "trusted_local"}
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_SPEC_INVALID")

    @property
    def filesystem_scope_fingerprint(self) -> str:
        """Bind the helper request to the exact approved path set."""
        value = "\n".join(
            sorted(
                [
                    str(self.executable),
                    str(self.runtime_root),
                    str(self.package_store_root),
                    str(self.comfyui_data_root),
                ]
                + [str(item) for item in self.model_roots]
            )
        )
        return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class ComfyUIProcessHostCapabilities:
    """Explicit execution postures reported by the configured process host."""

    helper_verified: bool
    process_sandboxed: bool
    network_egress_denied: bool
    filesystem_scope_enforced: bool
    custom_node_execution_supported: bool
    trusted_local_execution_supported: bool = False

    def __post_init__(self) -> None:
        if any(
            type(value) is not bool
            for value in (
                self.helper_verified,
                self.process_sandboxed,
                self.network_egress_denied,
                self.filesystem_scope_enforced,
                self.custom_node_execution_supported,
                self.trusted_local_execution_supported,
            )
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_HOST_CAPABILITIES_INVALID")

    def supports(
        self, *, custom_nodes: bool, execution_mode: str = "sandboxed"
    ) -> bool:
        if type(custom_nodes) is not bool:
            return False
        if execution_mode == "sandboxed":
            return (
                self.helper_verified
                and self.process_sandboxed
                and self.network_egress_denied
                and self.filesystem_scope_enforced
                and (not custom_nodes or self.custom_node_execution_supported)
            )
        if execution_mode == "trusted_local":
            return (
                self.trusted_local_execution_supported
                and (not custom_nodes or self.custom_node_execution_supported)
            )
        return False


@dataclass(frozen=True, slots=True)
class ComfyUIProcessAttestation:
    """Host attestation for one exact process incarnation and loopback endpoint."""

    process_id: int
    process_start_identity: str
    endpoint: str
    runtime_version: str
    runtime_fingerprint: str
    package_set_fingerprint: str
    filesystem_scope_fingerprint: str
    helper_identity: str
    sandbox_profile_id: str
    network_egress_denied: bool
    filesystem_scope_enforced: bool
    custom_nodes_enabled: bool
    execution_mode: str = "sandboxed"

    def __post_init__(self) -> None:
        try:
            parsed = urlsplit(self.endpoint)
            port = parsed.port
        except ValueError:
            raise ComfyUIProcessError(
                "COMFYUI_PROCESS_ATTESTATION_INVALID"
            ) from None
        if (
            type(self.process_id) is not int
            or self.process_id <= 0
            or not isinstance(self.process_start_identity, str)
            or _TOKEN.fullmatch(self.process_start_identity) is None
            or parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "::1"}
            or port is None
            or not 1 <= port <= 65535
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or not isinstance(self.runtime_version, str)
            or not self.runtime_version
            or not isinstance(self.runtime_fingerprint, str)
            or _SHA256.fullmatch(self.runtime_fingerprint) is None
            or not isinstance(self.package_set_fingerprint, str)
            or _SHA256.fullmatch(self.package_set_fingerprint) is None
            or not isinstance(self.filesystem_scope_fingerprint, str)
            or _SHA256.fullmatch(self.filesystem_scope_fingerprint) is None
            or not isinstance(self.helper_identity, str)
            or not self.helper_identity
            or len(self.helper_identity) > 256
            or not isinstance(self.sandbox_profile_id, str)
            or _TOKEN.fullmatch(self.sandbox_profile_id) is None
            or type(self.network_egress_denied) is not bool
            or type(self.filesystem_scope_enforced) is not bool
            or type(self.custom_nodes_enabled) is not bool
            or not isinstance(self.execution_mode, str)
            or self.execution_mode not in {"sandboxed", "trusted_local"}
            or (
                self.execution_mode == "sandboxed"
                and (
                    not self.network_egress_denied
                    or not self.filesystem_scope_enforced
                )
            )
            or (
                self.execution_mode == "trusted_local"
                and (
                    self.network_egress_denied
                    or self.filesystem_scope_enforced
                    or self.sandbox_profile_id != "trusted-local-no-sandbox"
                )
            )
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_ATTESTATION_INVALID")


class ComfyUIProcessHost(Protocol):
    """Native helper bridge; no Backend subprocess fallback is permitted."""

    def capabilities(self) -> ComfyUIProcessHostCapabilities: ...

    async def launch(
        self, spec: ComfyUIProcessLaunchSpec
    ) -> ComfyUIProcessAttestation:
        """Launch only the fixed entrypoint; cancellation must reap partial starts."""
        ...

    def verify_ownership(self, attestation: ComfyUIProcessAttestation) -> bool: ...

    async def terminate(
        self,
        attestation: ComfyUIProcessAttestation,
        *,
        timeout_seconds: float,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class _OwnedProcess:
    spec: ComfyUIProcessLaunchSpec
    attestation: ComfyUIProcessAttestation


class ComfyUIProcessSupervisor:
    """Serialize one helper-owned ComfyUI process and re-attest every API use."""

    def __init__(
        self,
        host: ComfyUIProcessHost,
        *,
        startup_timeout_seconds: float = 30.0,
        shutdown_timeout_seconds: float = 8.0,
    ) -> None:
        if (
            host is None
            or not callable(getattr(host, "capabilities", None))
            or not callable(getattr(host, "launch", None))
            or not callable(getattr(host, "verify_ownership", None))
            or not callable(getattr(host, "terminate", None))
            or not 1 <= startup_timeout_seconds <= 180
            or not 1 <= shutdown_timeout_seconds <= 30
        ):
            raise ComfyUIProcessError("COMFYUI_PROCESS_HOST_INVALID")
        self._host = host
        self._startup_timeout = float(startup_timeout_seconds)
        self._shutdown_timeout = float(shutdown_timeout_seconds)
        self._lock = asyncio.Lock()
        self._state_lock = RLock()
        self._owned: _OwnedProcess | None = None
        self._closed = False

    @property
    def endpoint(self) -> str:
        with self._state_lock:
            if self._owned is None:
                raise ComfyUIProcessError("COMFYUI_PROCESS_NOT_STARTED")
            return self._owned.attestation.endpoint

    @property
    def attestation(self) -> ComfyUIProcessAttestation | None:
        with self._state_lock:
            return self._owned.attestation if self._owned is not None else None

    def host_capabilities(self) -> ComfyUIProcessHostCapabilities:
        """Return validated native-host capabilities without starting a process."""
        try:
            capabilities = self._host.capabilities()
        except Exception as exc:
            raise ComfyUIProcessError(
                "COMFYUI_PROCESS_HOST_UNAVAILABLE"
            ) from exc
        if not isinstance(capabilities, ComfyUIProcessHostCapabilities):
            raise ComfyUIProcessError(
                "COMFYUI_PROCESS_HOST_CAPABILITIES_INVALID"
            )
        return capabilities

    def is_owned_process(self) -> bool:
        """Synchronous predicate injected into the ComfyUI execution API client."""
        with self._state_lock:
            owned = self._owned
            if self._closed or owned is None:
                return False
            try:
                return self._host.verify_ownership(owned.attestation) is True
            except (OSError, RuntimeError, TimeoutError):
                return False

    @staticmethod
    def _attestation_matches(
        spec: ComfyUIProcessLaunchSpec,
        attestation: ComfyUIProcessAttestation,
    ) -> bool:
        return (
            attestation.runtime_version == spec.runtime_version
            and attestation.runtime_fingerprint == spec.runtime_fingerprint
            and attestation.package_set_fingerprint == spec.package_set_fingerprint
            and attestation.filesystem_scope_fingerprint
            == spec.filesystem_scope_fingerprint
            and attestation.custom_nodes_enabled is spec.enable_custom_nodes
            and attestation.execution_mode == spec.execution_mode
            and (
                (
                    spec.execution_mode == "sandboxed"
                    and attestation.network_egress_denied
                    and attestation.filesystem_scope_enforced
                )
                or (
                    spec.execution_mode == "trusted_local"
                    and not attestation.network_egress_denied
                    and not attestation.filesystem_scope_enforced
                )
            )
        )

    async def ensure_started(
        self, spec: ComfyUIProcessLaunchSpec
    ) -> ComfyUIProcessAttestation:
        if not isinstance(spec, ComfyUIProcessLaunchSpec):
            raise ComfyUIProcessError("COMFYUI_PROCESS_LAUNCH_SPEC_INVALID")
        async with self._lock:
            if self._closed:
                raise ComfyUIProcessError("COMFYUI_PROCESS_SUPERVISOR_CLOSED")
            capabilities = self.host_capabilities()
            if not capabilities.supports(
                custom_nodes=spec.enable_custom_nodes,
                execution_mode=spec.execution_mode,
            ):
                code = (
                    "COMFYUI_PROCESS_EXECUTION_MODE_UNAVAILABLE"
                    if spec.execution_mode == "trusted_local"
                    else "COMFYUI_PROCESS_ISOLATION_UNAVAILABLE"
                )
                raise ComfyUIProcessError(code)

            with self._state_lock:
                current = self._owned
            if current is not None:
                if current.spec == spec and self.is_owned_process():
                    return current.attestation
                await self._terminate_locked(current.attestation)

            try:
                attestation = await asyncio.wait_for(
                    self._host.launch(spec), timeout=self._startup_timeout
                )
            except TimeoutError as exc:
                raise ComfyUIProcessError(
                    "COMFYUI_PROCESS_START_TIMEOUT"
                ) from exc
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                raise ComfyUIProcessError(
                    "COMFYUI_PROCESS_START_FAILED"
                ) from exc

            if (
                not isinstance(attestation, ComfyUIProcessAttestation)
                or not self._attestation_matches(spec, attestation)
            ):
                if isinstance(attestation, ComfyUIProcessAttestation):
                    await self._terminate_locked(attestation)
                raise ComfyUIProcessError("COMFYUI_PROCESS_ATTESTATION_MISMATCH")
            try:
                owned = self._host.verify_ownership(attestation) is True
            except (OSError, RuntimeError, TimeoutError):
                owned = False
            if not owned:
                await self._terminate_locked(attestation)
                raise ComfyUIProcessError("COMFYUI_PROCESS_OWNERSHIP_UNVERIFIED")
            with self._state_lock:
                self._owned = _OwnedProcess(spec, attestation)
            return attestation

    async def _terminate_locked(
        self, attestation: ComfyUIProcessAttestation
    ) -> None:
        with self._state_lock:
            current = self._owned
            if current is not None and current.attestation == attestation:
                self._owned = None
        try:
            await asyncio.wait_for(
                self._host.terminate(
                    attestation, timeout_seconds=self._shutdown_timeout
                ),
                timeout=self._shutdown_timeout + 1,
            )
        except TimeoutError as exc:
            raise ComfyUIProcessError(
                "COMFYUI_PROCESS_TERMINATION_UNCONFIRMED"
            ) from exc
        except Exception as exc:
            raise ComfyUIProcessError(
                "COMFYUI_PROCESS_TERMINATION_FAILED"
            ) from exc

    async def stop(self) -> None:
        async with self._lock:
            with self._state_lock:
                current = self._owned
                self._owned = None
            if current is not None:
                await self._terminate_locked(current.attestation)

    async def close(self) -> None:
        try:
            await self.stop()
        finally:
            with self._state_lock:
                self._closed = True
