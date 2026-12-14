"""Explicit binding to a user-launched local ComfyUI process.

The binding never launches, terminates, or changes the selected process. It
uses best-effort local OS inspection to pin a same-user PID's start identity
and loopback listening socket before each execution transport operation. The
HTTP connection is not an atomic kernel PID-to-socket capability; local TOCTOU
races remain possible. This is a Trusted Local integration, not a sandbox.
"""
from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass

import httpx


class ComfyUIUserProcessBindingError(RuntimeError):
    """Stable failure while attaching to a user-owned ComfyUI process."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class _ProcessIdentity:
    uid: int
    start_identity: str


class ComfyUIUserProcessBinding:
    """Pin one explicitly selected same-user PID to its exact loopback API port."""

    def __init__(
        self,
        *,
        process_id: int,
        port: int,
        identity: _ProcessIdentity,
        identity_reader=None,
        listener_checker=None,
    ) -> None:
        self.process_id = process_id
        self.port = port
        self._identity = identity
        self._identity_reader = identity_reader or self._read_process_identity
        self._listener_checker = listener_checker or self._has_loopback_listener

    @property
    def endpoint(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @classmethod
    def attach(
        cls,
        *,
        process_id: int,
        port: int,
        identity_reader=None,
        listener_checker=None,
    ) -> ComfyUIUserProcessBinding:
        if (
            isinstance(process_id, bool)
            or not isinstance(process_id, int)
            or process_id <= 1
            or isinstance(port, bool)
            or not isinstance(port, int)
            or not 1024 <= port <= 65535
        ):
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_CONFIGURATION_INVALID"
            )
        reader = identity_reader or cls._read_process_identity
        checker = listener_checker or cls._has_loopback_listener
        try:
            identity = reader(process_id)
            if (
                not isinstance(identity, _ProcessIdentity)
                or identity.uid != os.getuid()
                or checker(process_id, port) is not True
            ):
                raise ComfyUIUserProcessBindingError(
                    "COMFYUI_USER_PROCESS_BINDING_REJECTED"
                )
        except ComfyUIUserProcessBindingError:
            raise
        except Exception as exc:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_BINDING_UNAVAILABLE"
            ) from exc
        return cls(
            process_id=process_id,
            port=port,
            identity=identity,
            identity_reader=reader,
            listener_checker=checker,
        )

    @staticmethod
    def _read_process_identity(process_id: int) -> _ProcessIdentity:
        if not hasattr(os, "getuid"):
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_PLATFORM_UNSUPPORTED"
            )
        result = subprocess.run(
            ["ps", "-p", str(process_id), "-o", "uid=", "-o", "lstart=", "-o", "command="],
            capture_output=True,
            check=False,
            text=True,
            timeout=1.5,
        )
        if result.returncode != 0:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_NOT_RUNNING"
            )
        parts = result.stdout.strip().split(None, 6)
        if len(parts) != 7:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_IDENTITY_INVALID"
            )
        try:
            uid = int(parts[0])
        except ValueError as exc:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_IDENTITY_INVALID"
            ) from exc
        command = parts[6].strip()
        if not command:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_IDENTITY_INVALID"
            )
        return _ProcessIdentity(
            uid=uid,
            start_identity=" ".join(parts[1:6]) + "|" + command,
        )

    @staticmethod
    def _has_loopback_listener(process_id: int, port: int) -> bool:
        result = subprocess.run(
            [
                "lsof", "-nP", "-a", "-p", str(process_id),
                "-iTCP", "-sTCP:LISTEN", "-Fpn",
            ],
            capture_output=True,
            check=False,
            text=True,
            timeout=1.5,
        )
        if result.returncode not in {0, 1}:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_SOCKET_INSPECTION_FAILED"
            )
        current_pid = None
        for line in result.stdout.splitlines():
            if line.startswith("p"):
                try:
                    current_pid = int(line[1:])
                except ValueError:
                    current_pid = None
            elif line.startswith("n") and current_pid == process_id:
                address = line[1:]
                if address == f"127.0.0.1:{port}":
                    return True
        return False

    def is_bound(self) -> bool:
        """Revalidate PID incarnation, same-user ownership and exact loopback listener."""
        try:
            current = self._identity_reader(self.process_id)
            return bool(
                current == self._identity
                and current.uid == os.getuid()
                and self._listener_checker(self.process_id, self.port) is True
            )
        except (
            ComfyUIUserProcessBindingError,
            OSError,
            subprocess.SubprocessError,
            ValueError,
        ):
            return False

    async def verify_comfyui_api(self) -> None:
        """Require a bounded ComfyUI system_stats response before exposing Product API."""
        if not self.is_bound():
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_BINDING_REJECTED"
            )
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(2.0),
                trust_env=False,
                follow_redirects=False,
                limits=httpx.Limits(max_connections=1, max_keepalive_connections=0),
            ) as client, client.stream(
                "GET",
                self.endpoint + "/system_stats",
                headers={"Accept": "application/json"},
            ) as response:
                if response.status_code != 200 or response.is_redirect:
                    raise ComfyUIUserProcessBindingError(
                        "COMFYUI_USER_PROCESS_API_PROBE_FAILED"
                    )
                chunks = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > 1024 * 1024:
                        raise ComfyUIUserProcessBindingError(
                            "COMFYUI_USER_PROCESS_API_PROBE_TOO_LARGE"
                        )
                    chunks.append(chunk)
            payload = json.loads(b"".join(chunks))
        except ComfyUIUserProcessBindingError:
            raise
        except (httpx.HTTPError, OSError, TimeoutError, ValueError) as exc:
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_API_PROBE_FAILED"
            ) from exc
        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("system"), dict)
            or not isinstance(payload.get("devices"), list)
        ):
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_API_PROBE_INVALID"
            )
        if not self.is_bound():
            raise ComfyUIUserProcessBindingError(
                "COMFYUI_USER_PROCESS_BINDING_CHANGED"
            )
