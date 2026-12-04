#!/usr/bin/env python3
"""logicmem_verify.py: check a LogicMem tenant audit-chain export offline.
Python 3.8+, standard library only, no network. Version 1 (2026-11-20).

  python3 logicmem_verify.py export.json [--receipt receipt.json ...] [--exact] [--json]
  python3 logicmem_verify.py join page1.json page2.json ... -o export.json

Exit 0 = VALID, 1 = INVALID, 2 = usage error or unreadable file.

What it checks: the export is the WHOLE chain (seq 1..head_seq, offset 0, not marked partial); the genesis hash;
every entry hash, recomputed from its fields; every prev_hash link; head_seq/head_hash; the receipt embedded in
the export (must name the same head); and every --receipt you kept from earlier. A kept receipt must still be in
the export at the same seq with the same hash, so rewriting or deleting anything it covers is caught.

LIMITS (what it cannot catch until receipts are signed with a KMS key, a later step):
  1. The receipt is a hash, not a signature. It does not prove LogicMem issued it, and anyone holding the
     database can rebuild a chain that verifies against ITSELF (new hashes, new head, new embedded receipt).
     Only a receipt you saved BEFORE the change detects it, and only for entries up to that receipt's head_seq.
  2. Entries after your newest kept receipt can be dropped or rewritten without detection (truncation forgery).
  3. It cannot show an event that was never written to the chain, or that timestamps are true.
  4. It re-hashes "details" exactly as stored; it does not prove what an agent really did or read.
  5. A deleted memory leaves a TOMBSTONE row (ids, agent, time); the deleted text is not in the export, so
     nothing here can prove what the text was.
"""
import hashlib, json, sys

CANON = dict(sort_keys=True, separators=(",", ":"), ensure_ascii=False)
UNHASHED = ("receipt_hash", "signatures")


class Bad(Exception):
    def __init__(self, reason, at=0):
        super().__init__(reason); self.reason, self.at = reason, at


def canon(o): return json.dumps(o, **CANON)
def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def is_hex64(v): return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)
def is_int(v): return isinstance(v, int) and not isinstance(v, bool)


def load(path):
    def no_dupes(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise Bad("duplicate_json_key_" + str(k)[:40])
            d[k] = v
        return d
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=no_dupes)


def genesis_hash(cid, created_at, anchor):
    return sha(canon({"v": 1, "type": "genesis", "client_id": cid, "created_at": created_at, "anchor": anchor}))


def entry_hash(cid, e):
    return sha(canon({"v": 1, "client_id": cid, "seq": e["seq"], "timestamp": e["timestamp"],
                      "operation": e["operation"], "agent_id": e["agent_id"], "entry_id": e["entry_id"],
                      "details": e["details"], "prev_hash": e["prev_hash"]}))


def receipt_hash(r): return sha(canon({k: v for k, v in r.items() if k not in UNHASHED}))


def verify_chain(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("client_id"), str):
        raise Bad("not_an_export")
    if doc.get("chain_version") != 1 or doc.get("algorithm", "sha256") != "sha256":
        raise Bad("unsupported_version")
    ents, hs = doc.get("entries"), doc.get("head_seq")
    if not isinstance(ents, list) or not is_int(hs) or hs < 0:
        raise Bad("bad_structure")
    if ("complete" in doc and doc["complete"] is not True) or doc.get("offset", 0) != 0 or len(ents) != hs:
        raise Bad("incomplete_export: holds %d of %s entries; join every page first" % (len(ents), hs))
    cid, g = doc["client_id"], doc.get("genesis")
    if not g:
        if hs == 0 and doc.get("head_hash") is None:
            return None
        raise Bad("missing_genesis")
    if genesis_hash(cid, g.get("created_at"), g.get("anchor")) != g.get("genesis_hash"):
        raise Bad("bad_genesis")
    prev = g["genesis_hash"]
    for i, e in enumerate(ents, 1):
        if not isinstance(e, dict) or e.get("seq") != i or not is_int(e.get("seq")):
            raise Bad("bad_seq", i)
        for k in ("timestamp", "operation"):
            if not isinstance(e.get(k), str):
                raise Bad("bad_field_" + k, i)
        for k in ("agent_id", "entry_id", "details"):
            if e.get(k) is not None and not isinstance(e.get(k), str):
                raise Bad("bad_field_" + k, i)
        if e.get("prev_hash") != prev:
            raise Bad("bad_link", i)
        if not is_hex64(e.get("hash")) or entry_hash(cid, e) != e["hash"]:
            raise Bad("bad_hash", i)
        prev = e["hash"]
    if prev != doc.get("head_hash"):
        raise Bad("head_mismatch", hs)
    return g["genesis_hash"]


