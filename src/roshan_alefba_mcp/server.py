from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from .config import get_settings
from .tools import common, docs, documents, download, ocr

_SERVER_NAME = "roshan-alefba-mcp"
_INSTRUCTIONS = (
    "MCP server for Roshan AI's Alefba (الفبا) OCR service. Provides tools to "
    "read documents/images (Persian, Arabic, English) from URLs or local "
    "uploads, poll async jobs, list and inspect documents, check status, and "
    "export the original file or a searchable PDF/Word/Excel. Authentication "
    "uses Alefba's SSO login (POST /auth/glogin/) yielding a Bearer token that "
    "the client caches and refreshes automatically. Self-hostable with many "
    "named instances: pass 'instance' to target a specific deployment, or call "
    "list_instances to discover them."
)


def build_server() -> FastMCP:
    """Build and return a fully-configured :class:`FastMCP` server."""
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))

    mcp = FastMCP(_SERVER_NAME, instructions=_INSTRUCTIONS)

    ocr.register(mcp)
    documents.register(mcp)
    download.register(mcp)
    common.register(mcp)
    docs.register(mcp)

    return mcp

mcp = build_server()
