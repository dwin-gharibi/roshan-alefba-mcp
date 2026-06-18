"""Tests for server assembly and tool registration invariants."""

from __future__ import annotations

from roshan_alefba_mcp import __version__

EXPECTED_TOOLS = {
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

NO_INSTANCE = {"list_instances", "roshan_alefba_docs"}


def test_version() -> None:
    assert __version__ == "0.2.0"


async def test_all_tools_registered(built_server) -> None:
    tools = await built_server.list_tools()
    names = {t.name for t in tools}
    assert names == EXPECTED_TOOLS


async def test_every_tool_has_description(built_server) -> None:
    """Every registered tool must expose a non-empty description.

    This guards against the docstring-as-expression bug where
    ``\"\"\"...\"\"\" % HELP`` makes ``__doc__`` ``None`` and the tool ends up
    with an empty description.
    """
    for tool in await built_server.list_tools():
        assert tool.description is not None, tool.name
        assert tool.description.strip(), tool.name
        assert len(tool.description.strip()) >= 20, tool.name


async def test_instance_param_present(built_server) -> None:
    for tool in await built_server.list_tools():
        props = (tool.inputSchema or {}).get("properties", {})
        if tool.name in NO_INSTANCE:
            assert "instance" not in props, tool.name
        else:
            assert "instance" in props, tool.name


async def test_server_name(built_server) -> None:
    assert built_server.name == "roshan-alefba-mcp"
