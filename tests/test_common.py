"""Tests for guardrails and the common meta tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_alefba_mcp import guardrails as g
from roshan_alefba_mcp.tools.common import register as register_common

from .conftest import BASE_URL


def test_validate_url_ok() -> None:
    assert g.validate_url("https://x.com/a.jpg") == "https://x.com/a.jpg"
    assert g.validate_url("  http://x.com/a  ") == "http://x.com/a"


@pytest.mark.parametrize("bad", ["", "ftp://x.com/a", "not a url", "file:///etc"])
def test_validate_url_rejects(bad: str) -> None:
    with pytest.raises(g.GuardrailError):
        g.validate_url(bad)


def test_validate_urls_clamps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(g, "MAX_URLS", 2)
    out = g.validate_urls(["https://a.com/1", "https://a.com/2", "https://a.com/3"])
    assert len(out) == 2


def test_normalize_type() -> None:
    assert g.normalize_type(None) == "general"
    assert g.normalize_type("excel") == "excel"
    assert g.normalize_type("ID-card") == "ID-card"
    with pytest.raises(g.GuardrailError):
        g.normalize_type("invalid")


def test_clamp_priority() -> None:
    assert g.clamp_priority(None) is None
    assert g.clamp_priority(0) == 1
    assert g.clamp_priority(9) == 4
    assert g.clamp_priority(3) == 3


def test_clamp_quality() -> None:
    assert g.clamp_quality(None) is None
    assert g.clamp_quality(-5) == 0
    assert g.clamp_quality(250) == 100
    assert g.clamp_quality(80) == 80


def test_normalize_img_format() -> None:
    assert g.normalize_img_format(None) is None
    assert g.normalize_img_format("png") == "png"
    assert g.normalize_img_format("JPG") == "jpg"
    assert g.normalize_img_format("jpeg") == "jpg"
    with pytest.raises(g.GuardrailError):
        g.normalize_img_format("gif")


def test_redact_token() -> None:
    assert "secret" not in g.redact_token("Authorization: Bearer secret")
    assert "secret" not in g.redact_token("Authorization: Token secret")
    assert "hunter2" not in g.redact_token('{"password": "hunter2"}')
    assert "abc" not in g.redact_token("access_token=abc")
    assert g.redact_token("") == ""


def _make_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("test")
    register_common(mcp)
    return mcp


@respx.mock
async def test_healthcheck_tool(configure_default: None) -> None:
    respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(200, json={"status": "ok", "message": "up"})
    )
    mcp = _make_server()
    result = await mcp.call_tool("healthcheck", {})
    payload = result[1] if isinstance(result, tuple) else result
    assert payload["status"] == "ok"


async def test_list_instances_no_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC1__BASE_URL", "https://dc1.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC1__TOKEN", "secret-token")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__BASE_URL", "https://dc2.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__USERNAME", "svc-user")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__PASSWORD", "svc-pass")
    from roshan_alefba_mcp.config import get_settings

    get_settings.cache_clear()
    mcp = _make_server()
    result = await mcp.call_tool("list_instances", {})
    payload = result[1] if isinstance(result, tuple) else result
    text = str(payload)
    assert "dc1" in text
    assert "https://dc1.ir" in text
    assert "https://dc2.ir" in text
    assert "secret-token" not in text
    assert "svc-user" not in text
    assert "svc-pass" not in text
