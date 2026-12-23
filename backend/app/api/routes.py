from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths
from app.core.policy_engine import run_scan
from app.core.remediation import simulate_fix
from app.ledger.hash_chain import LedgerEntry, verify_chain, append_entry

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


@router.get("/fix/preview")
def fix_preview(user: str, permission_id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(username=user).first()
    if u is None:
        raise HTTPException(status_code=404, detail="User not found")
    result = simulate_fix(db, u, permission_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/fix/apply")
def fix_apply(user: str, permission_id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(username=user).first()
    perm = db.query(Permission).filter_by(id=permission_id).first()
    if u is None or perm is None:
        raise HTTPException(status_code=404, detail="User or permission not found")

    removed = {
        "permission_id": perm.id,
        "subject_type": perm.subject_type,
        "subject_id": perm.subject_id,
        "resource_id": perm.resource_id,
        "action": perm.action,
    }
    db.delete(perm)
    db.commit()

    append_entry(db, "REMEDIATION_APPLIED", {"user": user, **removed})
    return {"status": "applied", "removed": removed}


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
