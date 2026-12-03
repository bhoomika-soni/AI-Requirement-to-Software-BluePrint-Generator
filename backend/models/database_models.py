"""SQLite table models.

These are separate from ``schemas.py``, which holds the pipeline's data
contract and is not changed.

Date columns set ``sa_type=DateTime`` explicitly. Newer SQLModel releases
otherwise use a type that rejects datetimes without a timezone, and SQLite
does not keep timezones. All stored times are UTC.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import JSON, Column, DateTime, ForeignKeyConstraint, Index, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Current UTC time. SQLite stores it without timezone information."""
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    email: str = Field(max_length=254, unique=True, index=True)
    password_hash: str
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime)


class Project(SQLModel, table=True):
    __tablename__ = "projects"
    __table_args__ = (
        # Target of the composite foreign key on blueprints.
        UniqueConstraint("id", "user_id", name="uq_projects_id_user"),
        Index("ix_projects_user_created", "user_id", "created_at"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE")
    project_name: str = Field(max_length=200, index=True)
    original_requirement: str
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime)
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_type=DateTime,
        sa_column_kwargs={"onupdate": utc_now},
    )


class Blueprint(SQLModel, table=True):
    __tablename__ = "blueprints"
    __table_args__ = (
        # A blueprint's owner must be the owner of its project.
        ForeignKeyConstraint(
            ["project_id", "user_id"],
            ["projects.id", "projects.user_id"],
            name="fk_blueprints_project_owner",
            ondelete="CASCADE",
        ),
        Index("ix_blueprints_user_created", "user_id", "created_at"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(index=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE")
    # The complete FinalAppConfig returned by the pipeline.
    generated_content: Dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    # The "validation" section of that result, stored separately for querying.
    validation_report: Dict[str, Any] = Field(sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime)


class AuthSession(SQLModel, table=True):
    """One row per active login. Deleting the row revokes the token."""

    __tablename__ = "auth_sessions"

    id: str = Field(primary_key=True, max_length=64)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", index=True)
    # Naive UTC, matching what SQLite returns.
    expires_at: datetime = Field(sa_type=DateTime)
    created_at: datetime = Field(default_factory=utc_now, sa_type=DateTime)