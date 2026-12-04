"""
logicmem-server: a local stdio bridge to the hosted LogicMem MCP server
=======================================================================

Some MCP clients can only start a local command; they cannot connect to
a remote URL. ``logicmem-server`` is that command. It reads MCP JSON-RPC
messages from stdin, one per line, forwards each one to
https://mcp.logicmem.io/mcp with your API key, and writes the reply to
stdout. Your agent sees the same ``logicframe_*`` tools as a direct
connection.

If your client supports remote (streamable HTTP) MCP servers, connect it
to https://mcp.logicmem.io/mcp directly instead; you do not need this.

Configuration:
    LOGICMEM_API_KEY      your API key (lm_...), or --api-key
    LOGICMEM_MCP_URL      hosted MCP URL (default https://mcp.logicmem.io/mcp)
    LOGICMEM_TIMEOUT      request timeout in seconds (default 60)

Only requests and notifications sent by your client are forwarded.
Server-initiated push messages (live share notifications) need a direct
connection with a listening stream; through this bridge, call
``logicframe_memory_sync_check`` to catch up.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any

from logicmem import __version__

DEFAULT_MCP_URL = "https://mcp.logicmem.io/mcp"


class Bridge:
    def __init__(self, url: str, api_key: str, timeout: float = 60.0):
        self.url = url
        self.api_key = api_key
        self.timeout = timeout
        self.session_id: str | None = None

    def _headers(self) -> dict[str, str]:
        h = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": f"logicmem-server/{__version__}",
        }
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        if self.session_id:
            h["Mcp-Session-Id"] = self.session_id
        return h

    @staticmethod
    def _parse(body: str, content_type: str) -> list[dict[str, Any]]:
        """Return the JSON-RPC messages in a JSON or SSE response body."""
        body = body.strip()
        if not body:
            return []
        if "text/event-stream" in content_type:
            out = []
            for block in body.split("\n\n"):
                data = "\n".join(
                    line[5:].lstrip() for line in block.splitlines() if line.startswith("data:")
                )
                if data:
                    out.append(json.loads(data))
            return out
        parsed = json.loads(body)
        return parsed if isinstance(parsed, list) else [parsed]

    def forward(self, message: dict[str, Any]) -> list[dict[str, Any]]:
        req = urllib.request.Request(
            self.url, data=json.dumps(message).encode(), headers=self._headers(), method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.session_id = sid
                return self._parse(resp.read().decode(), resp.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace") if e.fp else ""
            try:
                msgs = self._parse(text, e.headers.get("Content-Type", "") if e.headers else "")
                if msgs:
                    return msgs
            except Exception:
                pass
            return [self._error(message, -32000, f"LogicMem MCP server returned HTTP {e.code}: {text[:300]}")]
        except Exception as e:  # network errors, timeouts
            return [self._error(message, -32000, f"Could not reach {self.url}: {e}")]

    @staticmethod
    def _error(message: dict[str, Any], code: int, text: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": code, "message": text}}


def run(bridge: Bridge) -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        replies = bridge.forward(message)
        if "id" not in message:  # a notification: no reply expected
            continue
        for reply in replies:
            sys.stdout.write(json.dumps(reply) + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="logicmem-server",
        description=(
            "Local stdio bridge to the hosted LogicMem MCP server. Normally "
            "started by your MCP client, not by hand."
        ),
        epilog="Get a key at https://logicmem.io/signup",
    )
    parser.add_argument("--api-key", help="LogicMem API key (default: $LOGICMEM_API_KEY)")
    parser.add_argument("--url", help=f"Hosted MCP URL (default: $LOGICMEM_MCP_URL or {DEFAULT_MCP_URL})")
    parser.add_argument("--version", action="version", version=f"logicmem {__version__}")
    opts = parser.parse_args(argv)

    api_key = opts.api_key or os.getenv("LOGICMEM_API_KEY", "")
    url = opts.url or os.getenv("LOGICMEM_MCP_URL", DEFAULT_MCP_URL)
    timeout = float(os.getenv("LOGICMEM_TIMEOUT", "60"))
    if not api_key:
        sys.stderr.write(
            "[logicmem] no API key set (LOGICMEM_API_KEY or --api-key); "
            "the server will refuse every call.\n"
        )
    sys.stderr.write(f"[logicmem] bridging stdio to {url}\n")
    sys.stderr.flush()
    run(Bridge(url, api_key, timeout))


if __name__ == "__main__":
    main()
