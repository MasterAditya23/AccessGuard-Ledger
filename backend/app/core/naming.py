from app.database.connection import SessionLocal
from app.database.models import User, Resource
from app.database.access_models import Group


def name_for(node_id: str, db=None) -> str:
    """Turns an ID like 'group:7' into its real name, like 'Dev Team'."""
    kind, _, raw = node_id.partition(":")
    try:
        num = int(raw)
    except ValueError:
        return node_id
    close = db is None
    if close:
        db = SessionLocal()
    try:
        if kind == "user":
            row = db.get(User, num)
            return row.username if row else node_id
        if kind == "group":
            row = db.get(Group, num)
            return row.name if row else node_id
        if kind == "resource":
            row = db.get(Resource, num)
            return row.name if row else node_id
        return node_id
    finally:
        if close:
            db.close()
