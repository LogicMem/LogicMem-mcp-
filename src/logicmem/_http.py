"""Shared HTTP helpers for the LogicMem SDK (internal)."""

from __future__ import annotations

from typing import Any

import requests

from logicmem.exceptions import (
    AuthenticationError,
    LogicMemError,
    MemoryNotFoundError,
    NetworkError,
    PermissionDeniedError,
    RateLimitError,
    ServerError,
    ValidationError,
)


def _detail(resp: requests.Response) -> str:
    """Pull a readable message out of an error response."""
    try:
        body = resp.json()
    except Exception:
        return resp.text[:500]
    if isinstance(body, dict):
        detail = body.get("detail", body.get("error", body.get("message", body)))
        if isinstance(detail, dict):
            return str(detail.get("error") or detail.get("message") or detail)
        return str(detail)
    return str(body)


def raise_for_status(resp: requests.Response, path: str) -> None:
    """Map an HTTP error status to the matching LogicMem exception."""
    code = resp.status_code
    if code < 400:
        return
    msg = _detail(resp)
    if code == 401:
        raise AuthenticationError(f"Invalid or missing API key: {msg}", status_code=code)
    if code == 403:
        raise PermissionDeniedError(f"{path}: {msg}", status_code=code)
    if code == 404:
        raise MemoryNotFoundError(f"Not found: {path}", status_code=code)
    if code == 429:
        raise RateLimitError(f"Rate limit exceeded: {msg}", status_code=code)
    if code >= 500:
        raise ServerError(f"Server error {code} on {path}", status_code=code)
    raise ValidationError(f"{path}: {msg}", status_code=code)


def send(
    session: requests.Session,
    method: str,
    url: str,
    path: str,
    timeout: float,
    *,
    params: dict[str, Any] | None = None,
    json: dict[str, Any] | None = None,
) -> Any:
    """Send one request and return the decoded JSON body."""
    try:
        resp = session.request(method, url, params=params, json=json, timeout=timeout)
    except requests.exceptions.Timeout as e:
        raise NetworkError(f"Request timed out after {timeout}s: {e}") from e
    except requests.exceptions.ConnectionError as e:
        raise NetworkError(f"Connection failed: {e}") from e
    except requests.exceptions.RequestException as e:
        raise NetworkError(f"Request failed: {e}") from e
    raise_for_status(resp, path)
    try:
        return resp.json()
    except Exception as e:
        raise LogicMemError(f"Could not parse the server response: {e}") from e


def drop_none(d: dict[str, Any]) -> dict[str, Any]:
    """Remove keys whose value is None, so optional fields are not sent."""
    return {k: v for k, v in d.items() if v is not None}
