"""
Audit chain
===========

Every write made through LogicMem is added to a hash-chained record for
your workspace: each entry carries the hash of the one before it, so a
changed or reordered entry breaks the chain when it is re-checked.

A check tells you whether the entries LogicMem still holds were changed.
It does not prove a note was true, and on its own it does not show that
the newest entries were removed. Save the ``head_hash`` from a check
somewhere outside LogicMem; a later check that no longer reaches that
head shows entries were removed.
"""

from __future__ import annotations

from typing import Any


class AuditChain:
    """Re-check your workspace's tamper-evident audit record."""

    def __init__(self, client: Any):
        self._client = client

    def verify(self) -> dict[str, Any]:
        """
        Ask the server to re-check the hash links in your workspace's
        audit record.

        Returns:
            The server's answer, including ``chain_valid`` (True or False),
            ``failed_at_entry`` (None when clean), ``audit_entries`` and
            ``head_hash``.
        """
        return self._client._get("/memory/audit/verify")

    def receipt(self) -> dict[str, Any]:
        """
        Get a receipt for the current head of your audit record.

        Save it somewhere that is not LogicMem (a file, a ticket, an email
        to yourself). Later, ``verify/logicmem_verify.py`` in this repo can
        check an export against it offline. Receipts are hashed, not
        signed yet; see verify/README.md for what that means.
        """
        return self._client._get("/memory/audit/receipt")

    def export(self, offset: int = 0, limit: int = 5000) -> dict[str, Any]:
        """
        Export one page of your audit record for offline checking.

        If the response has a ``next_offset``, call again with that offset
        and keep every page. Join pages with
        ``python3 logicmem_verify.py join page1.json page2.json -o export.json``.
        """
        return self._client._get("/memory/audit/tenant/export", {"offset": offset, "limit": limit})
