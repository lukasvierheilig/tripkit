"""Thin HTTP client for talking to the backend."""

import httpx

from tripkit import config


class BackendUnavailable(Exception):
    """The backend could not be reached."""


def get_client() -> httpx.Client:
    """Client for the backend. Tests replace this to talk to an in-process app."""
    return httpx.Client(base_url=config.api_url(), timeout=5.0)


def get(path: str) -> httpx.Response:
    try:
        with get_client() as client:
            return client.get(path)
    except httpx.TransportError as exc:
        raise BackendUnavailable(config.api_url()) from exc
