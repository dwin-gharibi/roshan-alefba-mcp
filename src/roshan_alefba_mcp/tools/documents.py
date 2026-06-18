"""Alefba (الفبا) document-management tools.

Cover the lifecycle of documents already known to an Alefba instance: listing
them, inspecting their detail/pages, checking processing status and deleting
them. All tools accept an optional ``instance`` to target a specific self-hosted
deployment.

Descriptions are defined as plain (always non-empty) string constants and
passed to ``@mcp.tool(description=...)`` so the advertised description never
depends on how Python evaluates ``__doc__``.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from .. import guardrails as g
from ..client import RoshanClient
from ._base import INSTANCE_HELP
from ._exec import run_with_client

_DESC_LIST_DOCUMENTS = (
    "List documents known to an Alefba instance, page by page. "
    "فهرست اسناد موجود در سرویس الفبا. "
    "Calls GET /api/list_documents/?page=N and returns "
    "{results:[{url, thumbnail, indexed_in_bazz, processed_pages, page_count, "
    "analyzed, processed_diff, type, filename}], num_pages}. Use num_pages to "
    "iterate; page defaults to 1. " + INSTANCE_HELP
)

_DESC_DOCUMENT_STATUS = (
    "Report processing progress for one or more documents. "
    "گزارش وضعیت پردازش اسناد. "
    "Calls POST /api/document_status/ and returns a mapping of each URL to "
    "{analyzed, processed_pages, all_pages} so you can track async jobs. "
    + INSTANCE_HELP
)

_DESC_DOCUMENT_PAGES = (
    "List the page URLs that make up a previously uploaded document. "
    "فهرست صفحات یک سند بارگذاری‌شده. "
    "Calls POST /api/document_pages/ and returns "
    "{document_url, pages:[page_url, ...]}. " + INSTANCE_HELP
)

_DESC_DETAIL_DOCUMENT = (
    "Fetch full detail for a document (thumbnails, page URLs, pages, type). "
    "دریافت جزئیات کامل یک سند. "
    "Calls POST /api/detail_document/ and returns {document_url, thumbnail, "
    "thumbnails:[...], page_urls:[...], pages:[...], document_type}. May start "
    "processing any remaining pages of the document. " + INSTANCE_HELP
)

_DESC_DELETE_DOCUMENT = (
    "Delete a previously uploaded document and its results. "
    "حذف سند بارگذاری‌شده و نتایج آن. "
    "Calls POST /api/delete_document/ and returns {message} confirming "
    "deletion. " + INSTANCE_HELP
)


def register(mcp: FastMCP) -> None:
    """Register the document-management tools on ``mcp``."""

    @mcp.tool(description=_DESC_LIST_DOCUMENTS)
    async def alefba_list_documents(
        page: int = 1,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List documents known to an Alefba instance, page by page.

        Args:
            page: 1-based page number of the document listing (default 1).
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            page_num = max(1, int(page)) if page is not None else 1
            return await client.get_json(
                "/api/list_documents/", params={"page": page_num}
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_DOCUMENT_STATUS)
    async def alefba_document_status(
        document_urls: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Report processing progress for one or more documents.

        Args:
            document_urls: List of document URLs to check.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            urls = g.validate_urls(document_urls, field="document_urls")
            return await client.post_json(
                "/api/document_status/", {"document_urls": urls}
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_DOCUMENT_PAGES)
    async def alefba_document_pages(
        document_url: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List the page URLs that make up a previously uploaded document.

        Args:
            document_url: URL of the document to inspect.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            url = g.validate_url(document_url, field="document_url")
            return await client.post_json(
                "/api/document_pages/", {"document_url": url}
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_DETAIL_DOCUMENT)
    async def alefba_detail_document(
        document_url: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Fetch full detail for a document.

        Args:
            document_url: URL of the document to describe.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            url = g.validate_url(document_url, field="document_url")
            return await client.post_json(
                "/api/detail_document/", {"document_url": url}
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_DELETE_DOCUMENT)
    async def alefba_delete_document(
        document_url: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Delete a previously uploaded document and its results.

        Args:
            document_url: URL of the document to delete.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            url = g.validate_url(document_url, field="document_url")
            return await client.post_json(
                "/api/delete_document/", {"document_url": url}
            )

        return await run_with_client(instance, _call)
