# Security model

Plain facts about what LogicMem protects and what it doesn't. Where a fact comes from a dated check, the date is given.

## Access

- Every request needs an API key (`Authorization: Bearer lm_...`), on REST and on MCP, including MCP `initialize` and `tools/list`.
- A key belongs to one workspace. It reads and writes only that workspace. Sending another workspace's `client_id` is refused.
- You can see, rotate and revoke your key on your dashboard at [logicmem.io/dashboard](https://logicmem.io/dashboard).
- Requests over the rate limit get HTTP 429.

## In transit

HTTPS only. The hosted endpoints negotiate TLS 1.3 (checked Dec 4, 2026).

## At rest

From a read of the memory service source on Nov 9, 2026: new memory text is encrypted with Fernet (AES-128-CBC with HMAC) before it is stored. The server holds the key. This is not end-to-end encryption and not a separate key per workspace.

## The audit record

- Calls made through LogicMem (memory writes, recalls, shares, supersedes, recorded actions, deletes) are added to a hash-chained record for your workspace. Each entry includes the SHA-256 hash of the entry before it.
- `logicframe_audit_verify` (or `AuditChain(client).verify()`) asks the server to re-check every link.
- For a check that doesn't rely on our server, save a receipt, export the chain and run [verify/logicmem_verify.py](../verify/README.md) on your own machine.

What it can't do:

- A receipt is a hash, not a signature yet. Only receipts you saved before a change can catch it, and only for entries up to that receipt's head.
- It can't show an event that was never written to LogicMem, or prove a note was true.
- Deleting a memory removes it from live storage and leaves a TOMBSTONE row with no text. Copies can remain in server backups for a while. The full list is in [verify/README.md](../verify/README.md).

LogicMem is a building block for your own record keeping, for example under [EU AI Act Article 12](https://logicmem.io/eu-ai-act-article-12/). It is not a compliance certificate, and nothing here is legal advice.

## Good practice

1. Keep keys in environment variables or a secrets manager, never in code or git.
2. Use a separate key per environment, and revoke a key you think leaked from your dashboard.
3. Give each agent a stable `agent_id` so the record shows who did what.
4. Save audit receipts somewhere other than LogicMem.

## Reporting a vulnerability

See [SECURITY.md](../SECURITY.md) at the top of this repo.
