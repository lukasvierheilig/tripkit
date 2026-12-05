"""SQLAlchemy ORM models — the persisted domain objects (see docs/glossary.md)."""

from datetime import date

from sqlalchemy import JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tripkit.db import Base

NAME_MAX_LENGTH = 200


class Trip(Base):
    """A single journey planned with tripkit."""

    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]

    members: Mapped[list[Member]] = relationship(
        back_populates="trip",
        order_by="Member.id",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Member(Base):
    """A person taking part in a trip. Names are unique per trip, ignoring case."""

    __tablename__ = "members"
    __table_args__ = (UniqueConstraint("trip_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    # NOCASE makes the unique constraint and lookups case-insensitive ("Anna" == "anna").
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH, collation="NOCASE"))
    portion_factor: Mapped[float] = mapped_column(default=1.0)
    dietary_restrictions: Mapped[list[str]] = mapped_column(JSON, default=list)

    trip: Mapped[Trip] = relationship(back_populates="members")
