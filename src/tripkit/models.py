"""SQLAlchemy ORM models — the persisted domain objects (see docs/glossary.md)."""

from datetime import date

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from tripkit.db import Base

NAME_MAX_LENGTH = 200


class Trip(Base):
    """A single journey planned with tripkit."""

    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
