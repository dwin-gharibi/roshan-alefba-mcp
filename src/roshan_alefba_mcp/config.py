from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_BASE_URL = "https://alefba.roshan-ai.ir"
DEFAULT_INSTANCE_NAME = "default"


class InstanceConfig(BaseModel):
    """Connection + credential settings for a single Alefba deployment."""

    base_url: str = Field(
        default=DEFAULT_BASE_URL,
        description="Base URL of the Alefba API, e.g. https://alefba.roshan-ai.ir",
    )
    token: str | None = Field(
        default=None,
        description=(
            "Static Bearer token sent as 'Authorization: Bearer <token>'. Use "
            "this instead of username/password when SSO login is not desired."
        ),
    )
    username: str | None = Field(
        default=None,
        description="SSO username used with POST /auth/glogin/ to obtain a token.",
    )
    password: str | None = Field(
        default=None,
        description="SSO password used with POST /auth/glogin/ to obtain a token.",
    )
    verify_ssl: bool = Field(
        default=True,
        description="Whether to verify TLS certificates for this instance.",
    )
    timeout: float = Field(
        default=60.0,
        description="Request timeout in seconds.",
    )

    @property
    def has_credentials(self) -> bool:
        """True when this instance has either a static token or login creds."""
        return bool(self.token) or bool(self.username and self.password)


class Settings(BaseSettings):
    """Top-level settings for the server.

    Instances may be provided through the nested ``ROSHAN_ALEFBA__INSTANCES__*``
    environment variables. If none are configured, a ``default`` instance is
    synthesized from the ``ROSHAN_ALEFBA_BASE_URL`` /
    ``ROSHAN_ALEFBA_USERNAME`` / ``ROSHAN_ALEFBA_PASSWORD`` /
    ``ROSHAN_ALEFBA_TOKEN`` shorthand variables (falling back to the public
    Alefba host).
    """

    model_config = SettingsConfigDict(
        env_prefix="ROSHAN_ALEFBA__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    instances: dict[str, InstanceConfig] = Field(default_factory=dict)
    default_instance: str = DEFAULT_INSTANCE_NAME
    log_level: str = "INFO"

    def _synthesize_default(self) -> None:
        """Populate a ``default`` instance from shorthand env vars if needed."""
        if self.instances:
            return
        base_url = os.environ.get("ROSHAN_ALEFBA_BASE_URL", DEFAULT_BASE_URL)
        token = os.environ.get("ROSHAN_ALEFBA_TOKEN")
        username = os.environ.get("ROSHAN_ALEFBA_USERNAME")
        password = os.environ.get("ROSHAN_ALEFBA_PASSWORD")
        self.instances = {
            DEFAULT_INSTANCE_NAME: InstanceConfig(
                base_url=base_url,
                token=token,
                username=username,
                password=password,
            )
        }
        if self.default_instance not in self.instances:
            self.default_instance = DEFAULT_INSTANCE_NAME

    def resolve(self, instance: str | None = None) -> InstanceConfig:
        """Return the :class:`InstanceConfig` for ``instance``.

        When ``instance`` is ``None`` the configured ``default_instance`` is
        used. Raises a clear :class:`KeyError`-style ``ValueError`` listing the
        known instances when the name is unknown.
        """
        name = instance or self.default_instance
        try:
            return self.instances[name]
        except KeyError:
            known = ", ".join(sorted(self.instances)) or "(none configured)"
            raise ValueError(
                f"Unknown Alefba instance {name!r}. Known instances: {known}."
            ) from None

    def instance_names(self) -> list[str]:
        """Sorted list of configured instance names."""
        return sorted(self.instances)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached :class:`Settings`, synthesizing a default if needed."""
    settings = Settings()
    settings._synthesize_default()
    return settings
