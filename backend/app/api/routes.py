from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths
from app.core.policy_engine import run_scan
from app.core.remediation import simulate_fix
from app.core.naming import name_for
from app.ledger.hash_chain import LedgerEntry, append_entry
from app.ledger.external import verify_external, publish_head, genesis_hash
from app.anchor import client
from app.realtime.manager import manager
from app.demo import simulate_attack, simulate_full_rewrite, reset_demo

router = APIRouter(prefix="/api")

BAD_STATES = {"FAILED", "ANCHOR_MISMATCH", "INCOMPLETE_HISTORY"}


@router.websocket("/ws/events")
async def events(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.get("/scan")
def scan(db: Session = Depends(get_db)):
    findings = run_scan(db)
    for f in findings:
        f["path_names"] = [name_for(p, db) for p in f["path"]]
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
async def fix_apply(user: str, permission_id: int, db: Session = Depends(get_db)):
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
    anchor = publish_head(db)
    await manager.broadcast({"type": "REMEDIATION_APPLIED", "user": user, "action": removed["action"]})
    return {"status": "applied", "removed": removed, "anchor_published": anchor.get("ok", False)}


@router.post("/ledger/verify")
async def ledger_verify(db: Session = Depends(get_db)):
    result = verify_external(db)
    if result["status"] in BAD_STATES:
        await manager.broadcast({
            "type": "TAMPER_DETECTED",
            "status": result["status"],
            "broken_at_sequence": result.get("broken_at_sequence"),
            "reason": result.get("reason"),
        })
    else:
        await manager.broadcast({"type": "LEDGER_VERIFIED", "status": result["status"]})
    return result


@router.get("/ledger")
def ledger_list(db: Session = Depends(get_db)):
    entries = db.query(LedgerEntry).order_by(LedgerEntry.sequence.asc()).all()
    return [
        {"sequence": e.sequence, "action": e.action, "details": e.details,
         "timestamp": e.timestamp, "entry_hash": e.entry_hash}
        for e in entries
    ]


@router.post("/demo/attack")
async def demo_attack():
    result = simulate_attack()
    await manager.broadcast({
        "type": "TAMPER_DETECTED",
        "status": result.get("status"),
        "broken_at_sequence": result.get("broken_at_sequence"),
        "reason": result.get("reason"),
    })
    return result


@router.post("/demo/rewrite")
def demo_rewrite():
    return simulate_full_rewrite()


@router.post("/demo/reset")
async def demo_reset():
    result = reset_demo()
    await manager.broadcast({"type": "DEMO_RESET"})
    return result


@router.get("/anchor/status")
def anchor_status(db: Session = Depends(get_db)):
    g = genesis_hash(db)
    try:
        client.public_key()
        reachable = True
    except client.AnchorUnavailable:
        reachable = False
    cps = client.checkpoints(g) if (reachable and g) else []
    return {"reachable": reachable, "checkpoints": len(cps), "latest": cps[-1] if cps else None}


@router.post("/anchor/publish")
def anchor_publish(db: Session = Depends(get_db)):
    return publish_head(db)
