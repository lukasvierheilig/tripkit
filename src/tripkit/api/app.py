"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy import Engine, text

from tripkit import __version__, config
from tripkit.api import meals, members, shopping, trips
from tripkit.api.deps import SessionDep
from tripkit.api.errors import friendly_validation_errors
from tripkit.api.schemas import Health
from tripkit.db import make_engine, make_session_factory
from tripkit.models import create_tables


def create_app(engine: Engine | None = None) -> FastAPI:
    """Build the API. ``engine`` defaults to the configured SQLite database."""
    engine = engine or make_engine(config.database_url())
    create_tables(engine)

    app = FastAPI(title="tripkit", summary="Plan and run trips with friends.", version=__version__)
    app.state.session_factory = make_session_factory(engine)
    app.add_exception_handler(RequestValidationError, friendly_validation_errors)

    @app.get("/health", tags=["health"])
    def health(session: SessionDep) -> Health:
        """Report that the API is up and the database is reachable."""
        _ = session.execute(text("SELECT 1"))
        return Health(status="ok")

    app.include_router(trips.router)
    app.include_router(members.router)
    app.include_router(meals.router)
    app.include_router(shopping.router)
    return app
