"""Tests for the roshan_alefba_docs tool and catalog."""

from __future__ import annotations

from roshan_alefba_mcp import catalog
from roshan_alefba_mcp.tools.docs import register as register_docs


def _make_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("test")
    register_docs(mcp)
    return mcp


def _payload(result):
    return result[1] if isinstance(result, tuple) else result


def test_catalog_has_all_tools() -> None:
    expected = {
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
    assert expected <= set(catalog.TOOLS)
    for meta in catalog.TOOLS.values():
        assert {"endpoint", "method", "summary"} <= set(meta)


async def test_docs_full_catalog() -> None:
    mcp = _make_server()
    payload = _payload(await mcp.call_tool("roshan_alefba_docs", {}))
    assert payload["service"]["name"] == "Alefba"
    assert "docs.roshan-ai.ir" in payload["docs_url"]
    assert len(payload["tools"]) >= 17


async def test_docs_specific_tool() -> None:
    mcp = _make_server()
    payload = _payload(
        await mcp.call_tool("roshan_alefba_docs", {"topic": "alefba_read_document"})
    )
    assert payload["tool"]["name"] == "alefba_read_document"
    assert payload["tool"]["endpoint"] == "/api/read_document/"


async def test_docs_unknown_topic() -> None:
    mcp = _make_server()
    payload = _payload(
        await mcp.call_tool("roshan_alefba_docs", {"topic": "does-not-exist"})
    )
    assert payload["error"] == "unknown_topic"
