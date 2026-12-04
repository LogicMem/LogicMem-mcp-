"""
Agent-to-agent sharing
======================

One agent shares a note; your other agents on the same workspace can
pick it up. Shares go on the same hash-chained audit record as other
writes, with the sending agent's ``agent_id``.

Agents connected to the hosted MCP server with an open listening stream
(or a configured signed webhook) can be told about a share when it
happens. Any agent can also catch up later with :meth:`A2AClient.sync`.
"""

from __future__ import annotations

from typing import Any

from logicmem.client import LogicMem
from logicmem.exceptions import ValidationError


class A2AClient:
    """
    Share notes between agents on one workspace.

    Args:
        api_key: Your LogicMem API key. Use keys for the same workspace in
            every agent that should see the shares.
        agent_id: A stable name for this agent, for example "researcher".
            Use the same one every time; it is recorded with each share.
        base_url: REST API base URL. Defaults to https://api.logicmem.io.
    """

    def __init__(
        self,
        api_key: str,
        agent_id: str,
        base_url: str = LogicMem.DEFAULT_BASE_URL,
        timeout: float = LogicMem.DEFAULT_TIMEOUT,
    ):
        if not agent_id:
            raise ValidationError("agent_id is required for A2A")
        self.agent_id = agent_id
        self._client = LogicMem(api_key=api_key, base_url=base_url, timeout=timeout)

    def share(
        self,
        text: str,
        category: str = "general",
        importance: int = 7,
        tags: list[str] | None = None,
        is_private: bool = False,
        agent_name: str | None = None,
        client_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Share a note with the other agents on your workspace.

        Args:
            text: The note to share.
            category: For example general, task, decision, context.
            importance: 1 to 10. Defaults to 7.
            tags: Optional tags.
            is_private: Sent to the server as the share's private flag.
            agent_name: Optional display name for this agent.
            client_id: Leave this out; the server uses your key's workspace.

        Returns:
            The server's response, including ``entry_id`` and
            ``shared_with``.
        """
        payload = {
            "agent_id": self.agent_id,
            "agent_name": agent_name,
            "text": text,
            "category": category,
            "importance": importance,
            "tags": tags or None,
            "is_private": is_private,
            "client_id": client_id,
        }
        return self._client._post("/memory/shared/write", {k: v for k, v in payload.items() if v is not None})

    def sync(
        self,
        since: str | None = None,
        client_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Fetch notes other agents shared on your workspace. Shares this
        agent wrote are not included.

        Args:
            since: Optional ISO 8601 time (for example the ``sync_timestamp``
                from your last call). Only shares after it are returned.
            client_id: Leave this out; the server uses your key's workspace.

        Returns:
            A list of shared notes (dicts from the server). The server
            returns a limited recent batch, so a short list does not prove
            nothing else was shared.
        """
        result = self.sync_raw(since=since, client_id=client_id)
        entries = result.get("new_memories", result.get("entries", [])) if isinstance(result, dict) else result
        out = []
        for e in entries or []:
            if not isinstance(e, dict):
                continue
            author = e.get("from_agent_id") or e.get("agent_id")
            if author == self.agent_id:
                continue
            out.append(e)
        return out

    def sync_raw(self, since: str | None = None, client_id: str | None = None) -> dict[str, Any]:
        """Return the server's full shared-updates response, including
        ``sync_timestamp`` to pass as ``since`` next time."""
        params = {"agent_id": self.agent_id, "since": since, "client_id": client_id}
        return self._client._get("/memory/shared/updates", params)
