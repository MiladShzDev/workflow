"""Request-scoped, fail-closed verification of paths rendered by Desktop."""

import asyncio
import secrets
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any


class WorkspaceVisibilityVerifier:
    """Correlates Desktop-rendered path evidence with one active execution."""

    def __init__(self, timeout_seconds: float = 25.0):
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than zero")
        self.timeout_seconds = timeout_seconds
        self._pending: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _normalize_path(value: object) -> str | None:
        if not isinstance(value, str):
            return None
        value = value.strip().replace("\\", "/")
        if not value or value.startswith("/") or len(value) > 1024:
            return None
        path = PurePosixPath(value)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in value.split("/")):
            return None
        normalized = path.as_posix()
        return normalized if normalized == value else None

    async def verify(self, request_id: str, paths: list[object]) -> dict[str, Any]:
        if not isinstance(request_id, str) or not request_id.strip():
            return {"success": False, "status": "invalid_request", "reason": "missing_request_id"}
        expected = {normalized for item in paths if (normalized := self._normalize_path(item))}
        if not expected or len(expected) != len(paths):
            return {"success": False, "status": "failed", "reason": "invalid_expected_paths"}
        if len(expected) > 64:
            return {"success": False, "status": "failed", "reason": "too_many_expected_paths"}
        if request_id in self._pending:
            return {"success": False, "status": "failed", "reason": "verification_already_pending"}

        loop = asyncio.get_running_loop()
        future: asyncio.Future[dict[str, Any]] = loop.create_future()
        challenge = {
            "request_id": request_id,
            "token": secrets.token_urlsafe(32),
            "paths": sorted(expected),
            "reported_paths": set(),
            "future": future,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._pending[request_id] = challenge
        try:
            return await asyncio.wait_for(future, timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            return {
                "success": False,
                "status": "not_verified",
                "reason": "desktop_visibility_evidence_timeout",
                "expected_paths": sorted(expected),
                "reported_paths": sorted(challenge["reported_paths"]),
            }
        finally:
            if self._pending.get(request_id) is challenge:
                self._pending.pop(request_id, None)

    def get_challenge(self, request_id: str) -> dict[str, Any] | None:
        challenge = self._pending.get(request_id)
        if challenge is None or challenge["future"].done():
            return None
        return {
            "request_id": request_id,
            "token": challenge["token"],
            "paths": list(challenge["paths"]),
            "reported_paths": sorted(challenge["reported_paths"]),
            "created_at": challenge["created_at"],
        }

    def submit_evidence(
        self,
        request_id: str,
        token: str,
        rendered_paths: list[object],
    ) -> dict[str, Any]:
        challenge = self._pending.get(request_id)
        if challenge is None:
            return {"success": False, "status": "not_pending", "reason": "no_pending_verification"}
        if challenge["future"].done():
            return {"success": False, "status": "already_complete", "reason": "evidence_already_consumed"}
        if not isinstance(token, str) or not secrets.compare_digest(token, challenge["token"]):
            return {"success": False, "status": "rejected", "reason": "invalid_evidence_token"}
        if not isinstance(rendered_paths, list) or not rendered_paths or len(rendered_paths) > 64:
            return {"success": False, "status": "rejected", "reason": "invalid_rendered_paths"}

        normalized_paths = [self._normalize_path(path) for path in rendered_paths]
        if any(path is None for path in normalized_paths):
            return {"success": False, "status": "rejected", "reason": "invalid_rendered_path"}
        submitted = set(normalized_paths)
        expected = set(challenge["paths"])
        if not submitted.issubset(expected):
            return {"success": False, "status": "rejected", "reason": "unexpected_rendered_path"}

        challenge["reported_paths"].update(submitted)
        missing = sorted(expected - challenge["reported_paths"])
        if missing:
            return {
                "success": True,
                "status": "partial",
                "accepted_paths": sorted(submitted),
                "missing_paths": missing,
            }

        evidence = {
            "source": "desktop_workspace_explorer_render",
            "request_id": request_id,
            "rendered_paths": sorted(challenge["reported_paths"]),
            "observed_at": datetime.now(timezone.utc).isoformat(),
        }
        if not challenge["future"].done():
            challenge["future"].set_result({
                "success": True,
                "status": "verified",
                "evidence": evidence,
            })
        return {
            "success": True,
            "status": "verified",
            "accepted_paths": sorted(challenge["reported_paths"]),
        }
