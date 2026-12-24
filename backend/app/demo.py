from app.database.connection import SessionLocal, Base, engine
from app.ledger.hash_chain import LedgerEntry, append_entry, verify_chain, compute_hash
from app.ledger.external import publish_head
from app.demo_data import load_demo


def simulate_attack():
    """Edits entry 2 without recalculating hashes. The local check catches it."""
    db = SessionLocal()
    try:
        entry = db.query(LedgerEntry).filter_by(sequence=2).first()
        if entry is None:
            return {"error": "Ledger has no entry 2. Run reset first."}
        entry.details = '{"user": "priya", "note": "edited by attacker"}'
        db.commit()
        return verify_chain(db)
    finally:
        db.close()


def simulate_full_rewrite():
    """Insider rewrites entry 2 onward and recalculates every fingerprint.
    The local chain still passes; only the external anchor can catch it."""
    db = SessionLocal()
    try:
        entries = db.query(LedgerEntry).order_by(LedgerEntry.sequence.asc()).all()
        if len(entries) < 2:
            return {"error": "Need at least 2 entries"}
        entries[1].details = '{"user": "priya", "note": "rewritten by insider"}'
        prev = entries[0].entry_hash
        for e in entries[1:]:
            e.previous_hash = prev
            e.entry_hash = compute_hash(e.sequence, e.action, e.details, e.timestamp, prev)
            prev = e.entry_hash
        db.commit()
        return {"status": "rewritten", "entries_rewritten": len(entries) - 1}
    finally:
        db.close()


def reset_demo():
    """Rebuilds the demo database and a clean ledger, then anchors the new head."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    load_demo()
    db = SessionLocal()
    try:
        append_entry(db, "POLICY_SCAN", {"findings": 2})
        append_entry(db, "REMEDIATION_SIMULATED", {"user": "rahul"})
        append_entry(db, "REMEDIATION_APPLIED", {"user": "rahul", "removed": "Dev Team admin"})
        anchor = publish_head(db)
    finally:
        db.close()
    return {"status": "reset", "anchor_ok": anchor.get("ok", False), "anchor_detail": anchor.get("detail")}
