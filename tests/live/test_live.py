"""Live integration tests against a real Alefba instance.

These are skipped unless ``ROSHAN_ALEFBA_LIVE=1`` and credentials are present in
the environment (``ROSHAN_ALEFBA_BASE_URL`` / ``ROSHAN_ALEFBA_TOKEN`` or the
nested instance variables). They make real network calls and are never run in
CI without explicit opt-in.
"""

from __future__ import annotations

import os

import pytest

from roshan_alefba_mcp import build_server

_LIVE = os.environ.get("ROSHAN_ALEFBA_LIVE") == "1"
_HAS_CREDS = bool(
    os.environ.get("ROSHAN_ALEFBA_BASE_URL") or os.environ.get("ROSHAN_ALEFBA_TOKEN")
)

pytestmark = pytest.mark.skipif(
    not (_LIVE and _HAS_CREDS),
    reason="set ROSHAN_ALEFBA_LIVE=1 and credentials to run live tests",
)


def _payload(result):
    return result[1] if isinstance(result, tuple) else result


async def test_live_healthcheck() -> None:
    mcp = build_server()
    payload = _payload(await mcp.call_tool("healthcheck", {}))
    assert payload.get("status") == "ok"


async def test_live_read_document() -> None:
    url = os.environ.get("ROSHAN_ALEFBA_TEST_DOC_URL")
    if not url:
        pytest.skip("set ROSHAN_ALEFBA_TEST_DOC_URL to test reading a document")
    mcp = build_server()
    payload = _payload(
        await mcp.call_tool("alefba_read_document", {"document_url": url})
    )
    assert "pages" in payload or "task_ids" in payload
