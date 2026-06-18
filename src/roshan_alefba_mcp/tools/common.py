"""Meta tools: ``healthcheck`` and ``list_instances``."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..config import get_settings
from ._base import INSTANCE_HELP
from ._exec import run_with_client

_DESC_HEALTHCHECK = (
    "Check that an Alefba instance is up and ready. "
    "بررسی سلامت سرویس الفبا. "
    "Calls Alefba's GET /api/healthcheck/ readiness probe and returns "
    '{status, message}, e.g. {"status": "ok", "message": "Server is up and '
    'ready"}. ' + INSTANCE_HELP
)

_DESC_LIST_INSTANCES = (
    "List the configured Alefba instances (names and base URLs only). "
    "فهرست نمونه‌های پیکربندی‌شده الفبا. "
    "Useful for discovering which 'instance' values the other tools accept. "
    "Returns {default_instance, instances:[{name, base_url, verify_ssl}]}. "
    "Tokens are NEVER returned."
)


def register(mcp: FastMCP) -> None:
    """Register the common meta tools on ``mcp``."""

    @mcp.tool(description=_DESC_HEALTHCHECK)
    async def healthcheck(instance: str | None = None) -> dict[str, Any]:
        """Check that an Alefba instance is up and ready.

        Args:
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            return await client.get_json("/api/healthcheck/")

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_LIST_INSTANCES)
    async def list_instances() -> dict[str, Any]:
        """List the configured Alefba instances (names and base URLs only).

        Returns:
            A mapping with ``default_instance`` and an ``instances`` list of
            ``{name, base_url, verify_ssl}`` objects. Tokens are never returned.
        """
        settings = get_settings()
        instances = [
            {
                "name": name,
                "base_url": cfg.base_url,
                "verify_ssl": cfg.verify_ssl,
            }
            for name, cfg in sorted(settings.instances.items())
        ]
        return {
            "default_instance": settings.default_instance,
            "instances": instances,
        }
