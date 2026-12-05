"""FastAPI application factory."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from tripkit import config
from tripkit.db import create_tables, make_engine, make_session_factory


def get_session(request: Request) -> Iterator[Session]:
    """Provide a database session for the duration of one request."""
    with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def create_app(database_url: str | None = None) -> FastAPI:
    """Build the API. ``database_url`` defaults to the configured SQLite file."""
    engine = make_engine(database_url or config.database_url())
    create_tables(engine)

    app = FastAPI(title="tripkit")
    app.state.session_factory = make_session_factory(engine)

    @app.get("/health")
    def health(session: SessionDep) -> dict[str, str]:
        """Report that the API is up and the database is reachable."""
        session.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app
