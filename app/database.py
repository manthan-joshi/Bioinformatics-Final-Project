"""
Database configuration.

SQLite chosen for zero-config local dev. Swap the URL to PostgreSQL for
production by setting DATABASE_URL in the environment.
"""
import os
from sqlmodel import create_engine, Session, SQLModel

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./taxa.db")

# check_same_thread is a SQLite-specific quirk needed when sessions cross threads
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, echo=False, connect_args=connect_args)


def init_db() -> None:
    """Create all tables defined on SQLModel metadata."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """FastAPI dependency that yields a short-lived DB session."""
    with Session(engine) as session:
        yield session
