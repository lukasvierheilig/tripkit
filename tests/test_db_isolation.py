"""Guard the test isolation itself: data written in a test must never leak."""

from collections.abc import Iterator

import pytest
from sqlalchemy import (
    Column,
    Connection,
    Engine,
    Integer,
    MetaData,
    String,
    Table,
    func,
    select,
    text,
)
from sqlalchemy.orm import Session

metadata = MetaData()
probe = Table(
    "isolation_probe",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String, nullable=False),
)


@pytest.fixture(scope="module", autouse=True)
def probe_table(db_engine: Engine) -> Iterator[None]:
    metadata.create_all(db_engine)
    yield
    metadata.drop_all(db_engine)


def count(session_or_connection: Session | Connection) -> int:
    return session_or_connection.scalar(select(func.count()).select_from(probe)) or 0


def test_committed_data_is_visible_inside_the_test(db_session: Session) -> None:
    db_session.execute(probe.insert().values(name="a"))
    db_session.commit()

    assert count(db_session) == 1


def test_committed_data_is_invisible_outside_the_test(
    db_session: Session, db_engine: Engine
) -> None:
    db_session.execute(probe.insert().values(name="a"))
    db_session.commit()

    with db_engine.connect() as other_connection:
        assert count(other_connection) == 0


def test_rollback_in_app_code_keeps_earlier_commits(db_session: Session) -> None:
    db_session.execute(probe.insert().values(name="kept"))
    db_session.commit()
    db_session.execute(probe.insert().values(name="discarded"))
    db_session.rollback()

    assert db_session.scalars(select(probe.c.name)).all() == ["kept"]


@pytest.mark.parametrize("run", [1, 2])
def test_each_test_starts_with_an_empty_database(db_session: Session, run: int) -> None:
    assert count(db_session) == 0
    db_session.execute(probe.insert().values(name=f"run {run}"))
    db_session.commit()


def test_foreign_keys_are_enforced(db_session: Session) -> None:
    assert db_session.scalar(text("PRAGMA foreign_keys")) == 1