def check_receipt(doc, gh, r, exact, label):
    if not isinstance(r, dict):
        raise Bad(label + "_not_an_object")
    if r.get("receipt_hash") is not None and receipt_hash(r) != r["receipt_hash"]:
        raise Bad(label + "_edited")
    if r.get("client_id") != doc["client_id"]:
        raise Bad(label + "_mismatch_client_id")
    rs = r.get("head_seq")
    if not is_int(rs) or rs < 0:
        raise Bad(label + "_bad_head_seq")
    if rs == 0:
        if r.get("head_hash") is not None or r.get("genesis_hash") not in (None, gh):
            raise Bad(label + "_mismatch_empty")
    else:
        if r.get("genesis_hash") != gh:
            raise Bad(label + "_mismatch_genesis_hash")
        if rs > doc["head_seq"]:
            raise Bad(label + "_export_shorter_than_receipt (truncated or rolled back)", rs)
        if doc["entries"][rs - 1]["hash"] != r.get("head_hash"):
            raise Bad(label + "_mismatch_head_hash (history rewritten)", rs)
    if exact and rs != doc["head_seq"]:
        raise Bad(label + "_not_at_export_head", rs)
    return rs


def verify(doc, receipts=(), exact=False):
    """Returns a result dict; raises Bad on the first failure."""
    gh = verify_chain(doc)
    notes = []
    emb = doc.get("receipt")
    if emb is not None:
        check_receipt(doc, gh, emb, True, "embedded_receipt")
    covered = 0
    for n, r in enumerate(receipts, 1):
        covered = max(covered, check_receipt(doc, gh, r, exact, "receipt%d" % n))
        if r.get("signatures"):
            notes.append("receipt%d carries signatures this version does not check" % n)
    if receipts and covered < doc["head_seq"]:
        notes.append("entries %d..%d are newer than your newest receipt and are not covered by it"
                     % (covered + 1, doc["head_seq"]))
    if not receipts:
        notes.append("no --receipt given: only internal consistency was checked (see LIMITS)")
    notes.append("receipts are unsigned hashes (see LIMITS)")
    return {"valid": True, "client_id": doc["client_id"], "entries": doc["head_seq"],
            "head_hash": doc.get("head_hash"), "receipts_checked": len(receipts), "covered_by_receipts": covered,
            "notes": notes}


def join(pages):
    cid, gen, by_seq = pages[0].get("client_id"), pages[0].get("genesis"), {}
    for p in pages:
        if p.get("client_id") != cid or p.get("genesis") != gen:
            raise Bad("pages_from_different_chains")
        for e in p.get("entries") or []:
            if e.get("seq") in by_seq and by_seq[e.get("seq")] != e:
                raise Bad("pages_disagree", e.get("seq"))
            by_seq[e.get("seq")] = e
    top = max(pages, key=lambda p: p.get("head_seq") or 0)
    hs = top.get("head_seq") or 0
    missing = [s for s in range(1, hs + 1) if s not in by_seq]
    if missing or len(by_seq) != hs:
        raise Bad("missing_pages: %d of %d entries missing, first seq %s" % (len(missing), hs, missing[:1] or "?"))
    for p in pages:
        if p.get("head_seq") and by_seq[p["head_seq"]].get("hash") != p.get("head_hash"):
            raise Bad("page_head_mismatch", p["head_seq"])
    doc = {k: v for k, v in top.items() if k not in ("entries", "warning", "next_offset")}
    doc.update(offset=0, limit=hs, complete=True, next_offset=None, joined_pages=len(pages),
               entries=[by_seq[s] for s in range(1, hs + 1)])
    return doc


def main(argv):
    try:
        if argv[:1] == ["join"]:
            if "-o" not in argv or argv.index("-o") + 1 >= len(argv) or len(argv) < 4:
                print("usage: logicmem_verify.py join page1.json page2.json ... -o export.json"); return 2
            out = argv[argv.index("-o") + 1]
            files = [a for i, a in enumerate(argv[1:], 1) if a != "-o" and argv[i - 1] != "-o"]
            doc = join([load(f) for f in files])
            with open(out, "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, indent=1)
            print("JOINED pages=%d entries=%d -> %s (now run: logicmem_verify.py %s)" % (len(files), doc["head_seq"], out, out))
            return 0
        args, receipts, exact, as_json, export = list(argv), [], False, False, None
        while args:
            a = args.pop(0)
            if a == "--receipt" and args: receipts.append(load(args.pop(0)))
            elif a == "--exact": exact = True
            elif a == "--json": as_json = True
            elif export is None and not a.startswith("--"): export = a
            else: print(__doc__); return 2
        if export is None:
            print(__doc__); return 2
        doc = load(export)
    except Bad as b:
        print("INVALID broken_at=%s reason=%s" % (b.at, b.reason)); return 1
    except (OSError, ValueError) as e:
        print("ERROR cannot read input: %s" % type(e).__name__); return 2
    try:
        res = verify(doc, receipts, exact)
    except Bad as b:
        res = {"valid": False, "broken_at": b.at, "reason": b.reason}
    except (KeyError, TypeError, IndexError, AttributeError) as e:
        res = {"valid": False, "broken_at": 0, "reason": "malformed_export_" + type(e).__name__}
    if as_json:
        print(json.dumps(res, indent=1))
    elif res["valid"]:
        print("VALID client_id=%s entries=%s head_hash=%s receipts=%d covered=%d"
              % (res["client_id"], res["entries"], res["head_hash"], res["receipts_checked"], res["covered_by_receipts"]))
        for n in res["notes"]:
            print("  note: " + n)
    else:
        print("INVALID broken_at=%s reason=%s" % (res["broken_at"], res["reason"]))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
