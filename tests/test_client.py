"""Tests for the async RoshanClient (glogin / Bearer / 401-relogin).

All HTTP is mocked with respx; no real network calls are made.
"""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_alefba_mcp.client import RoshanClient, RoshanError
from roshan_alefba_mcp.config import InstanceConfig

from .conftest import (
    ACCESS_TOKEN,
    BASE_URL,
    LOGIN_PATH,
    PASSWORD,
    TOKEN,
    USERNAME,
    mock_login,
)


@pytest.fixture
def client(instance_config: InstanceConfig) -> RoshanClient:
    """Client backed by a static Bearer token (no SSO login)."""
    return RoshanClient(instance_config)


@respx.mock
async def test_static_token_sends_bearer(client: RoshanClient) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"document_url": "u", "pages": []})
    )
    result = await client.post_json("/api/read_document/", {"document_url": "u"})
    assert result["document_url"] == "u"
    assert route.called
    assert route.calls.last.request.headers["Authorization"] == f"Bearer {TOKEN}"
    await client.aclose()


@respx.mock
async def test_static_token_does_not_login(client: RoshanClient) -> None:
    login = respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(200, json={"access_token": "X"})
    )
    respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    await client.get_json("/api/healthcheck/")
    assert not login.called
    await client.aclose()

@respx.mock
async def test_login_obtains_and_uses_bearer(login_config: InstanceConfig) -> None:
    mock_login(respx.mock)
    route = respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    c = RoshanClient(login_config)
    result = await c.get_json("/api/healthcheck/")
    assert result["status"] == "ok"
    assert route.calls.last.request.headers["Authorization"] == f"Bearer {ACCESS_TOKEN}"
    await c.aclose()


@respx.mock
async def test_login_sends_credentials(login_config: InstanceConfig) -> None:
    import json

    login = respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(200, json={"access_token": ACCESS_TOKEN})
    )
    respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    c = RoshanClient(login_config)
    await c.get_json("/api/healthcheck/")
    assert login.called
    sent = json.loads(login.calls.last.request.content)
    assert sent == {"username": USERNAME, "password": PASSWORD}
    await c.aclose()


@respx.mock
async def test_token_is_cached_across_calls(login_config: InstanceConfig) -> None:
    login = respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(200, json={"access_token": ACCESS_TOKEN})
    )
    respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    c = RoshanClient(login_config)
    await c.get_json("/api/healthcheck/")
    await c.get_json("/api/healthcheck/")
    await c.get_json("/api/healthcheck/")
    assert login.call_count == 1
    await c.aclose()


@respx.mock
async def test_relogin_on_401(login_config: InstanceConfig) -> None:
    login = respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        side_effect=[
            httpx.Response(200, json={"access_token": "TOKEN-1"}),
            httpx.Response(200, json={"access_token": "TOKEN-2"}),
        ]
    )
    route = respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        side_effect=[
            httpx.Response(401, json={"detail": "token expired"}),
            httpx.Response(200, json={"status": "ok"}),
        ]
    )
    c = RoshanClient(login_config)
    result = await c.get_json("/api/healthcheck/")
    assert result["status"] == "ok"
    assert login.call_count == 2
    assert route.calls.last.request.headers["Authorization"] == "Bearer TOKEN-2"
    await c.aclose()


@respx.mock
async def test_static_token_401_not_retried(client: RoshanClient) -> None:
    login = respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(200, json={"access_token": "X"})
    )
    respx.get(f"{BASE_URL}/api/healthcheck/").mock(
        return_value=httpx.Response(401, text="unauthorized")
    )
    with pytest.raises(RoshanError) as exc:
        await client.get_json("/api/healthcheck/")
    assert exc.value.status_code == 401
    assert not login.called
    await client.aclose()


@respx.mock
async def test_login_failure_raises(login_config: InstanceConfig) -> None:
    respx.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(403, text="bad credentials")
    )
    c = RoshanClient(login_config)
    with pytest.raises(RoshanError) as exc:
        await c.get_json("/api/healthcheck/")
    assert exc.value.status_code == 403
    await c.aclose()


async def test_no_credentials_raises() -> None:
    cfg = InstanceConfig(base_url=BASE_URL)
    c = RoshanClient(cfg)
    with pytest.raises(RoshanError):
        await c.get_json("/api/healthcheck/")
    await c.aclose()


@respx.mock
async def test_non_2xx_raises(client: RoshanClient) -> None:
    respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(403, text="forbidden")
    )
    with pytest.raises(RoshanError) as exc:
        await client.post_json("/api/read_document/", {})
    assert exc.value.status_code == 403
    await client.aclose()


@respx.mock
async def test_download_returns_bytes(client: RoshanClient) -> None:
    respx.post(f"{BASE_URL}/api/download_pdf/").mock(
        return_value=httpx.Response(200, content=b"%PDF-1.4 data")
    )
    content = await client.post_download("/api/download_pdf/", {"document_url": "u"})
    assert content == b"%PDF-1.4 data"
    await client.aclose()


@respx.mock
async def test_download_via_login_sends_bearer(login_config: InstanceConfig) -> None:
    """Binary downloads also carry the Bearer token from SSO login."""
    mock_login(respx.mock)
    route = respx.post(f"{BASE_URL}/api/download_word/").mock(
        return_value=httpx.Response(200, content=b"docxbytes")
    )
    c = RoshanClient(login_config)
    content = await c.post_download("/api/download_word/", {"document_url": "u"})
    assert content == b"docxbytes"
    assert route.calls.last.request.headers["Authorization"] == f"Bearer {ACCESS_TOKEN}"
    await c.aclose()


@respx.mock
async def test_multipart_upload(client: RoshanClient) -> None:
    route = respx.post(f"{BASE_URL}/api/read_document/").mock(
        return_value=httpx.Response(200, json={"document_url": "uploaded"})
    )
    result = await client.post_multipart(
        "/api/read_document/",
        files={"document": ("a.jpg", b"img")},
        data={"type": "general"},
    )
    assert result["document_url"] == "uploaded"
    assert route.called
    assert route.calls.last.request.headers["Authorization"] == f"Bearer {TOKEN}"
    await client.aclose()


def test_error_redacts_bearer_token() -> None:
    err = RoshanError("Authorization: Bearer supersecret leaked")
    assert "supersecret" not in str(err)
    assert "REDACTED" in str(err)


def test_error_redacts_legacy_token() -> None:
    err = RoshanError("Authorization: Token supersecret leaked")
    assert "supersecret" not in str(err)


def test_error_redacts_credentials() -> None:
    err = RoshanError('{"password": "hunter2", "access_token": "abc123"}')
    text = str(err)
    assert "hunter2" not in text
    assert "abc123" not in text
