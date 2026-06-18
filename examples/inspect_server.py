#!/usr/bin/env python3
"""Print the roshan-alefba-mcp catalog and registered tools.

Offline helper: imports the server, prints the static catalog, then lists every
registered MCP tool with its parameters. No network calls are made.
"""

from __future__ import annotations

import asyncio


async def _main() -> None:
    from roshan_alefba_mcp import __version__, build_server, catalog

    print("=" * 70)
    print(f"roshan-alefba-mcp v{__version__}")
    print("=" * 70)

    svc = catalog.SERVICE
    print(f"\nService: {svc['name']} ({svc['name_fa']}) — {svc['modality']}")
    print(f"Default base URL: {svc['default_base_url']}")
    print(f"Docs: {svc['docs_url']}")
    print(f"\n{svc['summary']}\n")

    print("Catalog tools:")
    for name, meta in catalog.TOOLS.items():
        print(f"  - {name}: {meta['method']} {meta['endpoint']}")
        print(f"      {meta['summary']}")

    print("\nRegistered MCP tools:")
    mcp = build_server()
    tools = await mcp.list_tools()
    for tool in sorted(tools, key=lambda t: t.name):
        props = (tool.inputSchema or {}).get("properties", {})
        params = ", ".join(sorted(props)) or "(none)"
        print(f"  - {tool.name}({params})")

    print(f"\nTotal: {len(tools)} tools registered.")


if __name__ == "__main__":
    asyncio.run(_main())
