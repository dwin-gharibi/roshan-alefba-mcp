"""Tests for the Alefba OCR / read tools (HTTP mocked with respx)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from roshan_alefba_mcp.tools.ocr import register as register_ocr

from .conftest import BASE_URL


def _make_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("test")
    register_ocr(mcp)
    return mcp


def _payload(result):
    return result[1] if isinstance(result, tuple) else result


@pytest.fixture
def server(configure_default: None):
    return _make_server()


@respx.mock
async def test_read_document_wait(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(
            200,
            json={
                "document_url": "https://x.com/a.jpg",
                "pages": [{"page_url": "p", "text": "hello", "width": 10, "height": 20}],
            },
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_document", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["pages"][0]["text"] == "hello"
    sent = json.loads(route.calls.last.request.content)
    assert sent["document_url"] == "https://x.com/a.jpg"
    assert sent["type"] == "general"
    assert sent["wait"] is True


@respx.mock
async def test_read_document_async(server) -> None:
    respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(202, json={"state": "pending", "task_ids": ["t1"]})
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_document",
            {"document_url": "https://x.com/a.jpg", "wait": False},
        )
    )
    assert payload["state"] == "pending"
    assert payload["task_ids"] == ["t1"]


@respx.mock
async def test_read_document_with_task_id(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"document_url": "u", "pages": []})
    )
    await server.call_tool(
        "alefba_read_document",
        {"document_url": "https://x.com/a.jpg", "task_id": "  task-42  "},
    )
    sent = json.loads(route.calls.last.request.content)
    assert sent["task_id"] == "task-42"


@respx.mock
async def test_read_document_invalid_url(server) -> None:
    payload = _payload(
        await server.call_tool("alefba_read_document", {"document_url": "ftp://no"})
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_read_document_clamps_priority_and_type(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"pages": []})
    )
    await server.call_tool(
        "alefba_read_document",
        {"document_url": "https://x.com/a.jpg", "priority": 9, "type": "excel"},
    )
    sent = json.loads(route.calls.last.request.content)
    assert sent["priority"] == 4
    assert sent["type"] == "excel"


@respx.mock
async def test_read_document_bad_type(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_read_document",
            {"document_url": "https://x.com/a.jpg", "type": "bogus"},
        )
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_upload(server, tmp_path: Path) -> None:
    f = tmp_path / "scan.jpg"
    f.write_bytes(b"imagedata")
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"document_url": "uploaded", "pages": []})
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_document_upload", {"file_path": str(f)}
        )
    )
    assert payload["document_url"] == "uploaded"
    assert route.called
    body = route.calls.last.request.content
    assert b"imagedata" in body


@respx.mock
async def test_upload_missing_file(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_read_document_upload", {"file_path": "/no/such/file.jpg"}
        )
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_get_result(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"document_url": "u", "pages": []})
    )
    payload = _payload(
        await server.call_tool("alefba_get_result", {"task_id": "t1"})
    )
    assert payload["document_url"] == "u"
    sent = json.loads(route.calls.last.request.content)
    assert sent["task_id"] == "t1"
    assert sent["wait"] is False


@respx.mock
async def test_get_result_empty_task_id(server) -> None:
    payload = _payload(await server.call_tool("alefba_get_result", {"task_id": "  "}))
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_read_pages(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_pages/").mock(
        return_value=httpx.Response(200, json={"document_url": "d", "pages": []})
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_pages",
            {"page_urls": ["https://x.com/doc.pdf@page=1", "https://x.com/doc.pdf@page=2"]},
        )
    )
    assert payload["document_url"] == "d"
    sent = json.loads(route.calls.last.request.content)
    assert sent["page_urls"][0].endswith("@page=1")


@respx.mock
async def test_read_pages_empty(server) -> None:
    payload = _payload(await server.call_tool("alefba_read_pages", {"page_urls": []}))
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_read_document_callback(server) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(
            200, json={"state": "processing", "document_url": "https://x.com/a.jpg"}
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_document_callback",
            {
                "document_url": "https://x.com/a.jpg",
                "callback_url": "https://me.com/hook",
            },
        )
    )
    assert payload["state"] == "processing"
    sent = json.loads(route.calls.last.request.content)
    assert sent["callback_url"] == "https://me.com/hook"


@respx.mock
async def test_callback_bad_url(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_read_document_callback",
            {"document_url": "https://x.com/a.jpg", "callback_url": "nope"},
        )
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_api_error_surfaced(server) -> None:
    respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(500, text="boom")
    )
    payload = _payload(
        await server.call_tool(
            "alefba_read_document", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["error"] == "alefba_api_error"
    assert payload["status_code"] == 500


async def test_unknown_instance(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_read_document",
            {"document_url": "https://x.com/a.jpg", "instance": "ghost"},
        )
    )
    assert payload["error"] == "invalid_input"
    assert "ghost" in payload["message"]
