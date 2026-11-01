"""Authentication dependency for the trusted local Desktop Computer Use client."""
import hmac
import os
import re

from fastapi import Header, HTTPException, status

_TOKEN_PATTERN = re.compile(r"^[0-9a-f]{64}$")
# Remove the launch secret from the process environment immediately after import
# so ActionExecutor child processes cannot inherit it.
_LOCAL_CLIENT_TOKEN = os.environ.pop("MYAGENT_LOCAL_CLIENT_TOKEN", "")


def require_local_desktop_client(authorization: str | None = Header(default=None)) -> None:
    """Require the per-launch 256-bit secret shared by Desktop and Backend.

    The secret is supplied by the native macOS launcher in packaged builds and
    by the developer environment in Debug. Missing or malformed configuration
    fails closed; this dependency never creates or logs credentials.
    """
    expected = _LOCAL_CLIENT_TOKEN
    if not _TOKEN_PATTERN.fullmatch(expected):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "LOCAL_CLIENT_AUTH_NOT_CONFIGURED"},
        )

    scheme, separator, supplied = (authorization or "").partition(" ")
    if (
        not separator
        or scheme.lower() != "bearer"
        or not supplied
        or not hmac.compare_digest(supplied, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "LOCAL_CLIENT_UNAUTHORIZED"},
            headers={"WWW-Authenticate": "Bearer"},
        )
