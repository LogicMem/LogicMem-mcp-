# MCP reference

## Endpoint

| | |
|---|---|
| URL | `https://mcp.logicmem.io/mcp` |
| Transport | MCP streamable HTTP (JSON-RPC 2.0 over HTTPS POST; replies are JSON or an event stream) |
| Auth | `Authorization: Bearer lm_YOUR_API_KEY` on every request |
| Session | The `initialize` reply carries an `Mcp-Session-Id` header. Send it back on later requests. |

Every method needs a key, including `initialize` and `tools/list`. Without one the server answers HTTP 401 with a JSON-RPC error and a `WWW-Authenticate: Bearer` header.

## Try it with curl

```bash
curl -sS -D headers.txt https://mcp.logicmem.io/mcp \
  -H "Authorization: Bearer $LOGICMEM_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"curl","version":"1"}}}'

SID=$(grep -i '^mcp-session-id' headers.txt | awk '{print $2}' | tr -d '\r')

curl -sS https://mcp.logicmem.io/mcp \
  -H "Authorization: Bearer $LOGICMEM_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "Mcp-Session-Id: $SID" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"logicframe_audit_verify","arguments":{}}}'
```

## Tools

The tools a standard key sees (checked Dec 4, 2026). `tools/list` is the source of truth for names and input schemas.

| Tool | What it does |
|------|--------------|
| `logicframe_memory_log` | Store a memory. Required: `text`. Useful: `category`, `importance`, `tags`, `agent_id`. |
| `logicframe_memory_recall` | Search memories in plain language. |
| `logicframe_memory_share` | Share a note with your other agents. Required: `to_agent` (an agent ID, or `all`). Pass `text` and a stable `from_agent`. |
| `logicframe_memory_sync_check` | Catch up on shares from your other agents, newest first. Pass your `agent_id` and, after the first call, the last timestamp you saw. |
| `logicframe_memory_supersede` | Mark older facts as replaced by a newer one. |
| `logicframe_memory_contradiction_candidates` | Before storing a fact, list stored memories it may contradict. Changes nothing. |
| `logicframe_action_log` | Record an action your agent took (tool call, handoff, decision, denial) on the audit record. Required: `agent_id`, `action`. |
| `logicframe_audit_verify` | Re-check the hash chain. Returns `chain_valid`, `failed_at_entry` and `head_hash`. |
| `logicframe_audit_export` | Export the audit chain one page at a time, or only a head-hash receipt (`receipt_only: true`). Check it offline with [verify/logicmem_verify.py](../verify/README.md). |
| `logicframe_data_delete_request` | Delete memories by `entry_id` (up to 20). Call once to preview, then again with `confirm: true`. The chain records each delete as a TOMBSTONE row with no text. |
| `logicframe_health` | Check the connection. |

### Known quirk

`logicframe_memory_sync_check` currently lists `client_id` as required. Send an empty string (`"client_id": ""`) and the server uses your key's workspace. Any other value that isn't your workspace is refused.

## Workspaces and `client_id`

Your key belongs to one workspace. You don't need to send `client_id` anywhere: the server fills in your key's workspace. A different value is refused (REST answers 403).

## Real-time delivery

When an agent shares a note, connected agents that keep the MCP GET event stream open (same `Mcp-Session-Id`) receive a `notifications/message` event of type `new_shared_memory` as it happens. Agents without a listener get the note the next time they call `logicframe_memory_sync_check`. Catch-up returns a limited recent batch, so a short answer is not proof that nothing else was shared. A notification is not the same as the receiving agent acting on it; that depends on the agent's own platform.

## Local stdio bridge

For clients that can only start a local command, `logicmem-server` (in this kit) forwards MCP messages from stdin to the hosted endpoint. See the [README](../README.md#local-stdio-bridge).
