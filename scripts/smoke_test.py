#!/usr/bin/env python3
"""Offline smoke test for roshan-alefba-mcp.

Builds the server, lists its tools, and asserts that every tool has a
non-empty description and (except for the meta tools that don't need it) an
``instance`` parameter. Exits non-zero on any problem. Performs NO network I/O.
"""

from __future__ import annotations

import asyncio
import sys

NO_INSTANCE = {"list_instances", "roshan_alefba_docs"}

EXPECTED = {
    "alefba_read_document",
    "alefba_read_document_upload",
    "alefba_get_result",
    "alefba_read_pages",
    "alefba_list_documents",
    "alefba_document_status",
    "alefba_document_pages",
    "alefba_detail_document",
    "alefba_download_original",
    "alefba_download_word",
    "alefba_download_excel",
    "alefba_download_pdf",
    "alefba_delete_document",
    "alefba_read_document_callback",
    "healthcheck",
    "list_instances",
    "roshan_alefba_docs",
}


async def _run() -> int:
    from roshan_alefba_mcp import __version__, build_server

    problems: list[str] = []
    mcp = build_server()
    tools = await mcp.list_tools()
    names = {t.name for t in tools}

    print(f"roshan-alefba-mcp v{__version__}: {len(tools)} tools")

    missing = EXPECTED - names
    if missing:
        problems.append(f"missing expected tools: {sorted(missing)}")
    extra = names - EXPECTED
    if extra:
        problems.append(f"unexpected tools: {sorted(extra)}")

    for tool in sorted(tools, key=lambda t: t.name):
        props = (tool.inputSchema or {}).get("properties", {})
        has_instance = "instance" in props
        marker = "  " if (has_instance or tool.name in NO_INSTANCE) else "!!"
        print(f" {marker} {tool.name} ({len(props)} params)")

        if not (tool.description and tool.description.strip()):
            problems.append(f"{tool.name}: empty description")
        if tool.name in NO_INSTANCE:
            if has_instance:
                problems.append(f"{tool.name}: should not expose 'instance'")
        elif not has_instance:
            problems.append(f"{tool.name}: missing 'instance' parameter")

    if problems:
        print("\nFAIL:")
        for p in problems:
            print(f"  - {p}")
        return 1

    print("\nOK: all tools have descriptions and correct instance handling.")
    return 0


def main() -> None:
    sys.exit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
