"""Pydantic models for API requests and responses."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from tripkit.api.errors import label
from tripkit.domain.units import Unit
from tripkit.models import NAME_MAX_LENGTH

PORTION_FACTOR_MIN = 0.01
PORTION_FACTOR_MAX = 10.0
RESTRICTION_MAX_LENGTH = 50
AMOUNT_MIN = 0.001
AMOUNT_MAX = 100_000
# Names and labels are shown in lists and tables: no line breaks, tabs or other
# control characters.
PRINTABLE = r"^[^\x00-\x1f\x7f]*$"

Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=NAME_MAX_LENGTH, pattern=PRINTABLE
    ),
]


Restriction = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=RESTRICTION_MAX_LENGTH,
        pattern=PRINTABLE,
    ),
]


def unique_in_order(values: list[str]) -> list[str]:
    """Drop duplicates, keeping the first occurrence."""
    return list(dict.fromkeys(values))


def check_date_order(start_date: date | None, end_date: date | None) -> None:
    """Raise ``ValueError`` if the end date lies before the start date."""
    if start_date and end_date and end_date < start_date:
        raise ValueError("The end date can't be before the start date.")


class Health(BaseModel):
    status: Literal["ok"] = Field(description="Always `ok` when the API and database work.")


class TripCreate(BaseModel):
    name: Name = Field(description="Name of the trip.", examples=["Summer camp 2027"])
    start_date: date | None = Field(default=None, description="First day of the trip.")
    end_date: date | None = Field(default=None, description="Last day of the trip.")

    @model_validator(mode="after")
    def _dates_in_order(self) -> Self:
        check_date_order(self.start_date, self.end_date)
        return self


class TripUpdate(BaseModel):
    """Partial update: only the fields that are sent are changed."""

    name: Name | None = Field(default=None, description="New name of the trip.")
    start_date: date | None = Field(default=None, description="New start date; `null` clears it.")
    end_date: date | None = Field(default=None, description="New end date; `null` clears it.")

    @model_validator(mode="after")
    def _name_not_null(self) -> Self:
        _reject_nulls(self, "name")
        return self


class TripRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    start_date: date | None
    end_date: date | None


# --- Members -----------------------------------------------------------------

PortionFactor = Annotated[
    float,
    Field(
        ge=PORTION_FACTOR_MIN,
        le=PORTION_FACTOR_MAX,
        description="How much the member eats relative to an average adult.",
        examples=[1.0, 0.5, 1.5],
    ),
]
Restrictions = Annotated[
    list[Restriction],
    Field(
        description="Dietary restriction labels, stored lowercase without duplicates.",
        examples=[["vegetarian", "gluten-free"]],
    ),
]


class MemberCreate(BaseModel):
    name: Name = Field(description="Name, unique within the trip (ignoring case).")
    portion_factor: PortionFactor = 1.0
    dietary_restrictions: Restrictions = []

    @model_validator(mode="after")
    def _dedupe_restrictions(self) -> Self:
        self.dietary_restrictions = unique_in_order(self.dietary_restrictions)
        return self


class MemberUpdate(BaseModel):
    """Partial update: only the fields that are sent are changed."""

    name: Name | None = None
    portion_factor: PortionFactor | None = None
    dietary_restrictions: Restrictions | None = Field(
        default=None, description="Replaces all restrictions; `[]` removes them."
    )

    @model_validator(mode="after")
    def _check(self) -> Self:
        _reject_nulls(self, "name", "portion_factor", "dietary_restrictions")
        if self.dietary_restrictions is not None:
            self.dietary_restrictions = unique_in_order(self.dietary_restrictions)
        return self


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    name: str
    portion_factor: float
    dietary_restrictions: list[str]


def _reject_nulls(model: BaseModel, *fields: str) -> None:
    """In partial updates, a field may be omitted but not set to null."""
    for field in fields:
        if field in model.model_fields_set and getattr(model, field) is None:
            raise ValueError(f"{label([field])} can't be removed.")


# --- Ingredients -------------------------------------------------------------

Amount = Annotated[
    float,
    Field(
        ge=AMOUNT_MIN,
        le=AMOUNT_MAX,
        description="Amount per person (portion factor 1.0).",
        examples=[125, 0.5],
    ),
]
UnitField = Annotated[Unit, Field(description="Unit of the amount.", examples=["g"])]


class IngredientCreate(BaseModel):
    name: Name = Field(description="Free text; matched by name on the shopping list.")
    amount: Amount
    unit: UnitField


class IngredientUpdate(BaseModel):
    """Partial update: only the fields that are sent are changed."""

    name: Name | None = None
    amount: Amount | None = None
    unit: UnitField | None = None

    @model_validator(mode="after")
    def _check(self) -> Self:
        _reject_nulls(self, "name", "amount", "unit")
        return self


class IngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meal_id: int
    name: str
    amount: float
    unit: Unit


# --- Meals -------------------------------------------------------------------


class MealCreate(BaseModel):
    name: Name = Field(examples=["Pasta bolognese"])


class MealUpdate(BaseModel):
    """Partial update of the meal itself; ingredients have their own endpoints."""

    name: Name | None = None

    @model_validator(mode="after")
    def _check(self) -> Self:
        _reject_nulls(self, "name")
        return self


class MealRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    name: str
    ingredients: list[IngredientRead]


# --- Shopping list -----------------------------------------------------------


class ShoppingListItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    amount: float = Field(description="Total amount to buy, rounded up.")
    unit: Unit


class ShoppingListRead(BaseModel):
    trip_id: int
    total_portions: float = Field(description="Sum of the members' portion factors.")
    items: list[ShoppingListItemRead] = Field(description="Sorted alphabetically by name.")
    dietary_restrictions: dict[str, list[str]] = Field(
        description="Member names per dietary restriction label.",
        examples=[{"vegetarian": ["Anna"], "gluten-free": ["Ben"]}],
    )
