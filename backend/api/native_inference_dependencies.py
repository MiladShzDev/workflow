"""FastAPI dependencies for native inference composition."""

from fastapi import Request

from agent.inference.runtime import RuntimeRegistry


def get_native_runtime_registry(request: Request) -> RuntimeRegistry:
    """Return the startup-composed registry without triggering runtime acquisition."""
    registry = getattr(request.app.state, "native_runtime_registry", None)
    if not isinstance(registry, RuntimeRegistry):
        raise RuntimeError("Native inference runtime registry is not configured")
    return registry
