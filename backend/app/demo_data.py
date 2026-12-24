from app.database.connection import SessionLocal, Base, engine
from app.database.models import User, Resource
from app.database.access_models import Group, UserGroup, GroupParent, Permission

Base.metadata.create_all(bind=engine)


def load_demo():
    db = SessionLocal()
    try:
        db.query(Permission).delete()
        db.query(GroupParent).delete()
        db.query(UserGroup).delete()
        db.query(Group).delete()
        db.query(Resource).delete()
        db.query(User).delete()
        db.commit()

        people = {
            name: User(username=name, department=dept, is_active=active)
            for name, dept, active in [
                ("rahul", "Engineering", True),
                ("meera", "Engineering", True),
                ("priya", "Finance", True),
                ("arjun", "Operations", True),
                ("sana", "Operations", True),
                ("vikram", "Operations", True),
                ("kiran", "Operations", False),
            ]
        }
        db.add_all(people.values())

        resources = {
            name: Resource(name=name, sensitivity=sens)
            for name, sens in [
                ("Financial Records", "high"),
                ("Dev Tools", "normal"),
                ("Server Logs", "normal"),
                ("Customer Data", "high"),
                ("HR Records", "high"),
            ]
        }
        db.add_all(resources.values())

        groups = {
            name: Group(name=name, group_type=kind)
            for name, kind in [
                ("Engineering", "department"),
                ("Dev Team", "team"),
                ("QA Team", "team"),
                ("Finance", "department"),
                ("Finance Team", "team"),
                ("Operations", "department"),
                ("Ops Team", "team"),
                ("Support Team", "team"),
                ("HR Team", "team"),
            ]
        }
        db.add_all(groups.values())
        db.flush()

        memberships = [
            ("rahul", "Dev Team"), ("meera", "QA Team"), ("priya", "Finance Team"),
            ("arjun", "Ops Team"), ("sana", "HR Team"), ("vikram", "Support Team"),
            ("kiran", "Ops Team"),
        ]
        for user_name, group_name in memberships:
            db.add(UserGroup(user_id=people[user_name].id, group_id=groups[group_name].id))

        parents = [
            ("Dev Team", "Engineering"), ("QA Team", "Engineering"),
            ("Finance Team", "Finance"),
            ("Ops Team", "Operations"), ("Support Team", "Operations"), ("HR Team", "Operations"),
        ]
        for child, parent in parents:
            db.add(GroupParent(child_group_id=groups[child].id, parent_group_id=groups[parent].id))

        grants = [
            ("Dev Team", "Financial Records", "admin", "allow"),
            ("Dev Team", "Dev Tools", "write", "allow"),
            ("QA Team", "Dev Tools", "read", "allow"),
            ("Finance", "Financial Records", "read", "allow"),
            ("Ops Team", "Customer Data", "admin", "allow"),
            ("Ops Team", "Server Logs", "write", "allow"),
            ("Support Team", "Customer Data", "read", "allow"),
            ("HR Team", "HR Records", "read", "allow"),
        ]
        for group_name, res_name, action, effect in grants:
            db.add(Permission(
                subject_type="group",
                subject_id=groups[group_name].id,
                resource_id=resources[res_name].id,
                action=action,
                effect=effect,
            ))
        db.commit()
        print("Demo data loaded")
    finally:
        db.close()


if __name__ == "__main__":
    load_demo()
