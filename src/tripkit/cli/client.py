"""Thin HTTP client for talking to the backend."""

import httpx2

from tripkit import config


class BackendUnavailable(Exception):
    """The backend could not be reached."""


def get_client() -> httpx2.Client:
    """Client for the backend. Tests replace this to talk to an in-process app."""
    return httpx2.Client(base_url=config.api_url(), timeout=5.0)


def get(path: str) -> httpx2.Response:
    try:
        with get_client() as client:
            return client.get(path)
    except httpx2.TransportError as exc:
        raise BackendUnavailable(config.api_url()) from exc
