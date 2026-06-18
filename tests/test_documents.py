"""Tests for the Alefba document-management tools (HTTP mocked with respx)."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_alefba_mcp.tools.documents import register as register_documents

from .conftest import BASE_URL


def _make_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("test")
    register_documents(mcp)
    return mcp


def _payload(result):
    return result[1] if isinstance(result, tuple) else result


@pytest.fixture
def server(configure_default: None):
    return _make_server()


@respx.mock
async def test_list_documents(server) -> None:
    route = respx.get(f"{BASE_URL}/api/list_documents/").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "https://x.com/a.pdf",
                        "thumbnail": "https://x.com/a.png",
                        "indexed_in_bazz": False,
                        "processed_pages": 2,
                        "page_count": 3,
                        "analyzed": False,
                        "processed_diff": 1,
                        "type": "general",
                        "filename": "a.pdf",
                    }
                ],
                "num_pages": 5,
            },
        )
    )
    payload = _payload(await server.call_tool("alefba_list_documents", {"page": 2}))
    assert payload["num_pages"] == 5
    assert payload["results"][0]["filename"] == "a.pdf"
    assert route.calls.last.request.url.params["page"] == "2"


@respx.mock
async def test_list_documents_default_page(server) -> None:
    route = respx.get(f"{BASE_URL}/api/list_documents/").mock(
        return_value=httpx.Response(200, json={"results": [], "num_pages": 1})
    )
    await server.call_tool("alefba_list_documents", {})
    assert route.calls.last.request.url.params["page"] == "1"


@respx.mock
async def test_list_documents_clamps_page(server) -> None:
    route = respx.get(f"{BASE_URL}/api/list_documents/").mock(
        return_value=httpx.Response(200, json={"results": [], "num_pages": 1})
    )
    await server.call_tool("alefba_list_documents", {"page": 0})
    assert route.calls.last.request.url.params["page"] == "1"


@respx.mock
async def test_detail_document(server) -> None:
    import json

    route = respx.post(f"{BASE_URL}/api/detail_document/").mock(
        return_value=httpx.Response(
            200,
            json={
                "document_url": "https://x.com/a.pdf",
                "thumbnail": "https://x.com/a.png",
                "thumbnails": ["https://x.com/a1.png", "https://x.com/a2.png"],
                "page_urls": ["https://x.com/a.pdf@page=1"],
                "pages": [{"page_url": "https://x.com/a.pdf@page=1"}],
                "document_type": "general",
            },
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_detail_document", {"document_url": "https://x.com/a.pdf"}
        )
    )
    assert payload["document_type"] == "general"
    assert len(payload["thumbnails"]) == 2
    sent = json.loads(route.calls.last.request.content)
    assert sent["document_url"] == "https://x.com/a.pdf"


@respx.mock
async def test_detail_document_invalid_url(server) -> None:
    payload = _payload(
        await server.call_tool("alefba_detail_document", {"document_url": "nope"})
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_document_status(server) -> None:
    respx.post(f"{BASE_URL}/api/document_status/").mock(
        return_value=httpx.Response(
            200,
            json={
                "https://x.com/a.jpg": {
                    "analyzed": True,
                    "processed_pages": 3,
                    "all_pages": 3,
                }
            },
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_document_status", {"document_urls": ["https://x.com/a.jpg"]}
        )
    )
    assert payload["https://x.com/a.jpg"]["analyzed"] is True


@respx.mock
async def test_document_status_empty(server) -> None:
    payload = _payload(
        await server.call_tool("alefba_document_status", {"document_urls": []})
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_document_pages(server) -> None:
    respx.post(f"{BASE_URL}/api/document_pages/").mock(
        return_value=httpx.Response(
            200, json={"document_url": "d", "pages": ["p1", "p2"]}
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_document_pages", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["pages"] == ["p1", "p2"]


@respx.mock
async def test_delete_document(server) -> None:
    respx.post(f"{BASE_URL}/api/delete_document/").mock(
        return_value=httpx.Response(200, json={"message": "Document deleted"})
    )
    payload = _payload(
        await server.call_tool(
            "alefba_delete_document", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["message"] == "Document deleted"
