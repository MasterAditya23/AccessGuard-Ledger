import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text
from app.database.connection import Base, SessionLocal


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True, index=True)
    sequence = Column(Integer, nullable=False, unique=True)
    action = Column(String, nullable=False)
    details = Column(Text, nullable=False)
    timestamp = Column(String, nullable=False)
    previous_hash = Column(String, nullable=False)
    entry_hash = Column(String, nullable=False)


GENESIS_HASH = "0" * 64


def compute_hash(sequence: int, action: str, details: str, timestamp: str, previous_hash: str) -> str:
    payload = json.dumps(
        {"sequence": sequence, "action": action, "details": details, "timestamp": timestamp, "previous_hash": previous_hash},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_entry(db, action: str, details: dict) -> LedgerEntry:
    last = db.query(LedgerEntry).order_by(LedgerEntry.sequence.desc()).first()
    sequence = 1 if last is None else last.sequence + 1
    previous_hash = GENESIS_HASH if last is None else last.entry_hash
    timestamp = datetime.now(timezone.utc).isoformat()
    details_text = json.dumps(details, sort_keys=True)
    entry_hash = compute_hash(sequence, action, details_text, timestamp, previous_hash)
    entry = LedgerEntry(
        sequence=sequence,
        action=action,
        details=details_text,
        timestamp=timestamp,
        previous_hash=previous_hash,
        entry_hash=entry_hash,
    )
    db.add(entry)
    db.commit()
    return entry


def verify_chain(db) -> dict:
    entries = db.query(LedgerEntry).order_by(LedgerEntry.sequence.asc()).all()
    expected_previous = GENESIS_HASH
    for entry in entries:
        recalculated = compute_hash(entry.sequence, entry.action, entry.details, entry.timestamp, entry.previous_hash)
        if entry.previous_hash != expected_previous:
            return {"status": "FAILED", "broken_at_sequence": entry.sequence, "reason": "previous hash link broken"}
        if recalculated != entry.entry_hash:
            return {"status": "FAILED", "broken_at_sequence": entry.sequence, "reason": "entry content changed"}
        expected_previous = entry.entry_hash
    return {"status": "VERIFIED", "entries_checked": len(entries)}

