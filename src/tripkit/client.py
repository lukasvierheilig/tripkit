"""HTTP client for the backend, shared by the CLI and the TUI.

``request`` is the low-level call returning decoded JSON. The typed functions
below it return the Pydantic models from ``tripkit.api.schemas``; the TUI uses
them, the CLI moves to them step by step.
"""

from datetime import date
from typing import Any, cast

import httpx2
from pydantic import TypeAdapter

from tripkit import config
from tripkit.api.schemas import TripRead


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


def create_trip(
    name: str, start_date: date | None = None, end_date: date | None = None
) -> TripRead:
    """Create a trip. The backend validates the values (``ApiError`` with status 422)."""
    payload = {
        "name": name,
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
    }
    return TripRead.model_validate(request("POST", "/trips", json=payload))


def delete_trip(trip_id: int) -> None:
    request("DELETE", f"/trips/{trip_id}")
