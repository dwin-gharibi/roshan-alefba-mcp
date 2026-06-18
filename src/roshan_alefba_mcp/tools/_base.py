from __future__ import annotations

from ..client import RoshanError
from ..guardrails import GuardrailError

INSTANCE_HELP = (
    "Optional name of the configured Alefba instance to target. "
    "Omit to use the default instance."
)


def wrap_errors(exc: Exception) -> dict[str, object]:
    """Convert an exception into a structured error payload for tool callers.

    Guardrail and Roshan API errors are reported as ``{"error": ...}`` rather
    than raising, so the MCP client receives a clean message instead of a
    traceback. Unexpected exceptions are re-raised.
    """
    if isinstance(exc, GuardrailError):
        return {"error": "invalid_input", "message": str(exc)}
    if isinstance(exc, RoshanError):
        payload: dict[str, object] = {"error": "alefba_api_error", "message": str(exc)}
        if exc.status_code is not None:
            payload["status_code"] = exc.status_code
        return payload
    raise exc
