from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from app.database.connection import Base


class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    group_type = Column(String, default="team")


class UserGroup(Base):
    __tablename__ = "user_groups"
    __table_args__ = (UniqueConstraint("user_id", "group_id"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)


class GroupParent(Base):
    __tablename__ = "group_parents"
    __table_args__ = (UniqueConstraint("child_group_id", "parent_group_id"),)

    id = Column(Integer, primary_key=True, index=True)
    child_group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    parent_group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)


class Permission(Base):
    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True)
    subject_type = Column(String, nullable=False)
    subject_id = Column(Integer, nullable=False)
    resource_id = Column(Integer, ForeignKey("resources.id"), nullable=False)
    action = Column(String, nullable=False)
    effect = Column(String, default="allow")

