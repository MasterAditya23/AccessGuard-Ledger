from collections import deque
from sqlalchemy.orm import Session
from app.database.access_models import UserGroup, GroupParent, Group, Permission
from app.database.models import User, Resource


def get_user_group_ids(db: Session, user_id: int) -> list[int]:
    rows = db.query(UserGroup.group_id).filter(UserGroup.user_id == user_id).all()
    return [r.group_id for r in rows]


def get_all_ancestor_groups(db: Session, start_group_ids: list[int]) -> dict[int, list[int]]:
    """Walk upward through parent groups. Returns {group_id: path_from_start}.
    Uses a visited set so cycles cannot cause an endless loop."""
    paths: dict[int, list[int]] = {}
    queue = deque()
    for gid in start_group_ids:
        queue.append((gid, [gid]))

    visited = set()
    while queue:
        group_id, path = queue.popleft()
        if group_id in visited:
            continue
        visited.add(group_id)
        paths[group_id] = path

        parents = db.query(GroupParent.parent_group_id).filter(
            GroupParent.child_group_id == group_id
        ).all()
        for (parent_id,) in parents:
            if parent_id not in visited:
                queue.append((parent_id, path + [parent_id]))
    return paths


def find_access_paths(db: Session, user_id: int, resource_id: int) -> list[dict]:
    """Return every granting path that gives this user access to this resource."""
    direct_group_ids = get_user_group_ids(db, user_id)
    ancestor_paths = get_all_ancestor_groups(db, direct_group_ids)

    results = []

    # Direct user permission
    direct = db.query(Permission).filter(
        Permission.subject_type == "user",
        Permission.subject_id == user_id,
        Permission.resource_id == resource_id,
    ).all()
    for perm in direct:
        results.append({
            "source": "direct_user",
            "action": perm.action,
            "effect": perm.effect,
            "path": [f"user:{user_id}", f"resource:{resource_id}"],
        })

    # Group permissions, through every ancestor group
    for group_id, path in ancestor_paths.items():
        group_perms = db.query(Permission).filter(
            Permission.subject_type == "group",
            Permission.subject_id == group_id,
            Permission.resource_id == resource_id,
        ).all()
        for perm in group_perms:
            full_path = [f"user:{user_id}"] + [f"group:{g}" for g in path] + [f"resource:{resource_id}"]
            results.append({
                "source": "inherited_group",
                "action": perm.action,
                "effect": perm.effect,
                "path": full_path,
            })
    return results

