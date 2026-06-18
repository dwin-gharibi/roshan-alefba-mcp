"""Async execution helper that shapes Alefba responses for MCP callers."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from ..client import RoshanClient
from ..config import get_settings
from ._base import wrap_errors


async def run_with_client(
    instance: str | None,
    fn: Callable[[RoshanClient], Awaitable[Any]],
) -> Any:
    """Resolve ``instance``, run ``fn`` with a client, and shape the result.

    The client is always closed afterwards. Guardrail / API errors are turned
    into structured ``{"error": ...}`` payloads via :func:`wrap_errors`.
    """
    try:
        config = get_settings().resolve(instance)
    except ValueError as exc:
        return wrap_errors(_as_guardrail(exc))

    client = RoshanClient(config)
    try:
        return await fn(client)
    except Exception as exc:
        return wrap_errors(exc)
    finally:
        await client.aclose()


def _as_guardrail(exc: ValueError) -> Exception:
    """Tag unknown-instance ValueErrors so they surface as invalid_input."""
    from ..guardrails import GuardrailError

    if isinstance(exc, GuardrailError):
        return exc
    return GuardrailError(str(exc))
