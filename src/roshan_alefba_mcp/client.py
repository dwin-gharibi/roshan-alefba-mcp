from __future__ import annotations

import asyncio
from typing import Any

import httpx

from .config import InstanceConfig
from .guardrails import redact_token

_LOGIN_PATH = "/auth/glogin/"


class RoshanError(RuntimeError):
    """Raised when the Alefba API returns an error or is unreachable."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(redact_token(message))
        self.status_code = status_code


class RoshanClient:
    """Async client bound to a single Alefba :class:`InstanceConfig`.

    Manages a cached Bearer ``access_token`` (obtained via ``/auth/glogin/`` from
    the instance's username/password, or supplied directly as a static token)
    and transparently re-authenticates once on ``401``.
    """

    def __init__(self, config: InstanceConfig) -> None:
        self._config = config
        self._base_url = config.base_url.rstrip("/")
        self._access_token: str | None = config.token
        self._login_lock = asyncio.Lock()
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={"Accept": "application/json"},
            timeout=config.timeout,
            verify=config.verify_ssl,
        )

    @property
    def base_url(self) -> str:
        """The normalized (trailing-slash-stripped) base URL of this instance."""
        return self._base_url

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    async def __aenter__(self) -> RoshanClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def _login(self) -> str:
        """Obtain (and cache) an access token via ``POST /auth/glogin/``.

        Raises :class:`RoshanError` when the instance has no usable credentials
        or the login itself fails.
        """
        username = self._config.username
        password = self._config.password
        if not (username and password):
            raise RoshanError(
                "No credentials configured for this Alefba instance: set a "
                "static token, or a username and password for SSO login.",
                status_code=401,
            )
        try:
            response = await self._client.post(
                _LOGIN_PATH, json={"username": username, "password": password}
            )
        except httpx.HTTPError as exc:
            raise RoshanError(f"HTTP error during login: {exc}") from exc
        if not response.is_success:
            detail = _safe_text(response)
            raise RoshanError(
                f"Login to {_LOGIN_PATH} failed with status "
                f"{response.status_code}: {detail[:300]}",
                status_code=response.status_code,
            )
        try:
            data = response.json()
        except ValueError as exc:
            raise RoshanError("Login response was not valid JSON.") from exc
        token = data.get("access_token") if isinstance(data, dict) else None
        if not token:
            raise RoshanError("Login response did not contain an access_token.")
        self._access_token = token
        return token

    async def _ensure_token(self) -> str:
        """Return a cached token, logging in (once, guarded) if necessary."""
        if self._access_token:
            return self._access_token
        async with self._login_lock:
            if self._access_token:
                return self._access_token
            return await self._login()

    async def _auth_headers(self) -> dict[str, str]:
        """Build the ``Authorization: Bearer`` header for the current token."""
        token = await self._ensure_token()
        return {"Authorization": f"Bearer {token}"}

    async def _relogin(self) -> dict[str, str]:
        """Force a fresh login (after a 401) and return new auth headers.

        Only reached for username/password instances; static-token instances
        cannot refresh and have their ``401`` surfaced as-is by :meth:`_send`.
        """
        async with self._login_lock:
            self._access_token = None
            return {"Authorization": f"Bearer {await self._login()}"}

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.is_success:
            return
        detail = _safe_text(response)
        message = (
            f"Alefba API request to {response.request.url.path} failed with "
            f"status {response.status_code}: {detail[:500]}"
        )
        raise RoshanError(message, status_code=response.status_code)

    async def _send(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Send an authenticated request, re-logging in once on ``401``.

        Static-token instances cannot re-authenticate, so their ``401`` is
        surfaced as-is.
        """
        headers = await self._auth_headers()
        try:
            response = await self._client.request(
                method,
                path,
                json=json,
                params=params,
                files=files,
                data=data,
                headers=headers,
            )
            if response.status_code == 401 and not self._config.token:
                headers = await self._relogin()
                response = await self._client.request(
                    method,
                    path,
                    json=json,
                    params=params,
                    files=files,
                    data=data,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise RoshanError(f"HTTP error calling {path}: {exc}") from exc
        return response

    def _decode_json(self, response: httpx.Response, path: str) -> Any:
        self._raise_for_status(response)
        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError as exc:
            raise RoshanError(
                f"Alefba API returned non-JSON response from {path}: "
                f"{response.text[:200]}"
            ) from exc


    async def request_json(
        self,
        method: str,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Perform a request and return the decoded JSON body."""
        response = await self._send(method, path, json=json, params=params)
        return self._decode_json(response, path)

    async def post_json(self, path: str, payload: dict[str, Any]) -> Any:
        """POST a JSON payload and return the decoded JSON body."""
        return await self.request_json("POST", path, json=payload)

    async def get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """GET and return the decoded JSON body."""
        return await self.request_json("GET", path, params=params)

    async def post_multipart(
        self,
        path: str,
        *,
        files: dict[str, Any],
        data: dict[str, Any] | None = None,
    ) -> Any:
        """POST multipart form data (used for local file uploads)."""
        response = await self._send("POST", path, files=files, data=data or {})
        return self._decode_json(response, path)

    async def post_download(self, path: str, payload: dict[str, Any]) -> bytes:
        """POST a JSON payload and return the raw response bytes (file download).

        Used for the binary export endpoints (``/api/download_word/`` etc.),
        which return file bytes rather than JSON.
        """
        response = await self._send("POST", path, json=payload)
        self._raise_for_status(response)
        return response.content


def _safe_text(response: httpx.Response) -> str:
    """Best-effort decode of a response body for error messages."""
    try:
        return response.text
    except Exception:
        return ""
