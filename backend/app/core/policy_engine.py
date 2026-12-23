from sqlalchemy.orm import Session
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths


def get_group_names(path_ids: list[str]) -> list[str]:
    return path_ids


def check_admin_violation(db: Session, user: User, resource: Resource) -> dict | None:
    """Rule: no inherited admin access on a high-sensitivity resource."""
    if resource.sensitivity != "high":
        return None

    paths = find_access_paths(db, user.id, resource.id)
    for p in paths:
        if p["action"] == "admin" and p["effect"] == "allow" and p["source"] == "inherited_group":
            return {
                "rule": "NO_INHERITED_ADMIN_ON_HIGH_SENSITIVITY",
                "severity": "critical",
                "user": user.username,
                "resource": resource.name,
                "permission": "admin",
                "path": p["path"],
                "explanation": f"{user.username} has admin access to {resource.name} through inherited group membership.",
            }
    return None


def run_scan(db: Session) -> list[dict]:
    findings = []
    users = db.query(User).all()
    resources = db.query(Resource).all()
    for user in users:
        for resource in resources:
            finding = check_admin_violation(db, user, resource)
            if finding:
                findings.append(finding)
    return findings

