from app.database.connection import SessionLocal, Base, engine
from app.database.models import User, Resource
from app.database.access_models import Group, UserGroup, GroupParent, Permission
from app.ledger.hash_chain import LedgerEntry, append_entry, verify_chain
from app.demo_data import load_demo


def simulate_attack():
    """Rewrites entry 2 to hide the earlier action. Demo only."""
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


def reset_demo():
    """Rebuilds the demo database and a clean ledger."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    load_demo()
    db = SessionLocal()
    try:
        append_entry(db, "POLICY_SCAN", {"findings": 1})
        append_entry(db, "REMEDIATION_SIMULATED", {"user": "rahul"})
        append_entry(db, "REMEDIATION_APPLIED", {"user": "rahul", "removed": "Financial Records admin"})
    finally:
        db.close()
    return {"status": "reset"}
