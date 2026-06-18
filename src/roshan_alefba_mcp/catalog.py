"""Static metadata describing the Alefba service and its tools.

Used by :mod:`roshan_alefba_mcp.tools.docs` to answer ``roshan_alefba_docs``
queries and by ``examples/inspect_server.py`` to print a human-readable catalog.
Keeping this as plain data (no network) means docs work fully offline.
"""

from __future__ import annotations

DOCS_BASE = "https://docs.roshan-ai.ir"

SERVICE = {
    "name": "Alefba",
    "name_fa": "الفبا",
    "modality": "ocr",
    "summary": (
        "Roshan AI's OCR / document-understanding service for Persian (fa), "
        "Arabic (ar) and English (en). Reads documents and images, fixes "
        "orientation, returns structured text with bounding boxes, and exports "
        "the original file or a searchable PDF, Word or Excel file."
    ),
    "default_base_url": "https://alefba.roshan-ai.ir",
    "docs_url": DOCS_BASE,
    "auth": (
        "SSO login via POST /auth/glogin/ returns a Bearer access_token; all "
        "other requests send 'Authorization: Bearer <access_token>'. A static "
        "token may be supplied directly instead."
    ),
}

TOOLS: dict[str, dict[str, str]] = {
    "alefba_read_document": {
        "endpoint": "/api/read_document/",
        "method": "POST",
        "summary": (
            "Read a document from a URL. Blocks until analyzed by default "
            "(wait=true); set wait=false for async processing returning task "
            "ids. Options: type (general|ID-card|excel), fix_orientation, "
            "word_positions, priority 1-4, optional task_id."
        ),
    },
    "alefba_read_document_upload": {
        "endpoint": "/api/read_document/",
        "method": "POST (multipart)",
        "summary": (
            "Upload a local file (multipart field 'document') and read it as a "
            "document, with the same options as alefba_read_document."
        ),
    },
    "alefba_get_result": {
        "endpoint": "/api/read_document/",
        "method": "POST",
        "summary": (
            "Fetch / poll the result of an async read using its task_id; set "
            "wait=true to block until the task completes."
        ),
    },
    "alefba_read_pages": {
        "endpoint": "/api/read_pages/",
        "method": "POST",
        "summary": (
            "Read specific pages, each given as a document URL with an @page=N "
            "suffix; returns the same structured result as alefba_read_document."
        ),
    },
    "alefba_list_documents": {
        "endpoint": "/api/list_documents/",
        "method": "GET",
        "summary": (
            "List documents (paginated via page=N): returns results[] with "
            "url, thumbnail, processed_pages, page_count, analyzed, type, "
            "filename, and num_pages for iteration."
        ),
    },
    "alefba_document_status": {
        "endpoint": "/api/document_status/",
        "method": "POST",
        "summary": (
            "Report processing progress for one or more document URLs: per-URL "
            "{analyzed, processed_pages, all_pages}."
        ),
    },
    "alefba_document_pages": {
        "endpoint": "/api/document_pages/",
        "method": "POST",
        "summary": "List the page URLs that make up a previously uploaded document.",
    },
    "alefba_detail_document": {
        "endpoint": "/api/detail_document/",
        "method": "POST",
        "summary": (
            "Fetch full detail for a document: thumbnail, thumbnails[], "
            "page_urls[], pages[] and document_type (may start processing "
            "remaining pages)."
        ),
    },
    "alefba_download_original": {
        "endpoint": "/api/download_original/",
        "method": "POST",
        "summary": (
            "Get a signed, short-lived (~30s) download_link for a document's "
            "original source file (already-processed local files only)."
        ),
    },
    "alefba_download_word": {
        "endpoint": "/api/download_word/",
        "method": "POST",
        "summary": (
            "Download the analyzed document as a Word (.docx) file; optional "
            "save_path streams the bytes to disk."
        ),
    },
    "alefba_download_excel": {
        "endpoint": "/api/download_excel/",
        "method": "POST",
        "summary": (
            "Download the analyzed document as Excel (.xlsx). Requires the "
            "document to have been processed with type=excel."
        ),
    },
    "alefba_download_pdf": {
        "endpoint": "/api/download_pdf/",
        "method": "POST",
        "summary": (
            "Download the analyzed document as a searchable PDF "
            "(quality 0-100, color toggle, img_format png|jpg)."
        ),
    },
    "alefba_delete_document": {
        "endpoint": "/api/delete_document/",
        "method": "POST",
        "summary": "Delete a previously uploaded document and its results.",
    },
    "alefba_read_document_callback": {
        "endpoint": "/api/read_document/",
        "method": "POST",
        "summary": (
            "Start processing a document and receive the result via webhook "
            "(callback_url) instead of polling; returns {state:processing}."
        ),
    },
    "healthcheck": {
        "endpoint": "/api/healthcheck/",
        "method": "GET",
        "summary": "Readiness probe for an Alefba instance ({status, message}).",
    },
    "list_instances": {
        "endpoint": "(local)",
        "method": "-",
        "summary": "List configured Alefba instance names and base URLs (no secrets).",
    },
    "roshan_alefba_docs": {
        "endpoint": "(local)",
        "method": "-",
        "summary": "Return documentation about Alefba and these MCP tools.",
    },
}


def topic_links() -> dict[str, str]:
    """Return doc topic -> URL mapping used by ``roshan_alefba_docs``."""
    return {
        "overview": DOCS_BASE,
        "read_document": f"{DOCS_BASE}/",
        "authentication": f"{DOCS_BASE}/",
        "self-hosting": f"{DOCS_BASE}/",
    }
