"""SQLAlchemy ORM models — the persisted domain objects (see docs/glossary.md)."""

from datetime import date

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tripkit.db import Base
from tripkit.domain.units import Unit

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
    meals: Mapped[list[Meal]] = relationship(
        back_populates="trip",
        order_by="Meal.id",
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


class Meal(Base):
    """Something the group eats during the trip; a list of ingredients."""

    __tablename__ = "meals"

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))

    trip: Mapped[Trip] = relationship(back_populates="meals")
    ingredients: Mapped[list[Ingredient]] = relationship(
        back_populates="meal",
        order_by="Ingredient.id",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Ingredient(Base):
    """One line of a meal: a name, an amount per person and a unit."""

    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(primary_key=True)
    meal_id: Mapped[int] = mapped_column(ForeignKey("meals.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    amount: Mapped[float]  # per person
    unit: Mapped[Unit] = mapped_column(
        Enum(
            Unit,
            native_enum=False,
            create_constraint=True,
            length=3,
            values_callable=lambda units: [unit.value for unit in units],
        )
    )

    meal: Mapped[Meal] = relationship(back_populates="ingredients")
