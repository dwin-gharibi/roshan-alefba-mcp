"""Alefba (الفبا) export / download tools.

Wrap the four download endpoints. ``download_original`` returns a short-lived
signed link to the source file; ``download_word`` / ``download_excel`` /
``download_pdf`` produce binary exports of the analyzed document. The three
binary exporters either surface the download URL + request payload, or — when a
``save_path`` is given — stream the bytes to disk and return the saved path.

Descriptions are defined as plain (always non-empty) string constants and
passed to ``@mcp.tool(description=...)``.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .. import guardrails as g
from ..client import RoshanClient
from ._base import INSTANCE_HELP
from ._exec import run_with_client

_DESC_DOWNLOAD_ORIGINAL = (
    "Get a signed link to download a document's ORIGINAL source file. "
    "دریافت پیوند دانلود فایل اصلی سند. "
    "Calls POST /api/download_original/ and returns {download_link}. The link is "
    "signed and short-lived (expires ~30s) and only works for already-processed "
    "local files. " + INSTANCE_HELP
)

_DESC_DOWNLOAD_WORD = (
    "Download the analyzed document as a Word (.docx) file. "
    "دریافت سند تحلیل‌شده به صورت فایل ورد. "
    "Calls POST /api/download_word/. Returns the download endpoint info; when "
    "save_path is given the .docx bytes are saved locally and the saved path is "
    "returned. The document must have been processed first. " + INSTANCE_HELP
)

_DESC_DOWNLOAD_EXCEL = (
    "Download the analyzed document as an Excel (.xlsx) file. "
    "دریافت سند تحلیل‌شده به صورت فایل اکسل. "
    "Calls POST /api/download_excel/. The document must have been processed with "
    "type=excel. Returns download info, or the saved path when save_path is "
    "provided. " + INSTANCE_HELP
)

_DESC_DOWNLOAD_PDF = (
    "Download the analyzed document as a searchable PDF. "
    "دریافت سند به صورت پی‌دی‌اف قابل‌جست‌وجو. "
    "Calls POST /api/download_pdf/. quality controls image quality (0-100), "
    "color toggles colour vs. grayscale, and img_format (png|jpg) sets the "
    "embedded image format. Returns download info, or the saved path when "
    "save_path is provided. " + INSTANCE_HELP
)


def register(mcp: FastMCP) -> None:
    """Register the download / export tools on ``mcp``."""

    @mcp.tool(description=_DESC_DOWNLOAD_ORIGINAL)
    async def alefba_download_original(
        document_url: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get a signed link to download a document's original source file.

        Args:
            document_url: URL of an already-processed local document.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            url = g.validate_url(document_url, field="document_url")
            return await client.post_json(
                "/api/download_original/", {"document_url": url}
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_DOWNLOAD_WORD)
    async def alefba_download_word(
        document_url: str,
        save_path: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Download the analyzed document as a Word (.docx) file.

        Args:
            document_url: URL of the analyzed document.
            save_path: Optional local path to write the .docx file to.
            instance: Optional name of the configured Alefba instance to target.
        """
        return await _download(
            instance,
            path="/api/download_word/",
            document_url=document_url,
            save_path=save_path,
            kind="word",
        )

    @mcp.tool(description=_DESC_DOWNLOAD_EXCEL)
    async def alefba_download_excel(
        document_url: str,
        save_path: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Download the analyzed document as an Excel (.xlsx) file.

        Args:
            document_url: URL of the analyzed document (processed as type=excel).
            save_path: Optional local path to write the .xlsx file to.
            instance: Optional name of the configured Alefba instance to target.
        """
        return await _download(
            instance,
            path="/api/download_excel/",
            document_url=document_url,
            save_path=save_path,
            kind="excel",
        )

    @mcp.tool(description=_DESC_DOWNLOAD_PDF)
    async def alefba_download_pdf(
        document_url: str,
        quality: int = 100,
        color: bool = True,
        img_format: str | None = None,
        save_path: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Download the analyzed document as a searchable PDF.

        Args:
            document_url: URL of the analyzed document.
            quality: Image quality from 0 to 100.
            color: Colour output (true) or grayscale (false).
            img_format: Embedded image format, png or jpg (default server-side).
            save_path: Optional local path to write the .pdf file to.
            instance: Optional name of the configured Alefba instance to target.
        """
        def _build_extra() -> dict[str, Any]:
            return {
                "quality": g.clamp_quality(quality),
                "color": bool(color),
                "img_format": g.normalize_img_format(img_format),
            }

        return await _download(
            instance,
            path="/api/download_pdf/",
            document_url=document_url,
            build_extra=_build_extra,
            save_path=save_path,
            kind="pdf",
        )


async def _download(
    instance: str | None,
    *,
    path: str,
    document_url: str,
    build_extra: Callable[[], dict[str, Any]] | None = None,
    save_path: str | None,
    kind: str,
) -> dict[str, Any]:
    """Shared logic for the binary export tools (word / excel / pdf).

    ``build_extra`` is a callable that produces the endpoint-specific payload
    fields; it runs *inside* the guarded closure so any validation error is
    surfaced as a structured ``{"error": ...}`` payload rather than raised.
    """

    async def _call(client: RoshanClient) -> Any:
        url = g.validate_url(document_url, field="document_url")
        payload: dict[str, Any] = {"document_url": url}
        if build_extra is not None:
            extra = build_extra()
            payload.update({k: v for k, v in extra.items() if v is not None})

        result: dict[str, Any] = {
            "kind": kind,
            "endpoint": path,
            "document_url": url,
        }

        if save_path:
            content = await client.post_download(path, payload)
            out = Path(save_path).expanduser()
            if out.parent and not out.parent.exists():
                os.makedirs(out.parent, exist_ok=True)
            out.write_bytes(content)
            result["saved_path"] = str(out)
            result["bytes"] = len(content)
        else:
            result["download_url"] = f"{client.base_url}{path}"
            result["request_payload"] = payload
            result["note"] = (
                "POST request_payload to download_url with your Bearer token, or "
                "call this tool again with save_path to download and save the "
                "file."
            )
        return result

    return await run_with_client(instance, _call)
