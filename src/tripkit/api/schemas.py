"""Pydantic models for API requests and responses."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from tripkit.models import NAME_MAX_LENGTH

Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX_LENGTH),
]


def check_date_order(start_date: date | None, end_date: date | None) -> None:
    """Raise ``ValueError`` if the end date lies before the start date."""
    if start_date and end_date and end_date < start_date:
        raise ValueError("end_date must not be before start_date")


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
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name must not be null")
        return self


class TripRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    start_date: date | None
    end_date: date | None
