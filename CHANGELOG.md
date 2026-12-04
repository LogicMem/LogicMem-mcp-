# Changelog

## 0.2.0 (2026-12-04)

Breaking changes, so the kit matches what the hosted service does for a standard key today.

- `client_id` is now optional everywhere and is not sent unless you pass it. The server uses your key's workspace. The old default (`"default"`) made every `log()` and `recall()` call fail with 403.
- New `PermissionDeniedError` for HTTP 403, with the server's reason in the message (previously reported as `ValidationError`).
- `A2AClient.sync()` now reads the server's `new_memories` field. Before, it always returned an empty list. It takes `since` (the server's `sync_timestamp`); `sync_raw()` returns the full answer.
- `A2AClient.share()` replaces `share_memory()` and `write_shared()`.
- New `AuditChain.receipt()` and `AuditChain.export()`, and `LogicMem.verify_audit_chain()`.
- New `verify/logicmem_verify.py`: check an audit export against a saved receipt offline, standard library only, with fixtures.
- `logicmem-server` is now a stdio bridge to the hosted MCP server, so local clients get the same `logicframe_*` tools. It no longer needs `httpx`.
- Removed calls a standard key can't use (the server answers 403): `session()`, `reason()`, `verify()`, `reflect()`, `intelligence()`, agent registry and heartbeat, corrections and DPO, stats, and the `MemoryTools` and `ReasoningEngine` helpers.
- Removed internal operations scripts (synthetic monitor, webhook dispatcher, live contract tests) that don't belong in a client kit.
- Added offline tests (`pytest`, no key or network needed).

Docs

- Rewritten README, quickstart, MCP reference, sharing guide, security model and examples, each checked against the live service on Dec 4, 2026.
- Keys: free account at logicmem.io/signup, or a pilot (pricing on request).
- Contact: info@logicframe.io.

## 0.1.2 (2026-10-24)

Fixes
- `LogicMem.health()` now uses GET (the server rejects POST with 405).
- `AuditChain.health()` now uses GET `/memory/audit` (POST returned 405).
- `A2AClient.sync()` now reads `/memory/shared/updates` and filters out your own entries; it previously called an endpoint that always returned 422. Added `client_id` and `limit` arguments.
- `A2AClient.share_memory()` now uses `category` / `importance` from the `memory` dict when present.
- `ReasoningEngine.confidence()` and `.trace()` now raise `NotImplementedError` pointing to the hosted MCP tools (the REST endpoints they called do not exist and returned 404).
- `logicmem-server`: added `--help`, `--version`, `--api-key`, `--server-url`, `--client-id` (previously `--help` was ignored and the server started); `python -m logicmem.cli` now works; fixed tools that lost `client_id` (list agents and sync crashed), heartbeat now sends fields in the query string, stats uses GET, list agents uses `/memory/org/agents`, outcome takes `entry_id` + `score`; removed `logicmem_memory_reflect` (its endpoint does not exist); server version now matches the package.
- Removed dead duplicate HTTP helper code in `client.py`.
- `ValidationError` and `NetworkError` are now exported from `logicmem`.
- Contract tests: server URLs and log directory can be set by environment variables.

Docs
- Corrected install steps, API-key instructions (keys are issued to pilot teams), tool lists, A2A endpoints and examples to match the code and the live server; removed unverifiable claims.

## 0.1.1

- Initial public release.
