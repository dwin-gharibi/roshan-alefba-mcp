"""Tests for configuration and multi-instance resolution."""

from __future__ import annotations

import pytest

from roshan_alefba_mcp.config import (
    DEFAULT_BASE_URL,
    DEFAULT_INSTANCE_NAME,
    InstanceConfig,
    get_settings,
)


def test_synthesizes_default_from_nothing() -> None:
    settings = get_settings()
    assert DEFAULT_INSTANCE_NAME in settings.instances
    cfg = settings.resolve()
    assert cfg.base_url == DEFAULT_BASE_URL
    assert cfg.token is None
    assert cfg.username is None
    assert cfg.password is None


def test_shorthand_token_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_ALEFBA_BASE_URL", "https://alefba.example.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA_TOKEN", "abc")
    get_settings.cache_clear()
    cfg = get_settings().resolve()
    assert cfg.base_url == "https://alefba.example.ir"
    assert cfg.token == "abc"
    assert cfg.has_credentials is True


def test_shorthand_login_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_ALEFBA_BASE_URL", "https://alefba.example.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA_USERNAME", "svc")
    monkeypatch.setenv("ROSHAN_ALEFBA_PASSWORD", "pw")
    get_settings.cache_clear()
    cfg = get_settings().resolve()
    assert cfg.username == "svc"
    assert cfg.password == "pw"
    assert cfg.token is None
    assert cfg.has_credentials is True


def test_has_credentials() -> None:
    assert InstanceConfig(base_url="https://a.ir").has_credentials is False
    assert InstanceConfig(base_url="https://a.ir", token="t").has_credentials is True
    assert (
        InstanceConfig(base_url="https://a.ir", username="u").has_credentials is False
    )
    assert (
        InstanceConfig(
            base_url="https://a.ir", username="u", password="p"
        ).has_credentials
        is True
    )


def test_nested_instances(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC1__BASE_URL", "https://dc1.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC1__TOKEN", "t1")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__BASE_URL", "https://dc2.ir")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__USERNAME", "svc2")
    monkeypatch.setenv("ROSHAN_ALEFBA__INSTANCES__DC2__PASSWORD", "pw2")
    monkeypatch.setenv("ROSHAN_ALEFBA__DEFAULT_INSTANCE", "dc1")
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.default_instance == "dc1"
    assert set(settings.instance_names()) == {"dc1", "dc2"}
    assert settings.resolve().base_url == "https://dc1.ir"
    assert settings.resolve().token == "t1"
    assert settings.resolve("dc2").base_url == "https://dc2.ir"
    assert settings.resolve("dc2").token is None
    assert settings.resolve("dc2").username == "svc2"
    assert settings.resolve("dc2").password == "pw2"


def test_resolve_unknown_instance_lists_known() -> None:
    settings = get_settings()
    with pytest.raises(ValueError) as exc:
        settings.resolve("nope")
    msg = str(exc.value)
    assert "nope" in msg
    assert "Known instances" in msg


def test_get_settings_cached() -> None:
    assert get_settings() is get_settings()
