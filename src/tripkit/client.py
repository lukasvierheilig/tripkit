"""HTTP client for the backend, shared by the CLI and the TUI.

``request`` is the low-level call returning decoded JSON. The typed functions
below it return the Pydantic models from ``tripkit.api.schemas``; the TUI uses
them, the CLI moves to them step by step.
"""

import json as json_lib
from datetime import date
from typing import Any, cast

import httpx2
from pydantic import TypeAdapter

from tripkit import config
from tripkit.api.schemas import IngredientRead, MealRead, MemberRead, TripRead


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

_trip_list = TypeAdapter(list[TripRead])


def list_trips() -> list[TripRead]:
    return _trip_list.validate_python(request("GET", "/trips"))


def get_trip(trip_id: int) -> TripRead:
    return TripRead.model_validate(request("GET", f"/trips/{trip_id}"))


def _trip_payload(name: str, start_date: date | None, end_date: date | None) -> dict[str, Any]:
    return {
        "name": name,
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }


def create_trip(
    name: str, start_date: date | None = None, end_date: date | None = None
) -> TripRead:
    """Create a trip. The backend validates the values (``ApiError`` with status 422)."""
    payload = _trip_payload(name, start_date, end_date)
    return TripRead.model_validate(request("POST", "/trips", json=payload))


def update_trip(
    trip_id: int, name: str, start_date: date | None, end_date: date | None
) -> TripRead:
    """Replace name and dates of a trip; ``None`` clears a date."""
    payload = _trip_payload(name, start_date, end_date)
    return TripRead.model_validate(request("PATCH", f"/trips/{trip_id}", json=payload))


def delete_trip(trip_id: int) -> None:
    request("DELETE", f"/trips/{trip_id}")


_member_list = TypeAdapter(list[MemberRead])


def list_members(trip_id: int) -> list[MemberRead]:
    return _member_list.validate_python(request("GET", f"/trips/{trip_id}/members"))


def _member_payload(
    name: str, portion_factor: float, dietary_restrictions: list[str]
) -> dict[str, Any]:
    return {
        "name": name,
        "portion_factor": portion_factor,
        "dietary_restrictions": dietary_restrictions,
    }


def create_member(
    trip_id: int, name: str, portion_factor: float, dietary_restrictions: list[str]
) -> MemberRead:
    payload = _member_payload(name, portion_factor, dietary_restrictions)
    return MemberRead.model_validate(request("POST", f"/trips/{trip_id}/members", json=payload))


def update_member(
    member_id: int, name: str, portion_factor: float, dietary_restrictions: list[str]
) -> MemberRead:
    payload = _member_payload(name, portion_factor, dietary_restrictions)
    return MemberRead.model_validate(request("PATCH", f"/members/{member_id}", json=payload))


def delete_member(member_id: int) -> None:
    request("DELETE", f"/members/{member_id}")


_meal_list = TypeAdapter(list[MealRead])


def list_meals(trip_id: int) -> list[MealRead]:
    """The meals of a trip, each with its ingredients."""
    return _meal_list.validate_python(request("GET", f"/trips/{trip_id}/meals"))


def create_meal(trip_id: int, name: str) -> MealRead:
    return MealRead.model_validate(request("POST", f"/trips/{trip_id}/meals", json={"name": name}))


def rename_meal(meal_id: int, name: str) -> MealRead:
    return MealRead.model_validate(request("PATCH", f"/meals/{meal_id}", json={"name": name}))


def delete_meal(meal_id: int) -> None:
    request("DELETE", f"/meals/{meal_id}")


def create_ingredient(meal_id: int, name: str, amount: float, unit: str) -> IngredientRead:
    payload = {"name": name, "amount": amount, "unit": unit}
    path = f"/meals/{meal_id}/ingredients"
    return IngredientRead.model_validate(request("POST", path, json=payload))


def update_ingredient(ingredient_id: int, name: str, amount: float, unit: str) -> IngredientRead:
    payload = {"name": name, "amount": amount, "unit": unit}
    path = f"/ingredients/{ingredient_id}"
    return IngredientRead.model_validate(request("PATCH", path, json=payload))


def delete_ingredient(ingredient_id: int) -> None:
    request("DELETE", f"/ingredients/{ingredient_id}")
