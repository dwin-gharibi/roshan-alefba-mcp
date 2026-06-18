from __future__ import annotations

import re
from urllib.parse import urlsplit

DOCUMENT_TYPES = ("general", "ID-card", "excel")
DEFAULT_DOCUMENT_TYPE = "general"
MIN_PRIORITY = 1
MAX_PRIORITY = 4
MIN_QUALITY = 0
MAX_QUALITY = 100
IMG_FORMATS = ("png", "jpg")
DEFAULT_IMG_FORMAT = "png"
MAX_URLS = 200

_AUTH_HEADER_RE = re.compile(r"((?:Bearer|Token)\s+)(\S+)", re.IGNORECASE)
_SECRET_KV_RE = re.compile(
    r"(\"?(?:access_token|refresh_token|password|username|token)\"?\s*[:=]\s*\"?)"
    r"([^\"\s,}&]+)",
    re.IGNORECASE,
)


class GuardrailError(ValueError):
    """Raised when an input fails validation."""


def validate_url(url: str, *, field: str = "url") -> str:
    """Validate that ``url`` is a non-empty http(s) URL and return it trimmed."""
    if not isinstance(url, str) or not url.strip():
        raise GuardrailError(f"{field} must be a non-empty string.")
    cleaned = url.strip()
    parts = urlsplit(cleaned)
    if parts.scheme not in ("http", "https"):
        raise GuardrailError(
            f"{field} must be an http(s) URL, got scheme {parts.scheme!r}."
        )
    if not parts.netloc:
        raise GuardrailError(f"{field} must include a host, got {url!r}.")
    return cleaned


def validate_urls(urls: list[str], *, field: str = "urls") -> list[str]:
    """Validate a list of URLs, clamping the count to :data:`MAX_URLS`."""
    if not isinstance(urls, (list, tuple)):
        raise GuardrailError(f"{field} must be a list of URLs.")
    if not urls:
        raise GuardrailError(f"{field} must contain at least one URL.")
    clamped = list(urls[:MAX_URLS])
    return [validate_url(u, field=field) for u in clamped]


def clamp_list(items: list, *, limit: int = MAX_URLS) -> list:
    """Clamp ``items`` to at most ``limit`` entries."""
    if not isinstance(items, (list, tuple)):
        raise GuardrailError("Expected a list.")
    return list(items[:limit])


def normalize_type(value: str | None) -> str:
    """Return a valid document ``type``, defaulting to ``general``."""
    if value is None:
        return DEFAULT_DOCUMENT_TYPE
    if value not in DOCUMENT_TYPES:
        allowed = ", ".join(DOCUMENT_TYPES)
        raise GuardrailError(
            f"type must be one of {allowed}; got {value!r}."
        )
    return value


def clamp_priority(value: int | None) -> int | None:
    """Clamp ``priority`` into the inclusive ``[1, 4]`` range."""
    if value is None:
        return None
    return max(MIN_PRIORITY, min(MAX_PRIORITY, int(value)))


def clamp_quality(value: int | None) -> int | None:
    """Clamp PDF ``quality`` into the inclusive ``[0, 100]`` range."""
    if value is None:
        return None
    return max(MIN_QUALITY, min(MAX_QUALITY, int(value)))


def normalize_img_format(value: str | None) -> str | None:
    """Return a valid PDF image ``img_format`` (png|jpg), or None if unset."""
    if value is None:
        return None
    cleaned = value.strip().lower()
    if cleaned in ("jpeg",):
        cleaned = "jpg"
    if cleaned not in IMG_FORMATS:
        allowed = ", ".join(IMG_FORMATS)
        raise GuardrailError(f"img_format must be one of {allowed}; got {value!r}.")
    return cleaned


def redact_token(text: str) -> str:
    """Redact secrets (Bearer/Token headers, tokens, passwords) in ``text``.

    Handles both the current ``Authorization: Bearer <token>`` scheme and the
    legacy ``Token <token>`` scheme, plus JSON-ish ``access_token`` /
    ``refresh_token`` / ``password`` / ``username`` values so credentials never
    leak into logs or error payloads.
    """
    if not text:
        return text
    redacted = _AUTH_HEADER_RE.sub(r"\1***REDACTED***", text)
    redacted = _SECRET_KV_RE.sub(r"\1***REDACTED***", redacted)
    return redacted
