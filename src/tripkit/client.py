"""HTTP client for the backend, used by the CLI (and the deprecated TUI).

``request`` is the low-level call returning decoded JSON. The typed functions
below it are what the frontends use: they take plain values and return the
Pydantic models from ``tripkit.api.schemas``. Partial updates take only the
fields to change, as keyword arguments.
"""

import json as json_lib
from datetime import date
from typing import Any, TypedDict, Unpack, cast

import httpx2
from pydantic import TypeAdapter
from pydantic_core import to_jsonable_python

from tripkit import config
from tripkit.api.schemas import (
    Health,
    IngredientRead,
    MealRead,
    MemberRead,
    ShoppingListRead,
    TripRead,
)


class BackendUnavailable(Exception):
    """The backend could not be reached."""


class ApiError(Exception):
    """The backend answered with an error status."""

    status_code: int
    message: str

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def get_client() -> httpx2.Client:
    """Client for the backend. Tests replace this to talk to an in-process app."""
    return httpx2.Client(base_url=config.api_url(), timeout=5.0)


def request(method: str, path: str, json: dict[str, Any] | None = None) -> Any:
    """Send a request and return the decoded JSON body (``None`` if empty).

    Raises ``BackendUnavailable`` or ``ApiError``.
    """
    try:
        _ = json_lib.dumps(json, allow_nan=False)
    except ValueError:  # e.g. a portion factor of "nan" or "inf"
        raise ApiError(422, "numbers must be finite, e.g. 0.5 (not nan or inf).") from None
    try:
        with get_client() as client:
            response = client.request(method, path, json=json)
    except httpx2.TransportError as exc:
        raise BackendUnavailable(config.api_url()) from exc

    if response.is_error:
        raise ApiError(response.status_code, _error_message(response))
    return response.json() if response.content else None


def _error_message(response: httpx2.Response) -> str:
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = None

    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):  # FastAPI validation errors
        errors = cast(list[dict[str, Any]], detail)
        return "; ".join(_validation_message(error) for error in errors)
    return f"Backend responded with HTTP {response.status_code}."


def _validation_message(error: dict[str, Any]) -> str:
    field = ".".join(str(part) for part in error.get("loc", []) if part != "body")
    message = error.get("msg", "invalid value").removeprefix("Value error, ")
    return f"{field}: {message}" if field else message


# --- Typed calls --------------------------------------------------------------


def _send(method: str, path: str, payload: object = None) -> Any:
    """``request`` with a payload that may contain dates (sent as ISO strings)."""
    return request(method, path, json=to_jsonable_python(payload) if payload is not None else None)


def health() -> Health:
    return Health.model_validate(request("GET", "/health"))


# Trips

_trips = TypeAdapter(list[TripRead])


class TripChanges(TypedDict, total=False):
    name: str
    start_date: date | None
    end_date: date | None


def list_trips() -> list[TripRead]:
    return _trips.validate_python(request("GET", "/trips"))


def get_trip(trip_id: int) -> TripRead:
    return TripRead.model_validate(request("GET", f"/trips/{trip_id}"))


def create_trip(
    name: str, start_date: date | None = None, end_date: date | None = None
) -> TripRead:
    payload = {"name": name, "start_date": start_date, "end_date": end_date}
    return TripRead.model_validate(_send("POST", "/trips", payload))


def update_trip(trip_id: int, **changes: Unpack[TripChanges]) -> TripRead:
    """Change only the given fields; a date of ``None`` clears it."""
    return TripRead.model_validate(_send("PATCH", f"/trips/{trip_id}", changes))


def delete_trip(trip_id: int) -> None:
    request("DELETE", f"/trips/{trip_id}")


# Members

_members = TypeAdapter(list[MemberRead])


class MemberChanges(TypedDict, total=False):
    name: str
    portion_factor: float
    dietary_restrictions: list[str]


def list_members(trip_id: int) -> list[MemberRead]:
    return _members.validate_python(request("GET", f"/trips/{trip_id}/members"))


def get_member(member_id: int) -> MemberRead:
    return MemberRead.model_validate(request("GET", f"/members/{member_id}"))


def create_member(
    trip_id: int,
    name: str,
    portion_factor: float = 1.0,
    dietary_restrictions: list[str] | None = None,
) -> MemberRead:
    payload = {
        "name": name,
        "portion_factor": portion_factor,
        "dietary_restrictions": dietary_restrictions or [],
    }
    return MemberRead.model_validate(_send("POST", f"/trips/{trip_id}/members", payload))


def update_member(member_id: int, **changes: Unpack[MemberChanges]) -> MemberRead:
    """Change only the given fields; restrictions are replaced as a whole."""
    return MemberRead.model_validate(_send("PATCH", f"/members/{member_id}", changes))


def delete_member(member_id: int) -> None:
    request("DELETE", f"/members/{member_id}")


# Meals

_meals = TypeAdapter(list[MealRead])


def list_meals(trip_id: int) -> list[MealRead]:
    """The meals of a trip, each with its ingredients."""
    return _meals.validate_python(request("GET", f"/trips/{trip_id}/meals"))


def get_meal(meal_id: int) -> MealRead:
    return MealRead.model_validate(request("GET", f"/meals/{meal_id}"))


def create_meal(trip_id: int, name: str) -> MealRead:
    return MealRead.model_validate(_send("POST", f"/trips/{trip_id}/meals", {"name": name}))


def rename_meal(meal_id: int, name: str) -> MealRead:
    return MealRead.model_validate(_send("PATCH", f"/meals/{meal_id}", {"name": name}))


def delete_meal(meal_id: int) -> None:
    request("DELETE", f"/meals/{meal_id}")


# Ingredients


class IngredientChanges(TypedDict, total=False):
    name: str
    amount: float
    unit: str


def get_ingredient(ingredient_id: int) -> IngredientRead:
    return IngredientRead.model_validate(request("GET", f"/ingredients/{ingredient_id}"))


def create_ingredient(meal_id: int, name: str, amount: float, unit: str) -> IngredientRead:
    payload = {"name": name, "amount": amount, "unit": unit}
    return IngredientRead.model_validate(_send("POST", f"/meals/{meal_id}/ingredients", payload))


def update_ingredient(ingredient_id: int, **changes: Unpack[IngredientChanges]) -> IngredientRead:
    """Change only the given fields."""
    path = f"/ingredients/{ingredient_id}"
    return IngredientRead.model_validate(_send("PATCH", path, changes))


def delete_ingredient(ingredient_id: int) -> None:
    request("DELETE", f"/ingredients/{ingredient_id}")


# Shopping list


def get_shopping_list(trip_id: int) -> ShoppingListRead:
    return ShoppingListRead.model_validate(request("GET", f"/trips/{trip_id}/shopping-list"))
