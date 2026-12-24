from app.ledger.hash_chain import LedgerEntry, verify_chain
from app.anchor import client


def genesis_hash(db):
    first = db.query(LedgerEntry).order_by(LedgerEntry.sequence.asc()).first()
    return first.entry_hash if first else None


def publish_head(db) -> dict:
    head = db.query(LedgerEntry).order_by(LedgerEntry.sequence.desc()).first()
    if head is None:
        return {"ok": False, "detail": "Ledger is empty"}
    try:
        return client.publish(genesis_hash(db), head.sequence, head.entry_hash)
    except client.AnchorUnavailable:
        return {"ok": False, "status": "PENDING", "detail": "Anchor unreachable; checkpoint pending"}


def verify_external(db) -> dict:
    local = verify_chain(db)
    if local["status"] != "VERIFIED":
        return {**local, "layer": "local"}

    g = genesis_hash(db)
    if g is None:
        return {"status": "VERIFIED", "entries_checked": 0, "layer": "external"}

    try:
        pub = client.public_key()
        cps = client.checkpoints(g)
    except client.AnchorUnavailable:
        return {"status": "UNAVAILABLE", "reason": "External anchor service is not reachable", "layer": "external"}

    if not cps:
        return {"status": "PENDING_ANCHOR", "reason": "No external checkpoint exists for this ledger yet", "layer": "external"}

    for cp in cps:
        if not client.verify_signature(cp, pub):
            return {"status": "ANCHOR_MISMATCH", "reason": "External checkpoint signature is invalid",
                    "broken_at_sequence": cp["sequence"], "layer": "external"}

    for prev, cur in zip(cps, cps[1:]):
        if cur["prev_receipt"] != prev["receipt_hash"]:
            return {"status": "ANCHOR_MISMATCH", "reason": "External checkpoint history was altered",
                    "broken_at_sequence": cur["sequence"], "layer": "external"}

    latest = cps[-1]
    entry = db.query(LedgerEntry).filter_by(sequence=latest["sequence"]).first()
    if entry is None:
        return {"status": "INCOMPLETE_HISTORY", "reason": "Ledger is shorter than the anchored checkpoint",
                "broken_at_sequence": latest["sequence"], "layer": "external"}

    if entry.entry_hash != latest["latest_hash"]:
        return {"status": "ANCHOR_MISMATCH", "reason": "History no longer matches the externally anchored record",
                "broken_at_sequence": latest["sequence"], "layer": "external"}

    return {"status": "VERIFIED", "entries_checked": local["entries_checked"],
            "anchored_at_sequence": latest["sequence"], "checkpoints": len(cps), "layer": "external"}
