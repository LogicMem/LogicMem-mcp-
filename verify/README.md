# Checking a LogicMem audit-chain export offline

`logicmem_verify.py` is a single Python file that uses only the standard library (Python 3.8 or later). It needs no network and no packages.

## Usage

1. Save a receipt now and keep it somewhere that is not LogicMem. Any of these works: `AuditChain(client).receipt()` in the Python SDK, `GET https://api.logicmem.io/memory/audit/receipt` with your key, or the `logicframe_audit_export` MCP tool with `receipt_only=true` (save the `receipt` object from its answer).
2. Later, download the export: `AuditChain(client).export()`, `GET https://api.logicmem.io/memory/audit/tenant/export?limit=5000`, or the `logicframe_audit_export` tool. If a page has a `next_offset`, fetch the next page from there and keep every page.
3. If you downloaded pages, join them: `python3 logicmem_verify.py join page1.json page2.json ... -o export.json`.
4. Check the export against the receipt you kept: `python3 logicmem_verify.py export.json --receipt receipt.json`. You can pass `--receipt` more than once. `--exact` also requires the receipt to name the export's own head.

Exit codes:

| Code | Meaning |
|---|---|
| 0 | `VALID ...` |
| 1 | `INVALID broken_at=<seq> reason=<why>` |
| 2 | Usage error or unreadable file |

## What it checks

- The export is the whole chain: entries 1 to head_seq, with nothing missing and no partial page.
- The genesis hash, and every entry hash, recomputed from the entry's fields.
- Every `prev_hash` link.
- The head (`head_seq` and `head_hash`).
- The receipt embedded in the export names the same head.
- Each receipt you kept is still in the export at the same seq, with the same hash.
- Duplicate JSON keys are refused.

## What it cannot catch yet (receipts are hashed, not signed; signing is planned)

1. A receipt does not prove LogicMem issued it. Anyone holding the database can rebuild a chain that verifies against itself. Only a receipt you saved before the change detects it, and only for entries up to that receipt's head.
2. Entries after your newest kept receipt can be dropped or rewritten without detection.
3. It cannot reveal an event that was never written to the chain, or prove that timestamps are true.
4. It re-hashes `details` exactly as stored. It does not prove what an agent actually did or read.
5. Deleted memories:
   - A delete removes the memory from live storage: its text, its vector, and the events and constraints extracted from it.
   - It records the delete with a `TOMBSTONE` row: entry_id, agent, time and reason, no text. That row proves the memory existed and was deleted, not what it said.
   - Older chain rows are never changed, so the chain still verifies.
   - Copies of the text may remain for a while in places the delete doesn't reach: server backups (kept on a rolling schedule), short text excerpts and recall queries in our internal operations log, and some older derived index data that isn't linked to the memory's entry_id. To have those removed too, email info@logicframe.io.

## Golden fixtures (`fixtures/`, built by `make_fixtures.py`, synthetic tenant `acme_demo`)

| Command | Result |
|---|---|
| `export.json` | VALID, 6 entries (LOG, ACTION, RECALL, LOG, SUPERSEDE, TOMBSTONE) |
| `export.json --receipt receipt.json --exact` | VALID, covered 6 |
| `export.json --receipt receipt_before_delete.json` | VALID, covered 5 (the receipt from before the delete covers up to the old head) |
| `export.json --receipt receipt_before_delete.json --exact` | INVALID `receipt1_not_at_export_head` |
| `tampered_details.json` | INVALID `broken_at=2 bad_hash` |
| `truncated.json` | INVALID `incomplete_export` |
| `rewritten_head.json` | VALID on its own. This is limit 1: a self-consistent rewrite. |
| `rewritten_head.json --receipt receipt.json` | INVALID `export_shorter_than_receipt` |
| `page1.json` | INVALID `incomplete_export` |
| `join page1.json page2.json -o j.json`, then `j.json --receipt receipt.json --exact` | VALID |
| `export.json --receipt receipt_edited.json` | INVALID `receipt1_edited` |
| `duplicate_key.json` | INVALID `duplicate_json_key_client_id` |
