"""SQLite engine, table initialisation and session management."""

from typing import Iterator, Optional

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from backend.config import DATABASE_ECHO, DATABASE_URL


def build_engine(database_url: str, echo: bool = False) -> Engine:
    """Create a SQLite engine with foreign key enforcement switched on."""
    if not database_url.startswith("sqlite"):
        raise ValueError("Only SQLite database URLs are supported.")

    new_engine = create_engine(
        database_url,
        echo=echo,
        # FastAPI may use a session from a different thread than the one that
        # opened the connection.
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(new_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        # SQLite ignores foreign keys unless this is set on every connection.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return new_engine


engine = build_engine(DATABASE_URL, DATABASE_ECHO)


def init_db(target_engine: Optional[Engine] = None) -> None:
    """Create any missing tables. Existing tables and data are left untouched."""
    # Importing the models registers their tables on SQLModel.metadata.
    from backend.models import database_models  # noqa: F401

    SQLModel.metadata.create_all(target_engine or engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency that provides one session per request.

    Callers commit explicitly. Anything left uncommitted is rolled back when
    the session closes.
    """
    with Session(engine) as session:
        yield session
