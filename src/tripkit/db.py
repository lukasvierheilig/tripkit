"""Database setup: SQLAlchemy engine, session factory and declarative base."""

import sqlite3

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def make_engine(url: str) -> Engine:
    engine = create_engine(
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
    event.listen(engine, "connect", _enable_foreign_keys)
    return engine


def _enable_foreign_keys(
    dbapi_connection: sqlite3.Connection, _record: ConnectionPoolEntry
) -> None:
    """SQLite ignores foreign keys (and ON DELETE CASCADE) unless enabled per connection.

    The pragma has no effect inside a transaction, and with ``autocommit=False``
    one is always open — so switch to autocommit just for this statement.
    """
    dbapi_connection.autocommit = True
    _ = dbapi_connection.execute("PRAGMA foreign_keys = ON")
    dbapi_connection.autocommit = False


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine)
