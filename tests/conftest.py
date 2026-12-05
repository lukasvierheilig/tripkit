"""Shared test fixtures.

Database isolation follows "Pytest Design Patterns" (Miloslav Pojman,
EuroPython 2024): the test database is created once per run, every test runs
inside a transaction that is rolled back afterwards, and the API gets the
test's session injected via ``dependency_overrides``.

Fixture chain::

    db_engine (session) → db_connection → db_session → app → api / backend
"""

from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path
from typing import override

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine
from sqlalchemy.orm import Session
from textual.notifications import SeverityLevel

from tripkit import client as api_client
from tripkit.api.app import create_app
from tripkit.api.deps import get_session
from tripkit.db import make_engine
from tripkit.domain.units import Unit
from tripkit.models import Ingredient, Meal, Member, Trip, create_tables
from tripkit.tui.app import TripkitApp


@pytest.fixture(autouse=True)
def _isolate_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Make sure no test ever touches the real database or a real backend."""
    monkeypatch.setenv("TRIPKIT_DB", str(tmp_path / "unused.db"))
    monkeypatch.setenv("TRIPKIT_API_URL", "http://127.0.0.1:9")  # closed port


@pytest.fixture(scope="session")
def db_engine(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Engine]:
    """A fresh SQLite database with all tables, created once per test run."""
    engine = make_engine(f"sqlite:///{tmp_path_factory.mktemp('db') / 'test.db'}")
    create_tables(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db_connection(db_engine: Engine) -> Iterator[Connection]:
    """A connection with an open transaction that is rolled back after the test."""
    with db_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


@pytest.fixture
def db_session(db_connection: Connection) -> Iterator[Session]:
    """A session joined to the test transaction.

    ``commit()`` and ``rollback()`` in application code only act on a SAVEPOINT,
    so they behave normally but never escape the test's outer transaction.
    """
    with Session(
        bind=db_connection,
        join_transaction_mode="create_savepoint",
    ) as session:
        yield session


@pytest.fixture
def app(db_engine: Engine, db_session: Session) -> Iterator[FastAPI]:
    """The API, using the test's database session for every request."""
    app = create_app(db_engine)
    app.dependency_overrides[get_session] = lambda: db_session
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def api(app: FastAPI) -> Iterator[TestClient]:
    """HTTP client for calling the API in-process."""
    with TestClient(app) as client:
        yield client


@pytest.fixture
def backend(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """Route CLI and TUI requests to the in-process API instead of a real server."""
    monkeypatch.setattr(api_client, "get_client", lambda: TestClient(app))
    return app


class RecordingApp(TripkitApp):
    """The TUI app, remembering its notifications so tests can check them."""

    def __init__(self) -> None:
        super().__init__()
        self.notifications: list[tuple[str, SeverityLevel]] = []

    @override
    def notify(
        self,
        message: str,
        *,
        title: str = "",
        severity: SeverityLevel = "information",
        timeout: float | None = None,
        markup: bool = True,
    ) -> None:
        self.notifications.append((message, severity))
        super().notify(message, title=title, severity=severity, timeout=timeout, markup=markup)


@pytest.fixture
def tui() -> RecordingApp:
    """The TUI app; run it with ``async with tui.run_test() as pilot``.

    Combine with ``backend`` to talk to the in-process API.
    """
    return RecordingApp()


# --- Factory fixtures: create explicit test data with sensible defaults ------


@pytest.fixture
def create_trip(db_session: Session) -> Callable[..., Trip]:
    def create_trip(
        name: str = "Test trip", start_date: date | None = None, end_date: date | None = None
    ) -> Trip:
        trip = Trip(name=name, start_date=start_date, end_date=end_date)
        db_session.add(trip)
        db_session.commit()
        return trip

    return create_trip


@pytest.fixture
def create_member(db_session: Session, create_trip: Callable[..., Trip]) -> Callable[..., Member]:
    counter = iter(range(1, 1_000_000))

    def create_member(
        trip: Trip | None = None,
        name: str | None = None,
        portion_factor: float = 1.0,
        dietary_restrictions: list[str] | None = None,
    ) -> Member:
        member = Member(
            trip=trip or create_trip(),
            name=name or f"Member {next(counter)}",
            portion_factor=portion_factor,
            dietary_restrictions=dietary_restrictions or [],
        )
        db_session.add(member)
        db_session.commit()
        return member

    return create_member


@pytest.fixture
def create_meal(db_session: Session, create_trip: Callable[..., Trip]) -> Callable[..., Meal]:
    def create_meal(
        trip: Trip | None = None,
        name: str = "Test meal",
        ingredients: list[tuple[str, float, Unit]] | None = None,
    ) -> Meal:
        meal = Meal(
            trip=trip or create_trip(),
            name=name,
            ingredients=[
                Ingredient(name=n, amount=amount, unit=unit)
                for n, amount, unit in ingredients or []
            ],
        )
        db_session.add(meal)
        db_session.commit()
        return meal

    return create_meal


@pytest.fixture
def create_ingredient(
    db_session: Session, create_meal: Callable[..., Meal]
) -> Callable[..., Ingredient]:
    def create_ingredient(
        meal: Meal | None = None,
        name: str = "pasta",
        amount: float = 125,
        unit: Unit = Unit.G,
    ) -> Ingredient:
        ingredient = Ingredient(meal=meal or create_meal(), name=name, amount=amount, unit=unit)
        db_session.add(ingredient)
        db_session.commit()
        return ingredient

    return create_ingredient
