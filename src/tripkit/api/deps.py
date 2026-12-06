"""FastAPI dependencies shared by all routers."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session


def get_session(request: Request) -> Iterator[Session]:
    """Provide a database session for the duration of one request."""
    with request.app.state.session_factory() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

MAX_ID = 2**63 - 1  # SQLite's largest integer; larger IDs can't exist


def find[T](session: Session, model: type[T], id_: int) -> T | None:
    """The row with this ID, or ``None`` — also for IDs SQLite can't store."""
    return session.get(model, id_) if 0 < id_ <= MAX_ID else None
