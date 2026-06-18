"""The ``roshan_alefba_docs`` documentation tool (offline, from the catalog)."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .. import catalog

_DESC_DOCS = (
    "Return documentation about Alefba (الفبا) OCR and these MCP tools. "
    "راهنمای سرویس الفبا و ابزارهای این سرور. "
    "Use this to learn what the server does, which tools exist, and where to "
    "read the official docs (https://docs.roshan-ai.ir) before calling other "
    "tools. Pass an optional topic to filter to one tool or doc link."
)


def register(mcp: FastMCP) -> None:
    """Register the documentation tool on ``mcp``."""

    @mcp.tool(description=_DESC_DOCS)
    async def roshan_alefba_docs(topic: str | None = None) -> dict[str, Any]:
        """Return documentation about Alefba (الفبا) OCR and these MCP tools.

        Args:
            topic: Optional topic filter. When it matches a tool name (e.g.
                ``alefba_read_document``) only that tool's metadata is returned.
                When it matches a known topic keyword (overview, read_document,
                authentication, self-hosting) the relevant doc link is included.
                Omit to get the full catalog.
        """
        links = catalog.topic_links()

        if topic:
            key = topic.strip()
            if key in catalog.TOOLS:
                return {
                    "service": catalog.SERVICE["name"],
                    "tool": {"name": key, **catalog.TOOLS[key]},
                    "docs_url": catalog.DOCS_BASE,
                }
            if key in links:
                return {
                    "service": catalog.SERVICE["name"],
                    "topic": key,
                    "docs_url": links[key],
                }
            return {
                "error": "unknown_topic",
                "message": (
                    f"Unknown topic {topic!r}. Known tools: "
                    f"{', '.join(sorted(catalog.TOOLS))}. "
                    f"Known topics: {', '.join(sorted(links))}."
                ),
            }

        return {
            "service": catalog.SERVICE,
            "tools": [{"name": name, **meta} for name, meta in catalog.TOOLS.items()],
            "topics": links,
            "docs_url": catalog.DOCS_BASE,
        }
