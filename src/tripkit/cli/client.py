"""Thin HTTP client for talking to the backend."""

from typing import Any, cast

import httpx2

from tripkit import config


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
