from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths
from app.core.policy_engine import run_scan
from app.ledger.hash_chain import LedgerEntry, verify_chain

router = APIRouter(prefix="/api")


@router.get("/scan")
def scan(db: Session = Depends(get_db)):
    findings = run_scan(db)
    return {"count": len(findings), "findings": findings}


@router.get("/access")
def access(user: str, resource: str, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(username=user).first()
    r = db.query(Resource).filter_by(name=resource).first()
    if u is None or r is None:
        raise HTTPException(status_code=404, detail="User or resource not found")
    return {"user": user, "resource": resource, "paths": find_access_paths(db, u.id, r.id)}


@router.post("/ledger/verify")
def ledger_verify(db: Session = Depends(get_db)):
    return verify_chain(db)


@router.get("/ledger")
def ledger_list(db: Session = Depends(get_db)):
    entries = db.query(LedgerEntry).order_by(LedgerEntry.sequence.asc()).all()
    return [
        {"sequence": e.sequence, "action": e.action, "details": e.details,
         "timestamp": e.timestamp, "entry_hash": e.entry_hash}
        for e in entries
    ]

