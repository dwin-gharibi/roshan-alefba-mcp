"""roshan-alefba-mcp: an MCP server wrapping Roshan AI's Alefba (الفبا) OCR API."""

from __future__ import annotations

from .server import build_server

__all__ = ["build_server", "__version__"]
__version__ = "0.2.0"
