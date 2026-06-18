"""Command-line entry point: ``python -m roshan_alefba_mcp``."""

from __future__ import annotations

import argparse

from . import __version__
from .server import build_server

_TRANSPORTS = ("stdio", "sse", "streamable-http")


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="roshan-alefba-mcp",
        description=(
            "MCP server for Roshan AI's Alefba (الفبا) OCR service. "
            "Reads documents/images (fa/ar/en) and exports searchable "
            "PDF/Word/Excel. Self-hostable with many named instances."
        ),
    )
    parser.add_argument(
        "--transport",
        choices=_TRANSPORTS,
        default="stdio",
        help="Transport to serve on (default: stdio).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Build the server and run it on the chosen transport."""
    args = _parse_args(argv)
    server = build_server()
    server.run(transport=args.transport)


if __name__ == "__main__":
    main()
