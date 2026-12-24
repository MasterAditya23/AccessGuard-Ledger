from sqlalchemy.orm import Session
from app.database.models import User, Resource
from app.database.access_models import Permission
from app.core.inheritance import find_access_paths

RULE_ADMIN = "NO_INHERITED_ADMIN_ON_HIGH_SENSITIVITY"
RULE_INACTIVE = "NO_ACCESS_FOR_INACTIVE_ACCOUNT"


def granting_permission_id(db, path, resource_id, action):
    """Finds the permission that grants access: the grant on the group just before the resource."""
    if len(path) < 3:
        return None
    token = path[-2]
    if not token.startswith("group:"):
        return None
    group_id = int(token.split(":")[1])
    perm = db.query(Permission).filter_by(
        subject_type="group",
        subject_id=group_id,
        resource_id=resource_id,
        action=action,
        effect="allow",
    ).first()
    return perm.id if perm else None


def check_admin_violation(db: Session, user: User, resource: Resource) -> dict | None:
    """Rule 1: an active user must not hold admin on a high-sensitivity resource through a group."""
    if not user.is_active or resource.sensitivity != "high":
        return None
    for p in find_access_paths(db, user.id, resource.id):
        if p["action"] == "admin" and p["effect"] == "allow" and p["source"] == "inherited_group":
            return {
                "rule": RULE_ADMIN,
                "severity": "critical",
                "user": user.username,
                "resource": resource.name,
                "permission": "admin",
                "permission_id": granting_permission_id(db, p["path"], resource.id, "admin"),
                "path": p["path"],
                "explanation": f"{user.username} has admin access to {resource.name} through inherited group membership.",
            }
    return None


def check_inactive_access(db: Session, user: User, resource: Resource) -> dict | None:
    """Rule 2: an inactive account must not keep any access to a high-sensitivity resource."""
    if user.is_active or resource.sensitivity != "high":
        return None
    for p in find_access_paths(db, user.id, resource.id):
        if p["effect"] == "allow":
            return {
                "rule": RULE_INACTIVE,
                "severity": "critical",
                "user": user.username,
                "resource": resource.name,
                "permission": p["action"],
                "permission_id": granting_permission_id(db, p["path"], resource.id, p["action"]),
                "path": p["path"],
                "explanation": f"{user.username} is inactive but still has {p['action']} access to {resource.name}.",
            }
    return None


def run_scan(db: Session) -> list[dict]:
    findings = []
    users = db.query(User).all()
    resources = db.query(Resource).all()
    for user in users:
        for resource in resources:
            for check in (check_admin_violation, check_inactive_access):
                finding = check(db, user, resource)
                if finding:
                    findings.append(finding)
    return findings
