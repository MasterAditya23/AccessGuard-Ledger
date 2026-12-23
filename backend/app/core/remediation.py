from sqlalchemy.orm import Session
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths


def get_access_snapshot(db: Session, user: User) -> dict:
    """Return every (resource, action) this user can reach."""
    snapshot = {}
    for resource in db.query(Resource).all():
        paths = find_access_paths(db, user.id, resource.id)
        actions = sorted({p["action"] for p in paths if p["effect"] == "allow"})
        if actions:
            snapshot[resource.name] = actions
    return snapshot


def simulate_fix(db: Session, user: User, violating_permission_id: int) -> dict:
    """Simulate removing one permission. Nothing is saved to the database."""
    before = get_access_snapshot(db, user)

    perm = db.query(Permission).filter_by(id=violating_permission_id).first()
    if perm is None:
        return {"error": "Permission not found"}

    # Temporarily hide the permission in memory
    db.expunge(perm)
    original_id = perm.id
    db.query(Permission).filter_by(id=original_id).delete(synchronize_session=False)
    after = get_access_snapshot(db, user)
    db.rollback()

    lost = {}
    for res, actions in before.items():
        remaining = after.get(res, [])
        removed = [a for a in actions if a not in remaining]
        if removed:
            lost[res] = removed

    return {
        "before": before,
        "after": after,
        "lost_access": lost,
        "legitimate_kept": {res: acts for res, acts in after.items() if res != "Financial Records"},
    }

