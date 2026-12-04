"""
LogicMem client
===============

A small client for the LogicMem REST API at https://api.logicmem.io.

Your API key decides which workspace you write to. You do not need to
send a ``client_id``: the server uses the key's own workspace. If you do
send one and it is not that workspace, the server answers 403 and the
SDK raises :class:`~logicmem.exceptions.PermissionDeniedError`.
"""

from __future__ import annotations

from typing import Any

import requests

from logicmem import _http
from logicmem.exceptions import ValidationError


class LogicMem:
    """
    Client for the LogicMem REST API.

    Args:
        api_key: Your LogicMem API key (starts with ``lm_``).
        base_url: REST API base URL. Defaults to https://api.logicmem.io.
        timeout: Request timeout in seconds. Defaults to 30.

    Example:
        >>> import os
        >>> from logicmem import LogicMem
        >>> memory = LogicMem(api_key=os.environ["LOGICMEM_API_KEY"])
        >>> memory.log("Deploy freeze starts Friday.", category="task", importance=8)
        >>> memory.recall("deploy freeze")
    """

    DEFAULT_BASE_URL = "https://api.logicmem.io"
    DEFAULT_TIMEOUT = 30

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
    ):
        if not api_key:
            raise ValidationError("api_key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "logicmem-python",
        })

    # ------------------------------------------------------------------
    # Memory
    # ------------------------------------------------------------------

    def log(
        self,
        text: str,
        category: str = "general",
        importance: int = 7,
        tags: list[str] | None = None,
        source: str = "sdk",
        agent_id: str | None = None,
        client_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Store a memory. The write is added to your workspace's hash-chained
        audit record.

        Args:
            text: What to remember. Be specific: who, what, when, why.
            category: For example general, preference, task, decision.
            importance: 1 to 10. Defaults to 7.
            tags: Optional list of tags.
            source: Where the memory came from (for example "chat",
                "email", "manual"). Defaults to "sdk".
            agent_id: Optional name of the agent writing this memory, so
                the record shows which agent wrote it.
            client_id: Leave this out. The server uses your key's
                workspace. Only send it if you know your workspace ID.

        Returns:
            The server's response, including ``entry_id``.
        """
        payload = _http.drop_none({
            "text": text,
            "category": category,
            "importance": importance,
            "source": source,
            "tags": tags or None,
            "agent_id": agent_id,
            "client_id": client_id,
        })
        return self._post("/memory/log", payload)

    def recall(
        self,
        query: str,
        limit: int = 5,
        client_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search your memories in plain language.

        Args:
            query: What you are looking for.
            limit: Maximum number of results. Defaults to 5.
            client_id: Leave this out (see :meth:`log`).

        Returns:
            A list of matching memories. Each has at least ``entry_id``,
            ``text`` and ``score``.
        """
        payload = _http.drop_none({"query": query, "limit": limit, "client_id": client_id})
        result = self._post("/memory/recall", payload)
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            for key in ("results", "entries"):
                if isinstance(result.get(key), list):
                    return result[key]
        return []

    def health(self) -> dict[str, Any]:
        """Check that the memory service is up."""
        return self._get("/memory/health")

    def verify_audit_chain(self) -> dict[str, Any]:
        """
        Ask the server to re-check your workspace's hash-chained audit
        record. The response includes ``chain_valid`` and ``head_hash``.
        Same as ``AuditChain(client).verify()``.
        """
        return self._get("/memory/audit/verify")

    # ------------------------------------------------------------------
    # HTTP
    # ------------------------------------------------------------------

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return _http.send(self._session, "GET", self.base_url + path, path,
                          self.timeout, params=_http.drop_none(params or {}))

    def _post(self, path: str, payload: dict[str, Any]) -> Any:
        return _http.send(self._session, "POST", self.base_url + path, path,
                          self.timeout, json=payload)

    def __repr__(self) -> str:
        return f"LogicMem(base_url={self.base_url!r})"
