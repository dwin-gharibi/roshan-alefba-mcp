"""Tests for the Alefba download / export tools (HTTP mocked with respx)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from roshan_alefba_mcp.tools.download import register as register_download

from .conftest import BASE_URL


def _make_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("test")
    register_download(mcp)
    return mcp


def _payload(result):
    return result[1] if isinstance(result, tuple) else result


@pytest.fixture
def server(configure_default: None):
    return _make_server()


@respx.mock
async def test_download_original(server) -> None:
    route = respx.post(f"{BASE_URL}/api/download_original/").mock(
        return_value=httpx.Response(
            200, json={"download_link": "https://x.com/signed?sig=abc&expires=30"}
        )
    )
    payload = _payload(
        await server.call_tool(
            "alefba_download_original", {"document_url": "https://x.com/a.pdf"}
        )
    )
    assert payload["download_link"].startswith("https://x.com/signed")
    sent = json.loads(route.calls.last.request.content)
    assert sent["document_url"] == "https://x.com/a.pdf"


@respx.mock
async def test_download_original_invalid_url(server) -> None:
    payload = _payload(
        await server.call_tool("alefba_download_original", {"document_url": "x"})
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_download_pdf_no_save(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_download_pdf", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["kind"] == "pdf"
    assert payload["download_url"].endswith("/api/download_pdf/")
    assert payload["request_payload"]["quality"] == 100
    assert payload["request_payload"]["color"] is True
    assert "img_format" not in payload["request_payload"]


@respx.mock
async def test_download_pdf_img_format(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_download_pdf",
            {"document_url": "https://x.com/a.jpg", "img_format": "JPEG"},
        )
    )
    assert payload["request_payload"]["img_format"] == "jpg"


@respx.mock
async def test_download_pdf_bad_img_format(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_download_pdf",
            {"document_url": "https://x.com/a.jpg", "img_format": "gif"},
        )
    )
    assert payload["error"] == "invalid_input"


@respx.mock
async def test_download_pdf_save(server, tmp_path: Path) -> None:
    respx.post(f"{BASE_URL}/api/download_pdf/").mock(
        return_value=httpx.Response(200, content=b"%PDF-1.4")
    )
    out = tmp_path / "sub" / "out.pdf"
    payload = _payload(
        await server.call_tool(
            "alefba_download_pdf",
            {
                "document_url": "https://x.com/a.jpg",
                "save_path": str(out),
                "quality": 250,
            },
        )
    )
    assert payload["saved_path"] == str(out)
    assert out.read_bytes() == b"%PDF-1.4"
    assert payload["bytes"] == len(b"%PDF-1.4")


@respx.mock
async def test_download_word_save(server, tmp_path: Path) -> None:
    respx.post(f"{BASE_URL}/api/download_word/").mock(
        return_value=httpx.Response(200, content=b"docx")
    )
    out = tmp_path / "out.docx"
    payload = _payload(
        await server.call_tool(
            "alefba_download_word",
            {"document_url": "https://x.com/a.jpg", "save_path": str(out)},
        )
    )
    assert out.read_bytes() == b"docx"
    assert payload["kind"] == "word"


@respx.mock
async def test_download_excel_no_save(server) -> None:
    payload = _payload(
        await server.call_tool(
            "alefba_download_excel", {"document_url": "https://x.com/a.jpg"}
        )
    )
    assert payload["kind"] == "excel"
    assert payload["download_url"].endswith("/api/download_excel/")


@respx.mock
async def test_download_bad_url(server) -> None:
    payload = _payload(
        await server.call_tool("alefba_download_word", {"document_url": "ftp://no"})
    )
    assert payload["error"] == "invalid_input"
