from app.database.connection import SessionLocal
from app.ledger.hash_chain import LedgerEntry, verify_chain
import pprint

db = SessionLocal()
entry = db.query(LedgerEntry).filter_by(sequence=2).first()
entry.details = "{\"user\": \"priya\"}"
db.commit()
pprint.pprint(verify_chain(db))

