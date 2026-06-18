from __future__ import annotations

import os
from collections.abc import Iterator

import httpx
import pytest
import respx

from roshan_alefba_mcp.config import InstanceConfig, get_settings

BASE_URL = "http://test.local"
TOKEN = "TESTTOKEN"
USERNAME = "svc-account"
PASSWORD = "svc-secret"
LOGIN_PATH = "/auth/glogin/"
ACCESS_TOKEN = "ACCESS-FROM-LOGIN"


@pytest.fixture(autouse=True)
def _clean_settings_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Isolate each test from the host environment and the settings cache.

    Every ``ROSHAN_ALEFBA*`` variable is removed so a test starts from a known
    state; individual tests opt in to a configured instance via the
    ``configure_default`` fixture or by setting their own variables.
    """
    for key in list(os.environ):
        if key.startswith("ROSHAN_ALEFBA"):
            monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def instance_config() -> InstanceConfig:
    """A simple instance config with a static Bearer token (no SSO login)."""
    return InstanceConfig(base_url=BASE_URL, token=TOKEN)


@pytest.fixture
def login_config() -> InstanceConfig:
    """An instance config that authenticates via SSO username/password."""
    return InstanceConfig(base_url=BASE_URL, username=USERNAME, password=PASSWORD)


@pytest.fixture
def configure_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure a single default instance via shorthand env vars.

    base URL ``http://test.local``, static token ``TESTTOKEN``.
    """
    monkeypatch.setenv("ROSHAN_ALEFBA_BASE_URL", BASE_URL)
    monkeypatch.setenv("ROSHAN_ALEFBA_TOKEN", TOKEN)
    get_settings.cache_clear()


def mock_login(router: respx.MockRouter, access_token: str = ACCESS_TOKEN) -> None:
    """Register a successful ``POST /auth/glogin/`` route on ``router``."""
    router.post(f"{BASE_URL}{LOGIN_PATH}").mock(
        return_value=httpx.Response(
            200,
            json={
                "access_token": access_token,
                "refresh_token": "REFRESH",
                "token_type": "Bearer",
            },
        )
    )


@pytest.fixture
def respx_mock() -> Iterator[respx.MockRouter]:
    """A respx router that mocks all HTTP traffic for the duration of a test."""
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def built_server(configure_default: None):
    """A fully-assembled FastMCP server with every tool registered.

    The default instance is configured first so the server's tools resolve to
    the mock host.
    """
    from roshan_alefba_mcp import build_server

    return build_server()
