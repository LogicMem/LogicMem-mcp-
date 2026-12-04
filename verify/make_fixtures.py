#!/usr/bin/env python3
"""Builds the golden fixtures for logicmem_verify.py (v2 Step 6, spec 5 "Golden fixture"). Deterministic: fixed
timestamps, a synthetic tenant, no real data. Uses the server's own tenant_chain.py to write the chain, so the
fixtures are exactly what the server would export.
  python3 make_fixtures.py [out_dir]   (default: ./fixtures)"""
import copy, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "src")))
import tenant_chain as tc  # noqa: E402

CID = "acme_demo"
T = "2026-11-20T10:%02d:00+00:00"
ISSUED = "2026-11-20T10:30:00+00:00"
M1, M2 = "6f1c3c1e-0b7a-4e0e-9d5e-1a2b3c4d5e01", "6f1c3c1e-0b7a-4e0e-9d5e-1a2b3c4d5e02"


def canon(d):
    return json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def det(refs=None, reason="", **extra):
    r = {"supersedes": [], "superseded_by": None, "related": []}
    r.update(refs or {})
    d = {"dv": 1, "refs": r, "reason": reason, "payload": "omitted"}
    d.update(extra)
    return canon(d)


ROWS = [
    ("LOG", "agent-writer", M1, det(reason="")),
    ("ACTION", "agent-writer", "6f1c3c1e-0b7a-4e0e-9d5e-1a2b3c4d5ea1", canon({
        "dv": 1, "kind": "action", "action": "tool_call", "tool_name": "crm.update", "target": "deal-42", "outcome": "ok",
        "status": "success", "trace_id": "t-1", "run_id": None, "parent_event_id": None, "summary": "updated deal stage",
        "details_len": 0, "payload": "omitted"})),
    ("RECALL", "agent-reader", None, canon({
        "dv": 1, "kind": "recall", "query_fp_alg": "hmac-sha256-v1", "query_fp": "9" * 64, "query_len": 23, "as_of": None,
        "offset": 0, "top_k": 5, "result_count": 1, "entry_ids": [M1], "trace_id": None, "run_id": None, "payload": "omitted"})),
    ("LOG", "agent-writer", M2, det(reason="")),
    ("SUPERSEDE", "agent-writer", M1, det({"superseded_by": M2}, "freeze date moved")),
    ("TOMBSTONE", "agent-admin", M2, det({"related": [M2]}, "customer_delete", kind="tombstone", store="memory",
                                         content="wiped", derived_removed=0)),
]


def write(out, name, obj):
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def rebuild(doc, upto):
    """What someone holding the database could do: a shorter chain with recomputed head and receipt."""
    d = copy.deepcopy(doc)
    d["entries"] = d["entries"][:upto]
    prev = d["genesis"]["genesis_hash"]
    for e in d["entries"]:
        e["prev_hash"] = prev
        e["hash"] = tc.entry_hash(CID, e["seq"], e["timestamp"], e["operation"], e["agent_id"], e["entry_id"], e["details"], prev)
        prev = e["hash"]
    d["head_seq"], d["head_hash"], d["limit"] = upto, prev, upto
    d["receipt"] = tc.make_receipt(CID, d["genesis"]["genesis_hash"], upto, prev, issued_at=ISSUED)
    return d


def main(out):
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="lm-fixture-")
    t = tc.TenantChains(os.path.join(tmp, "chains.db"))
    for i, (op, agent, eid, d) in enumerate(ROWS):
        t.append(CID, op, agent, eid, d, timestamp=T % i)
        if i == len(ROWS) - 2:
            before = t.export(CID, 0, 100)
    full = t.export(CID, 0, 100)
    for d in (before, full):
        d["receipt"]["issued_at"] = ISSUED
        d["receipt"]["receipt_hash"] = tc.receipt_hash(d["receipt"])
    write(out, "export.json", full)
    write(out, "receipt.json", full["receipt"])
    write(out, "receipt_before_delete.json", before["receipt"])
    bad = copy.deepcopy(full); bad["entries"][1]["details"] = bad["entries"][1]["details"].replace("deal-42", "deal-43")
    write(out, "tampered_details.json", bad)
    cut = copy.deepcopy(full); cut["entries"] = cut["entries"][:-1]
    write(out, "truncated.json", cut)
    write(out, "rewritten_head.json", rebuild(full, len(ROWS) - 1))
    p1 = t.export(CID, 0, 4); p2 = t.export(CID, 4, 4)
    for p in (p1, p2):
        p["receipt"]["issued_at"] = ISSUED; p["receipt"]["receipt_hash"] = tc.receipt_hash(p["receipt"])
    write(out, "page1.json", p1)
    write(out, "page2.json", p2)
    edited = dict(full["receipt"], head_seq=3)
    write(out, "receipt_edited.json", edited)
    with open(os.path.join(out, "export.json"), encoding="utf-8") as f:
        raw = f.read()
    with open(os.path.join(out, "duplicate_key.json"), "w", encoding="utf-8") as f:
        f.write(raw.replace('"client_id": "acme_demo",', '"client_id": "acme_demo",\n "client_id": "acme_demo",', 1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fixtures"))
