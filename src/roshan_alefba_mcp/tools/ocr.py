from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .. import guardrails as g
from ..client import RoshanClient
from ._base import INSTANCE_HELP
from ._exec import run_with_client

_DESC_READ_DOCUMENT = (
    "Read (OCR) a document or image from a URL. "
    "استخراج متن از سند یا تصویر با آدرس اینترنتی. "
    "By default the call blocks (wait=true) and returns the full structured "
    "result {document_url, pages:[{page_url,width,height,angle,text,parts:[...]}]} "
    "where each box is 'left top width height' in pixels. Set wait=false to "
    "queue the job and get {state, task_ids} back, then poll with "
    "alefba_get_result. type is one of general, ID-card, excel; priority is "
    "1 (highest) to 4 (lowest). Pass an optional task_id to fetch a queued "
    "result. " + INSTANCE_HELP
)

_DESC_READ_UPLOAD = (
    "Upload a local file and read (OCR) it. "
    "بارگذاری فایل محلی و استخراج متن آن. "
    "Sends the file as multipart form data (field 'document') to Alefba with "
    "the same options as alefba_read_document. Returns the structured OCR "
    "result, or {state, task_ids} when wait=false. " + INSTANCE_HELP
)

_DESC_GET_RESULT = (
    "Fetch or poll the result of an async document read. "
    "دریافت نتیجه پردازش ناهمگام با شناسه کار. "
    "Pass a task_id returned by alefba_read_document(wait=false). If the job is "
    "still running you get {state} (e.g. pending); when done you get the full "
    "document result. Set wait=true to block server-side until completion. "
    + INSTANCE_HELP
)

_DESC_READ_PAGES = (
    "Read (OCR) specific pages of documents. "
    "استخراج متن از صفحات مشخص اسناد. "
    "Each entry in page_urls is a document URL with an @page=N suffix, e.g. "
    "https://example.com/doc.pdf@page=2. Returns the same structured result as "
    "alefba_read_document (or {state, task_ids} async). " + INSTANCE_HELP
)

_DESC_READ_CALLBACK = (
    "Read a document and receive the result via webhook (callback). "
    "پردازش سند و دریافت نتیجه از طریق وب‌هوک. "
    "Instead of polling, Alefba POSTs the result to callback_url when done. "
    "Returns {state:'processing', document_url} immediately. " + INSTANCE_HELP
)


def _read_options(
    *,
    type: str | None,
    fix_orientation: bool | None,
    word_positions: bool | None,
    wait: bool | None,
    priority: int | None,
) -> dict[str, Any]:
    """Build the shared option payload for read endpoints (clamped/validated)."""
    payload: dict[str, Any] = {"type": g.normalize_type(type)}
    if fix_orientation is not None:
        payload["fix_orientation"] = bool(fix_orientation)
    if word_positions is not None:
        payload["word_positions"] = bool(word_positions)
    if wait is not None:
        payload["wait"] = bool(wait)
    priority_clamped = g.clamp_priority(priority)
    if priority_clamped is not None:
        payload["priority"] = priority_clamped
    return payload


