"""Database setup: SQLAlchemy engine, session factory and declarative base."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def make_engine(url: str) -> Engine:
    return create_engine(
        url,
        connect_args={
            # The API serves requests from multiple threads.
            "check_same_thread": False,
            # PEP 249 transaction behavior (Python 3.12+): every statement runs
            # inside a transaction, so SAVEPOINTs and DDL roll back correctly.
            # Tests rely on this to undo everything a test wrote.
            "autocommit": False,
        },
    )


def make_session_factory(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, expire_on_commit=False)


def create_tables(engine: Engine) -> None:
    """Create all tables that don't exist yet. Migrations come later if needed."""
    import tripkit.models  # noqa: F401  (registers the models on Base.metadata)

    Base.metadata.create_all(engine)
