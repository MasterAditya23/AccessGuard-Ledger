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

        rahul = User(username="rahul", department="Dev")
        priya = User(username="priya", department="Finance")
        db.add_all([rahul, priya])

        finance_records = Resource(name="Financial Records", sensitivity="high")
        dev_tools = Resource(name="Dev Tools", sensitivity="normal")
        db.add_all([finance_records, dev_tools])

        engineering = Group(name="Engineering", group_type="department")
        dev_team = Group(name="Dev Team", group_type="team")
        finance_team = Group(name="Finance Team", group_type="team")
        db.add_all([engineering, dev_team, finance_team])
        db.flush()

        db.add(UserGroup(user_id=rahul.id, group_id=dev_team.id))
        db.add(UserGroup(user_id=priya.id, group_id=finance_team.id))
        db.add(GroupParent(child_group_id=dev_team.id, parent_group_id=engineering.id))
        db.add(Permission(subject_type="group", subject_id=engineering.id, resource_id=finance_records.id, action="admin", effect="allow"))
        db.add(Permission(subject_type="group", subject_id=dev_team.id, resource_id=dev_tools.id, action="write", effect="allow"))
        db.commit()
        print("Demo data loaded")
    finally:
        db.close()


if __name__ == "__main__":
    load_demo()