def register(mcp: FastMCP) -> None:
    """Register all Alefba OCR / read tools on ``mcp``."""

    @mcp.tool(description=_DESC_READ_DOCUMENT)
    async def alefba_read_document(
        document_url: str,
        type: str = "general",
        fix_orientation: bool = False,
        word_positions: bool = False,
        wait: bool = True,
        priority: int = 1,
        task_id: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Read (OCR) a document or image from a URL.

        Args:
            document_url: URL of the document image or PDF (http/https).
            type: Document type: general, ID-card or excel.
            fix_orientation: Auto-rotate pages to correct orientation.
            word_positions: Include per-word bounding boxes in the result.
            wait: Block until processing completes (true) or queue async (false).
            priority: Processing priority, 1 (highest) to 4 (lowest).
            task_id: Optional task id to fetch a previously queued result.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            payload = _read_options(
                type=type,
                fix_orientation=fix_orientation,
                word_positions=word_positions,
                wait=wait,
                priority=priority,
            )
            payload["document_url"] = g.validate_url(document_url, field="document_url")
            if task_id is not None and str(task_id).strip():
                payload["task_id"] = str(task_id).strip()
            return await client.post_json("/api/read_document/", payload)

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_READ_UPLOAD)
    async def alefba_read_document_upload(
        file_path: str,
        type: str = "general",
        fix_orientation: bool = False,
        word_positions: bool = False,
        wait: bool = True,
        priority: int = 1,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Upload a local file and read (OCR) it.

        Args:
            file_path: Path to a local image or PDF file to upload.
            type: Document type: general, ID-card or excel.
            fix_orientation: Auto-rotate pages to correct orientation.
            word_positions: Include per-word bounding boxes in the result.
            wait: Block until processing completes (true) or queue async (false).
            priority: Processing priority, 1 (highest) to 4 (lowest).
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            path = Path(file_path).expanduser()
            if not path.is_file():
                raise g.GuardrailError(f"file_path not found: {file_path}")
            data = _read_options(
                type=type,
                fix_orientation=fix_orientation,
                word_positions=word_positions,
                wait=wait,
                priority=priority,
            )
            form = {
                k: str(v).lower() if isinstance(v, bool) else str(v)
                for k, v in data.items()
            }
            content = path.read_bytes()
            files = {"document": (path.name, content)}
            return await client.post_multipart(
                "/api/read_document/", files=files, data=form
            )

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_GET_RESULT)
    async def alefba_get_result(
        task_id: str,
        wait: bool = False,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Fetch or poll the result of an async document read.

        Args:
            task_id: Task id returned by an async read.
            wait: Block until the task completes.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            if not isinstance(task_id, str) or not task_id.strip():
                raise g.GuardrailError("task_id must be a non-empty string.")
            payload: dict[str, Any] = {"task_id": task_id.strip(), "wait": bool(wait)}
            return await client.post_json("/api/read_document/", payload)

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_READ_PAGES)
    async def alefba_read_pages(
        page_urls: list[str],
        type: str = "general",
        fix_orientation: bool = False,
        word_positions: bool = False,
        wait: bool = True,
        priority: int = 1,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Read (OCR) specific pages of documents.

        Args:
            page_urls: List of page URLs, each like ".../doc.pdf@page=2".
            type: Document type: general, ID-card or excel.
            fix_orientation: Auto-rotate pages to correct orientation.
            word_positions: Include per-word bounding boxes in the result.
            wait: Block until processing completes (true) or queue async (false).
            priority: Processing priority, 1 (highest) to 4 (lowest).
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            cleaned = _validate_page_urls(page_urls)
            payload = _read_options(
                type=type,
                fix_orientation=fix_orientation,
                word_positions=word_positions,
                wait=wait,
                priority=priority,
            )
            payload["page_urls"] = cleaned
            return await client.post_json("/api/read_pages/", payload)

        return await run_with_client(instance, _call)

    @mcp.tool(description=_DESC_READ_CALLBACK)
    async def alefba_read_document_callback(
        document_url: str,
        callback_url: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Read a document and receive the result via webhook (callback).

        Args:
            document_url: URL of the document image or PDF.
            callback_url: URL that will receive the result when processing ends.
            instance: Optional name of the configured Alefba instance to target.
        """

        async def _call(client: RoshanClient) -> Any:
            payload = {
                "document_url": g.validate_url(document_url, field="document_url"),
                "callback_url": g.validate_url(callback_url, field="callback_url"),
            }
            return await client.post_json("/api/read_document/", payload)

        return await run_with_client(instance, _call)


def _validate_page_urls(page_urls: list[str]) -> list[str]:
    """Validate page URLs while tolerating the ``@page=N`` suffix."""
    if not isinstance(page_urls, (list, tuple)) or not page_urls:
        raise g.GuardrailError("page_urls must contain at least one URL.")
    cleaned: list[str] = []
    for raw in g.clamp_list(list(page_urls)):
        if not isinstance(raw, str) or not raw.strip():
            raise g.GuardrailError("each page URL must be a non-empty string.")
        base = raw.split("@page=", 1)[0]
        g.validate_url(base, field="page_urls")
        cleaned.append(raw.strip())
    return cleaned
